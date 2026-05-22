"""
核心异常模块测试

测试重点：
1. 异常层级结构
2. 错误码体系
3. 异常链保留
4. 序列化功能
5. 边界条件
"""

import pytest

from core import (
    AdbError,
    CollectorError,
    ConfigurationError,
    ErrorCode,
    MonkeyError,
    PerfTestError,
    ReportError,
    ServiceError,
    handle_errors,
)


class TestExceptionHierarchy:
    """测试异常层级结构"""

    def test_exception_hierarchy(self):
        """验证异常继承关系"""
        assert issubclass(ConfigurationError, PerfTestError)
        assert issubclass(AdbError, PerfTestError)
        assert issubclass(CollectorError, PerfTestError)
        assert issubclass(MonkeyError, PerfTestError)
        assert issubclass(ReportError, PerfTestError)
        assert issubclass(ServiceError, PerfTestError)

    def test_error_codes(self):
        """验证错误码枚举"""
        assert ErrorCode.UNKNOWN_ERROR.value == ("UNK-0001", "未知错误")
        assert ErrorCode.VALIDATION_ERROR.value == ("UNK-0002", "验证错误")
        assert ErrorCode.ADB_ERROR.value == ("ADM-4001", "ADB 命令执行失败")
        assert ErrorCode.ADB_TIMEOUT.value == ("ADM-4002", "ADB 命令超时")
        assert ErrorCode.ADB_DEVICE_NOT_FOUND.value == ("ADM-4003", "设备未找到")
        assert ErrorCode.COLLECTOR_ERROR.value == ("CLT-2001", "采集器错误")
        assert ErrorCode.COLLECTOR_TIMEOUT.value == ("CLT-2002", "采集超时")
        assert ErrorCode.MONKEY_ERROR.value == ("MKY-3001", "Monkey 测试错误")
        assert ErrorCode.REPORT_ERROR.value == ("RPT-6001", "报告生成错误")
        assert ErrorCode.SERVICE_ERROR.value == ("SRV-7001", "服务错误")


class TestExceptionBehavior:
    """测试异常行为"""

    def test_exception_properties(self):
        """测试异常基本属性"""
        exc = PerfTestError(
            message="test message",
            error_code=ErrorCode.UNKNOWN_ERROR,
            module="test_module",
            retryable=True,
        )

        assert exc.message == "test message"
        assert exc.error_code == ErrorCode.UNKNOWN_ERROR
        assert exc.module == "test_module"
        assert exc.retryable is True
        assert exc.cause is None

    def test_exception_with_cause(self):
        """测试异常链保留"""
        inner_exc = ValueError("inner error")
        exc = AdbError(message="outer error", cause=inner_exc)

        assert exc.cause is inner_exc

    def test_adb_error(self):
        """测试ADB异常"""
        exc = AdbError(message="command failed")
        assert exc.message == "command failed"

    def test_configuration_error(self):
        """测试配置异常"""
        exc = ConfigurationError(message="config error")
        assert exc.message == "config error"


class TestErrorHandler:
    """测试错误处理工具"""

    def test_handle_errors_decorator(self):
        """测试handle_errors装饰器"""
        @handle_errors(return_on_error="error_result")
        def failing_function():
            raise ValueError("test error")

        result = failing_function()
        assert result == "error_result"

    def test_handle_errors_with_return(self):
        """测试handle_errors返回值"""
        @handle_errors(return_on_error="default")
        def success_function():
            return "success"

        result = success_function()
        assert result == "success"


class TestExceptionEdgeCases:
    """测试边界条件"""

    def test_none_message(self):
        """测试空消息"""
        exc = PerfTestError(message="")
        assert exc.message == ""

    def test_empty_module(self):
        """测试空模块名"""
        exc = PerfTestError(message="test", module="")
        assert exc.module == ""

    def test_no_retryable(self):
        """测试默认retryable值"""
        exc = PerfTestError(message="test")
        assert exc.retryable is False