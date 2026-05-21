"""
异常体系

定义项目中使用的统一异常类型。
"""

import logging
import threading
import time
from enum import Enum
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type


class SeverityLevel(Enum):
    """
    严重等级枚举
    """
    CRITICAL = 'critical'
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'


class ErrorCode(Enum):
    """
    错误码枚举
    
    格式：{模块缩写}-{数字}
    模块缩写：
    - UNK: 未知错误
    - ADM: ADB相关错误
    - DEV: 设备相关错误
    - CFG: 配置相关错误
    - CLT: 采集器相关错误
    - MKY: Monkey相关错误
    - RPT: 报告相关错误
    - SRV: 服务相关错误
    """
    # 通用错误
    UNKNOWN_ERROR = ('UNK-0001', '未知错误')
    VALIDATION_ERROR = ('UNK-0002', '验证错误')
    
    # ADB错误
    ADB_ERROR = ('ADM-4001', 'ADB命令执行失败')
    ADB_TIMEOUT = ('ADM-4002', 'ADB命令超时')
    ADB_DEVICE_NOT_FOUND = ('ADM-4003', '设备未找到')
    ADB_PERMISSION_DENIED = ('ADM-4004', '权限拒绝')
    
    # 设备错误
    DEVICE_ERROR = ('DEV-5001', '设备操作失败')
    DEVICE_OFFLINE = ('DEV-5002', '设备离线')
    DEVICE_NOT_FOUND = ('DEV-5003', '设备不存在')
    
    # 配置错误
    CONFIG_ERROR = ('CFG-1001', '配置错误')
    CONFIG_NOT_FOUND = ('CFG-1002', '配置文件不存在')
    CONFIG_PARSE_ERROR = ('CFG-1003', '配置解析错误')
    
    # 采集器错误
    COLLECTOR_ERROR = ('CLT-2001', '采集器错误')
    COLLECTOR_NOT_STARTED = ('CLT-2002', '采集器未启动')
    COLLECTOR_TIMEOUT = ('CLT-2003', '采集超时')
    
    # Monkey错误
    MONKEY_ERROR = ('MKY-3001', 'Monkey测试错误')
    MONKEY_CRASH = ('MKY-3002', 'Monkey崩溃')
    MONKEY_TIMEOUT = ('MKY-3003', 'Monkey超时')
    
    # 报告错误
    REPORT_ERROR = ('RPT-6001', '报告生成错误')
    REPORT_NOT_FOUND = ('RPT-6002', '报告文件不存在')
    
    # 服务错误
    SERVICE_ERROR = ('SRV-7001', '服务错误')
    SERVICE_NOT_AVAILABLE = ('SRV-7002', '服务不可用')


class PerfTestError(Exception):
    """
    性能测试基础异常
    
    所有自定义异常的基类。
    """
    
    def __init__(
        self,
        message: str,
        error_code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
        module: Optional[str] = None,
        cause: Optional[Exception] = None,
        retryable: bool = False,
        severity: SeverityLevel = SeverityLevel.MEDIUM
    ) -> None:
        super().__init__(message)
        self.message: str = message
        self.error_code: ErrorCode = error_code
        self.module: Optional[str] = module
        self.cause: Optional[Exception] = cause
        self.retryable: bool = retryable
        self.severity: SeverityLevel = severity
        self.timestamp: float = time.time()
        self.__cause__ = cause
    
    def __str__(self) -> str:
        code, code_desc = self.error_code.value
        return f'[{code}] {code_desc}: {self.message}'
    
    def to_dict(self) -> dict:
        """
        将异常转换为字典，用于日志和序列化
        
        Returns:
            包含异常信息的字典
        """
        result = {
            'type': self.__class__.__name__,
            'error_code': self.error_code.value[0],
            'error_message': self.error_code.value[1],
            'message': self.message,
            'module': self.module,
            'severity': self.severity.value,
            'retryable': self.retryable,
            'timestamp': self.timestamp,
            'cause': str(self.cause) if self.cause else None
        }
        return result


class DomainError(PerfTestError):
    """
    业务域异常
    
    业务规则违反、验证失败等业务层面的异常。
    """
    
    def __init__(
        self,
        message: str,
        error_code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
        module: Optional[str] = None,
        cause: Optional[Exception] = None,
        retryable: bool = False,
        severity: SeverityLevel = SeverityLevel.MEDIUM
    ) -> None:
        super().__init__(message, error_code, module, cause, retryable, severity)


class ValidationError(DomainError):
    """
    验证异常
    
    数据验证失败时抛出。
    """
    
    def __init__(
        self,
        message: str,
        module: Optional[str] = None,
        cause: Optional[Exception] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.VALIDATION_ERROR,
            module=module,
            cause=cause,
            retryable=False,
            severity=SeverityLevel.HIGH
        )


class ConfigurationError(DomainError):
    """
    配置异常
    
    配置文件加载、验证失败时抛出。
    """
    
    def __init__(
        self,
        message: str,
        module: Optional[str] = None,
        cause: Optional[Exception] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.CONFIG_ERROR,
            module=module,
            cause=cause,
            retryable=False,
            severity=SeverityLevel.CRITICAL
        )


class BusinessRuleError(DomainError):
    """
    业务规则异常
    
    业务规则违反时抛出。
    """
    
    def __init__(
        self,
        message: str,
        error_code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
        module: Optional[str] = None,
        cause: Optional[Exception] = None
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            module=module,
            cause=cause,
            retryable=False,
            severity=SeverityLevel.HIGH
        )


class InfrastructureError(PerfTestError):
    """
    基础设施异常
    
    底层基础设施（ADB、文件系统、网络等）故障时抛出。
    """
    
    def __init__(
        self,
        message: str,
        error_code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
        module: Optional[str] = None,
        cause: Optional[Exception] = None,
        retryable: bool = True,
        severity: SeverityLevel = SeverityLevel.HIGH
    ) -> None:
        super().__init__(message, error_code, module, cause, retryable, severity)


class AdbError(InfrastructureError):
    """
    ADB异常
    
    ADB命令执行失败时抛出。
    """
    
    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.ADB_ERROR,
            module=module,
            cause=cause,
            retryable=True,
            severity=SeverityLevel.HIGH
        )


class DeviceError(InfrastructureError):
    """
    设备异常
    
    设备连接、操作过程中发生错误时抛出。
    """
    
    def __init__(
        self,
        message: str,
        device_id: Optional[str] = None,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.DEVICE_ERROR,
            module=module,
            cause=cause,
            retryable=True,
            severity=SeverityLevel.CRITICAL
        )
        self.device_id: Optional[str] = device_id
    
    def __str__(self) -> str:
        base = super().__str__()
        if self.device_id:
            return f'{base} [设备:{self.device_id}]'
        return base


class FileSystemError(InfrastructureError):
    """
    文件系统异常
    
    文件读写操作失败时抛出。
    """
    
    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.UNKNOWN_ERROR,
            module=module,
            cause=cause,
            retryable=False,
            severity=SeverityLevel.HIGH
        )


class NetworkError(InfrastructureError):
    """
    网络异常
    
    网络操作失败时抛出。
    """
    
    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.UNKNOWN_ERROR,
            module=module,
            cause=cause,
            retryable=True,
            severity=SeverityLevel.HIGH
        )


class ApplicationError(PerfTestError):
    """
    应用层异常
    
    业务逻辑执行过程中发生的错误。
    """
    
    def __init__(
        self,
        message: str,
        error_code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
        module: Optional[str] = None,
        cause: Optional[Exception] = None,
        retryable: bool = False,
        severity: SeverityLevel = SeverityLevel.MEDIUM
    ) -> None:
        super().__init__(message, error_code, module, cause, retryable, severity)


class CollectorError(ApplicationError):
    """
    采集器异常
    
    数据采集过程中发生错误时抛出。
    """
    
    def __init__(
        self,
        message: str,
        collector_name: Optional[str] = None,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.COLLECTOR_ERROR,
            module=module,
            cause=cause,
            retryable=True,
            severity=SeverityLevel.HIGH
        )
        self.collector_name: Optional[str] = collector_name


class MonkeyError(ApplicationError):
    """
    Monkey测试异常
    
    Monkey测试执行过程中发生错误时抛出。
    """
    
    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.MONKEY_ERROR,
            module=module,
            cause=cause,
            retryable=False,
            severity=SeverityLevel.HIGH
        )


class ReportError(ApplicationError):
    """
    报告生成异常
    
    报告生成过程中发生错误时抛出。
    """
    
    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.REPORT_ERROR,
            module=module,
            cause=cause,
            retryable=False,
            severity=SeverityLevel.MEDIUM
        )


class ServiceError(ApplicationError):
    """
    服务异常
    
    服务启动、运行过程中发生错误时抛出。
    """
    
    def __init__(
        self,
        message: str,
        service_name: Optional[str] = None,
        cause: Optional[Exception] = None,
        module: Optional[str] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.SERVICE_ERROR,
            module=module,
            cause=cause,
            retryable=True,
            severity=SeverityLevel.HIGH
        )
        self.service_name: Optional[str] = service_name


# ==================== 异常处理工具函数 ====================

class ErrorHandler:
    """
    错误处理器
    
    提供统一的异常处理和日志记录功能。
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None) -> None:
        self.logger = logger or logging.getLogger('perf_test')
    
    def handle(self, exc: Exception, context: Optional[str] = None) -> None:
        """
        处理异常并记录日志
        
        Args:
            exc: 异常对象
            context: 上下文信息
        """
        if isinstance(exc, PerfTestError):
            self._handle_perf_test_error(exc, context)
        else:
            self._handle_generic_error(exc, context)
    
    def _handle_perf_test_error(self, exc: PerfTestError, context: Optional[str]) -> None:
        """处理性能测试异常"""
        log_message = str(exc)
        if context:
            log_message = f'{context}: {log_message}'
        
        # 根据严重等级选择日志级别
        if exc.severity in (SeverityLevel.CRITICAL, SeverityLevel.HIGH):
            self.logger.error(log_message, exc_info=True)
        elif exc.severity == SeverityLevel.MEDIUM:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
    
    def _handle_generic_error(self, exc: Exception, context: Optional[str]) -> None:
        """处理通用异常"""
        log_message = str(exc)
        if context:
            log_message = f'{context}: {log_message}'
        self.logger.error(log_message, exc_info=True)


def handle_errors(
    expected_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    return_on_error: Optional[Any] = None,
    log_on_expected: bool = True,
    logger: Optional[logging.Logger] = None
) -> Callable:
    """
    装饰器：统一异常处理
    
    Args:
        expected_exceptions: 预期的异常类型元组
        return_on_error: 遇到异常时返回的值（None表示重新抛出）
        log_on_expected: 是否记录预期异常的日志
        logger: 日志记录器
    
    Returns:
        装饰后的函数
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except expected_exceptions as e:
                if log_on_expected:
                    (logger or logging.getLogger('perf_test')).error(
                        f'异常捕获: {func.__name__} - {str(e)}',
                        exc_info=True
                    )
                
                if return_on_error is not None:
                    return return_on_error
                else:
                    # 包装为 PerfTestError 后重新抛出
                    raise PerfTestError(
                        message=str(e),
                        cause=e,
                        module=func.__module__,
                        retryable=False
                    )
            except Exception as e:
                (logger or logging.getLogger('perf_test')).error(
                    f'未预期异常: {func.__name__} - {str(e)}',
                    exc_info=True
                )
                if return_on_error is not None:
                    return return_on_error
                raise
        return wrapper
    return decorator


def reraise_with_context(message: str, cause: Exception) -> None:
    """
    带上下文重新抛出异常
    
    Args:
        message: 新的错误消息
        cause: 原始异常
    """
    raise PerfTestError(message, cause=cause) from cause


def safe_execute(
    func: Callable,
    *args,
    return_on_error: Any = None,
    logger: Optional[logging.Logger] = None,
    **kwargs
) -> Any:
    """
    安全执行函数，捕获所有异常
    
    Args:
        func: 要执行的函数
        return_on_error: 遇到异常时返回的值
        logger: 日志记录器
    
    Returns:
        函数执行结果或 return_on_error
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        if logger:
            logger.error(f'safe_execute 捕获异常: {str(e)}', exc_info=True)
        return return_on_error


class ThreadExceptionHandler:
    """
    线程异常处理器
    
    用于捕获和管理多线程环境中的异常。
    """
    
    def __init__(self) -> None:
        self._exceptions: list = []
        self._lock = threading.Lock()
    
    def wrap(self, func: Callable) -> Callable:
        """
        包装函数以捕获异常
        
        Args:
            func: 要包装的函数
        
        Returns:
            包装后的函数
        """
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                with self._lock:
                    self._exceptions.append(e)
                logging.getLogger('perf_test').error(
                    f'线程异常: {str(e)}',
                    exc_info=True
                )
        return wrapper
    
    def get_exceptions(self) -> list:
        """
        获取所有捕获的异常
        
        Returns:
            异常列表
        """
        with self._lock:
            return list(self._exceptions)
    
    def clear_exceptions(self) -> None:
        """清除所有捕获的异常"""
        with self._lock:
            self._exceptions.clear()
    
    def has_exceptions(self) -> bool:
        """检查是否有未处理的异常"""
        with self._lock:
            return len(self._exceptions) > 0
