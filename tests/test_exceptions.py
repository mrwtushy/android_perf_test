"""
异常处理测试模块

测试统一异常处理体系的各个异常类和装饰器。
"""

import unittest
from unittest.mock import patch, Mock
import logging

# 配置日志
logging.basicConfig(level=logging.DEBUG)

from core.exceptions import (
    # 基础异常
    PerfTestError,
    # 业务域异常
    DomainError,
    ValidationError,
    ConfigurationError,
    BusinessRuleError,
    # 基础设施异常
    InfrastructureError,
    AdbError,
    DeviceError,
    FileSystemError,
    NetworkError,
    # 应用层异常
    ApplicationError,
    CollectorError,
    MonkeyError,
    ReportError,
    ServiceError,
    # 工具
    handle_errors,
    ErrorHandler,
    reraise_with_context,
    safe_execute
)
from model.perf_data import PerfData


class TestExceptionHierarchy(unittest.TestCase):
    """
    异常层级测试
    """

    def test_hierarchy_base(self):
        """测试异常层级继承关系"""
        self.assertTrue(issubclass(DomainError, PerfTestError))
        self.assertTrue(issubclass(InfrastructureError, PerfTestError))
        self.assertTrue(issubclass(ApplicationError, PerfTestError))

    def test_hierarchy_domain(self):
        """测试业务域异常层级"""
        self.assertTrue(issubclass(ValidationError, DomainError))
        self.assertTrue(issubclass(ConfigurationError, DomainError))
        self.assertTrue(issubclass(BusinessRuleError, DomainError))

    def test_hierarchy_infrastructure(self):
        """测试基础设施异常层级"""
        self.assertTrue(issubclass(AdbError, InfrastructureError))
        self.assertTrue(issubclass(DeviceError, AdbError))
        self.assertTrue(issubclass(FileSystemError, InfrastructureError))
        self.assertTrue(issubclass(NetworkError, InfrastructureError))

    def test_hierarchy_application(self):
        """测试应用层异常层级"""
        self.assertTrue(issubclass(CollectorError, ApplicationError))
        self.assertTrue(issubclass(MonkeyError, ApplicationError))
        self.assertTrue(issubclass(ReportError, ApplicationError))
        self.assertTrue(issubclass(ServiceError, ApplicationError))


class TestExceptionAttributes(unittest.TestCase):
    """
    异常属性测试
    """

    def test_perf_test_error(self):
        """测试基础异常类"""
        error = PerfTestError("测试错误")
        self.assertEqual(error.message, "测试错误")
        self.assertIsNone(error.cause)
        self.assertEqual(str(error), "测试错误")

    def test_perf_test_error_with_cause(self):
        """测试带原因的异常（异常链）"""
        cause = ValueError("根本原因")
        error = PerfTestError("测试错误", cause=cause)
        self.assertEqual(error.cause, cause)
        self.assertIs(error.__cause__, cause)  # 验证异常链保留
        self.assertIn("根本原因", str(error))

    def test_configuration_error(self):
        """测试配置错误异常"""
        error = ConfigurationError("配置无效", config_key="test.key")
        self.assertEqual(error.config_key, "test.key")

    def test_adb_error(self):
        """测试ADB错误异常"""
        error = AdbError("命令执行失败", command="adb shell", return_code=1)
        self.assertEqual(error.command, "adb shell")
        self.assertEqual(error.return_code, 1)

    def test_device_error(self):
        """测试设备错误异常"""
        error = DeviceError("设备未连接", device_id="device123")
        self.assertEqual(error.device_id, "device123")

    def test_collector_error(self):
        """测试采集器错误异常"""
        error = CollectorError("采集失败", collector_name="cpu")
        self.assertEqual(error.collector_name, "cpu")

    def test_monkey_error(self):
        """测试Monkey错误异常"""
        error = MonkeyError("Monkey执行失败", package="com.example.app")
        self.assertEqual(error.package, "com.example.app")

    def test_report_error(self):
        """测试报告错误异常"""
        error = ReportError("生成失败", report_type="html")
        self.assertEqual(error.report_type, "html")

    def test_service_error(self):
        """测试服务错误异常"""
        error = ServiceError("服务异常", service_name="collector")
        self.assertEqual(error.service_name, "collector")


class TestHandleErrorsDecorator(unittest.TestCase):
    """
    错误处理装饰器测试
    """

    def test_handle_errors_fail_fast_by_default(self):
        """测试默认不吞异常（fail-fast）"""
        @handle_errors()
        def func():
            raise AdbError("测试错误")

        with self.assertRaises(AdbError):
            func()

    def test_handle_errors_returns_default_when_specified(self):
        """测试显式指定返回值时返回默认值"""
        @handle_errors(return_on_error="default")
        def func():
            raise AdbError("测试错误")

        result = func()
        self.assertEqual(result, "default")

    def test_handle_errors_wraps_unexpected_with_chain(self):
        """测试未预期异常被包装并保留异常链"""
        @handle_errors()
        def func():
            raise ValueError("未预期错误")

        with self.assertRaises(PerfTestError) as context:
            func()
        self.assertIn("未预期异常", str(context.exception))
        self.assertIsInstance(context.exception.__cause__, ValueError)  # 验证异常链

    def test_handle_errors_returns_result_on_success(self):
        """测试正常执行返回结果"""
        @handle_errors(return_on_error="default")
        def func():
            return "success"

        result = func()
        self.assertEqual(result, "success")


class TestExceptionChain(unittest.TestCase):
    """
    异常链测试（traceback保留验证）
    """

    def test_exception_chain_preserved(self):
        """测试异常链被正确保留"""
        try:
            try:
                raise ValueError("内层错误")
            except ValueError as e:
                raise AdbError("外层错误", cause=e)
        except AdbError as e:
            self.assertIsInstance(e.__cause__, ValueError)
            self.assertEqual(str(e.__cause__), "内层错误")

    def test_reraise_with_context(self):
        """测试重新抛出异常并保留上下文"""
        try:
            try:
                raise ValueError("原始错误")
            except ValueError as e:
                reraise_with_context("操作失败", e)
        except PerfTestError as e:
            self.assertIsInstance(e.__cause__, ValueError)
            self.assertEqual(str(e.__cause__), "原始错误")


class TestMultiThreadException(unittest.TestCase):
    """
    多线程异常场景测试
    """

    def test_exception_in_thread(self):
        """测试线程中的异常处理"""
        import threading
        
        errors = []
        
        def thread_func():
            try:
                raise AdbError("线程中的错误")
            except Exception as e:
                errors.append(e)
        
        thread = threading.Thread(target=thread_func)
        thread.start()
        thread.join()
        
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], AdbError)

    def test_handle_errors_in_thread(self):
        """测试装饰器在线程中的行为"""
        import threading
        
        results = []
        
        @handle_errors(return_on_error="failed")
        def risky_operation():
            raise ValueError("线程中的异常")
        
        def thread_func():
            results.append(risky_operation())
        
        thread = threading.Thread(target=thread_func)
        thread.start()
        thread.join()
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0], "failed")


class TestSafeExecute(unittest.TestCase):
    """
    安全执行函数测试
    """

    def test_safe_execute_returns_result(self):
        """测试正常执行返回结果"""
        def func():
            return "success"
        
        result = safe_execute(func)
        self.assertEqual(result, "success")

    def test_safe_execute_returns_default_on_error(self):
        """测试异常时返回默认值"""
        def func():
            raise ValueError("错误")
        
        result = safe_execute(func, return_on_error="default")
        self.assertEqual(result, "default")


class TestExceptionIntegration(unittest.TestCase):
    """
    异常处理集成测试
    """

    def test_adb_error_in_collector(self):
        """测试采集器中的ADB错误处理"""
        from collector.cpu_collector import CpuCollector
        
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'monkey': {'package': ''}
        }
        
        collector = CpuCollector(config)
        
        with patch.object(collector.adb_manager, 'shell') as mock_shell:
            mock_shell.return_value = Mock(success=False, error="ADB错误", return_code=1)
            
            with self.assertRaises(AdbError):
                collector.collect()

    def test_configuration_error_in_fps_collector(self):
        """测试FPS采集器中缺少包名的配置错误"""
        from collector.fps_collector import FpsCollector
        
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'monkey': {'package': ''}  # 空包名
        }
        
        collector = FpsCollector(config)
        
        with self.assertRaises(ConfigurationError):
            collector.collect()


if __name__ == '__main__':
    unittest.main()