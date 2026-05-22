"""
异常体系

定义项目中使用的统一异常类型。
"""

import logging
import time
from enum import Enum
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type


class SeverityLevel(Enum):
    """
    严重等级枚举
    """
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ErrorCode(Enum):
    """
    错误码枚举

    格式：{模块缩写}-{数字}
    """
    UNKNOWN_ERROR = ("UNK-0001", "未知错误")
    VALIDATION_ERROR = ("UNK-0002", "验证错误")
    ADB_ERROR = ("ADM-4001", "ADB 命令执行失败")
    ADB_TIMEOUT = ("ADM-4002", "ADB 命令超时")
    ADB_DEVICE_NOT_FOUND = ("ADM-4003", "设备未找到")
    CONFIG_ERROR = ("CFG-1001", "配置错误")
    CONFIG_NOT_FOUND = ("CFG-1002", "配置文件不存在")
    COLLECTOR_ERROR = ("CLT-2001", "采集器错误")
    COLLECTOR_TIMEOUT = ("CLT-2002", "采集超时")
    MONKEY_ERROR = ("MKY-3001", "Monkey 测试错误")
    REPORT_ERROR = ("RPT-6001", "报告生成错误")
    SERVICE_ERROR = ("SRV-7001", "服务错误")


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
        return f"[{code}] {code_desc}: {self.message}"

    def to_dict(self) -> dict:
        """
        将异常转换为字典，用于日志和序列化

        Returns:
            包含异常信息的字典
        """
        return {
            "type": self.__class__.__name__,
            "error_code": self.error_code.value[0],
            "error_message": self.error_code.value[1],
            "message": self.message,
            "module": self.module,
            "severity": self.severity.value,
            "retryable": self.retryable,
            "timestamp": self.timestamp,
            "cause": str(self.cause) if self.cause else None
        }


class ConfigurationError(PerfTestError):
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


class AdbError(PerfTestError):
    """
    ADB 异常

    ADB 命令执行失败时抛出。
    """

    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        module: Optional[str] = None,
        command: Optional[str] = None,
        return_code: Optional[int] = None
    ) -> None:
        super().__init__(
            message,
            error_code=ErrorCode.ADB_ERROR,
            module=module,
            cause=cause,
            retryable=True,
            severity=SeverityLevel.HIGH
        )
        self.command = command
        self.return_code = return_code


class CollectorError(PerfTestError):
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


class MonkeyError(PerfTestError):
    """
    Monkey 测试异常

    Monkey 测试执行过程中发生错误时抛出。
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


class ReportError(PerfTestError):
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


class ServiceError(PerfTestError):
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
        return_on_error: 遇到异常时返回的值（None 表示重新抛出）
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
                    (logger or logging.getLogger("perf_test")).error(
                        f"异常捕获：{func.__name__} - {str(e)}",
                        exc_info=True
                    )

                if return_on_error is not None:
                    return return_on_error
                raise PerfTestError(
                    message=str(e),
                    cause=e,
                    module=func.__module__,
                    retryable=False
                ) from e
            except Exception as e:
                (logger or logging.getLogger("perf_test")).error(
                    f"未预期异常：{func.__name__} - {str(e)}",
                    exc_info=True
                )
                if return_on_error is not None:
                    return return_on_error
                raise
        return wrapper
    return decorator
