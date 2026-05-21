"""
统一日志框架

提供项目的统一日志配置和管理功能。
"""

import logging
import logging.handlers
import os


class LogLevel:
    """
    日志级别枚举类
    """
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class LoggerManager:
    """
    日志管理器（单例模式）
    
    负责配置和管理项目的日志系统。
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, log_dir: str = 'logs', level: int = LogLevel.INFO):
        if self._initialized:
            return
        self.log_dir = log_dir
        self.level = level
        self._setup_logging()
        self._initialized = True
    
    def _setup_logging(self):
        """
        配置日志系统
        
        设置控制台输出和文件输出，支持日志轮转。
        """
        # 确保日志目录存在
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
        
        # 获取根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(self.level)
        
        # 移除默认处理器
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # 创建日志格式器
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s %(threadName)s: %(message)s',
            '%Y-%m-%d %H:%M:%S'
        )
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(self.level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        
        # 文件处理器（按时间轮转）
        file_handler = logging.handlers.TimedRotatingFileHandler(
            filename=os.path.join(self.log_dir, 'perf_test.log'),
            when='midnight',
            interval=1,
            backupCount=7,
            encoding='utf-8'
        )
        file_handler.setLevel(self.level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        获取指定名称的日志器
        
        Args:
            name: 日志器名称
        
        Returns:
            日志器实例
        """
        logger = logging.getLogger(name)
        logger.setLevel(self.level)
        return logger


def get_logger(name: str) -> logging.Logger:
    """
    获取日志器（便捷函数）
    
    Args:
        name: 日志器名称
    
    Returns:
        日志器实例
    """
    return LoggerManager().get_logger(name)


def init_logging(log_dir: str = 'logs', level: int = LogLevel.INFO) -> None:
    """
    初始化日志系统
    
    Args:
        log_dir: 日志文件目录
        level: 日志级别
    """
    LoggerManager(log_dir, level)
