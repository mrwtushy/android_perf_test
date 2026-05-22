"""
日志模块单元测试
"""

import logging
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from core.logging import (
    LogLevel,
    LoggerManager,
    get_logger,
    init_logging,
)


def _close_log_handlers():
    """关闭所有日志处理器，释放文件句柄"""
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        handler.close()
        root_logger.removeHandler(handler)


class TestLogLevel(unittest.TestCase):
    """
    日志级别枚举测试
    """

    def test_log_level_values(self):
        """测试日志级别值是否正确"""
        self.assertEqual(LogLevel.DEBUG, logging.DEBUG)
        self.assertEqual(LogLevel.INFO, logging.INFO)
        self.assertEqual(LogLevel.WARNING, logging.WARNING)
        self.assertEqual(LogLevel.ERROR, logging.ERROR)
        self.assertEqual(LogLevel.CRITICAL, logging.CRITICAL)

    def test_log_level_equality(self):
        """测试日志级别与标准logging级别的兼容性"""
        self.assertTrue(LogLevel.DEBUG == logging.DEBUG)
        self.assertTrue(LogLevel.INFO == logging.INFO)


class TestLoggerManagerSingleton(unittest.TestCase):
    """
    LoggerManager 单例模式测试
    """

    def setUp(self):
        """重置单例状态"""
        LoggerManager._instance = None
        LoggerManager._initialized = False

    def tearDown(self):
        """清理单例状态"""
        LoggerManager._instance = None
        LoggerManager._initialized = False


    def test_singleton_instance(self):
        """测试单例模式是否正常工作"""
        instance1 = LoggerManager()
        instance2 = LoggerManager()
        self.assertIs(instance1, instance2)

    def test_singleton_with_parameters(self):
        """测试单例模式下参数只在第一次初始化时生效"""
        instance1 = LoggerManager(log_dir="logs1", level=LogLevel.DEBUG)
        instance2 = LoggerManager(log_dir="logs2", level=LogLevel.ERROR)
        
        # 第二次调用应该忽略参数，使用第一次的配置
        self.assertEqual(instance1.log_dir, "logs1")
        self.assertEqual(instance2.log_dir, "logs1")  # 应该保持第一次的配置


class TestLoggerManagerFunctionality(unittest.TestCase):
    """
    LoggerManager 功能测试
    """

    def setUp(self):
        """重置单例状态"""
        LoggerManager._instance = None
        LoggerManager._initialized = False
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """清理资源"""
        _close_log_handlers()
        LoggerManager._instance = None
        LoggerManager._initialized = False
        if os.path.exists(self.temp_dir):
            import time
            time.sleep(0.1)  # 等待文件句柄释放
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass

    def test_log_dir_creation(self):
        """测试日志目录自动创建"""
        test_dir = os.path.join(self.temp_dir, "test_logs")
        self.assertFalse(os.path.exists(test_dir))
        
        LoggerManager(log_dir=test_dir)
        
        self.assertTrue(os.path.exists(test_dir))

    def test_get_logger(self):
        """测试获取日志器"""
        LoggerManager(log_dir=self.temp_dir, level=LogLevel.DEBUG)
        
        logger = LoggerManager().get_logger("test_logger")
        
        self.assertIsInstance(logger, logging.Logger)
        self.assertEqual(logger.name, "test_logger")
        self.assertEqual(logger.level, LogLevel.DEBUG)

    def test_multiple_loggers(self):
        """测试获取多个不同名称的日志器"""
        LoggerManager(log_dir=self.temp_dir)
        
        logger1 = LoggerManager().get_logger("logger1")
        logger2 = LoggerManager().get_logger("logger2")
        
        self.assertEqual(logger1.name, "logger1")
        self.assertEqual(logger2.name, "logger2")

    def test_log_level_setting(self):
        """测试日志级别设置"""
        LoggerManager(log_dir=self.temp_dir, level=LogLevel.WARNING)
        
        logger = LoggerManager().get_logger("test")
        
        self.assertEqual(logger.level, LogLevel.WARNING)


class TestLoggingFunctions(unittest.TestCase):
    """
    日志便捷函数测试
    """

    def setUp(self):
        """重置单例状态"""
        LoggerManager._instance = None
        LoggerManager._initialized = False
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """清理资源"""
        _close_log_handlers()
        LoggerManager._instance = None
        LoggerManager._initialized = False
        if os.path.exists(self.temp_dir):
            import time
            time.sleep(0.1)
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass

    def test_get_logger_function(self):
        """测试 get_logger 便捷函数"""
        LoggerManager(log_dir=self.temp_dir)
        
        logger = get_logger("test_function")
        
        self.assertIsInstance(logger, logging.Logger)
        self.assertEqual(logger.name, "test_function")

    def test_init_logging_function(self):
        """测试 init_logging 初始化函数"""
        init_logging(log_dir=self.temp_dir, level=LogLevel.DEBUG)
        
        manager = LoggerManager()
        self.assertEqual(manager.log_dir, self.temp_dir)
        self.assertEqual(manager.level, LogLevel.DEBUG)

    def test_init_logging_defaults(self):
        """测试 init_logging 使用默认参数"""
        init_logging()
        
        manager = LoggerManager()
        self.assertEqual(manager.log_dir, "logs")
        self.assertEqual(manager.level, LogLevel.INFO)


class TestLoggingIntegration(unittest.TestCase):
    """
    日志集成测试
    """

    def setUp(self):
        """重置单例状态"""
        LoggerManager._instance = None
        LoggerManager._initialized = False
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """清理资源"""
        _close_log_handlers()
        LoggerManager._instance = None
        LoggerManager._initialized = False
        if os.path.exists(self.temp_dir):
            import time
            time.sleep(0.1)
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass

    def test_logging_output(self):
        """测试日志是否能正常输出"""
        init_logging(log_dir=self.temp_dir, level=LogLevel.DEBUG)
        
        logger = get_logger("integration_test")
        
        # 测试不同级别的日志
        logger.debug("debug message")
        logger.info("info message")
        logger.warning("warning message")
        logger.error("error message")
        logger.critical("critical message")
        
        # 验证日志文件是否创建
        log_file = os.path.join(self.temp_dir, "perf_test.log")
        self.assertTrue(os.path.exists(log_file))
        
        # 验证日志内容
        with open(log_file, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("info message", content)
            self.assertIn("warning message", content)
            self.assertIn("error message", content)
            self.assertIn("critical message", content)


if __name__ == "__main__":
    unittest.main()
