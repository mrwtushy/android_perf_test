"""
核心模块

提供项目的核心基础设施，包括异常处理、依赖注入等。
"""

from .exceptions import (
    # 枚举类型
    SeverityLevel,
    ErrorCode,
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
    safe_execute,
    ThreadExceptionHandler
)

__all__ = [
    # 枚举类型
    'SeverityLevel',
    'ErrorCode',
    # 基础异常
    'PerfTestError',
    # 业务域异常
    'DomainError',
    'ValidationError',
    'ConfigurationError',
    'BusinessRuleError',
    # 基础设施异常
    'InfrastructureError',
    'AdbError',
    'DeviceError',
    'FileSystemError',
    'NetworkError',
    # 应用层异常
    'ApplicationError',
    'CollectorError',
    'MonkeyError',
    'ReportError',
    'ServiceError',
    # 工具
    'handle_errors',
    'ErrorHandler',
    'reraise_with_context',
    'safe_execute',
    'ThreadExceptionHandler'
]