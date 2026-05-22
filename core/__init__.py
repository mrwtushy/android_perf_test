"""
核心模块

提供项目的核心基础设施，包括异常处理等。
"""

from .exceptions import (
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

__all__ = [
    # 枚举类型
    "ErrorCode",
    # 基础异常
    "PerfTestError",
    # 特定异常
    "ConfigurationError",
    "AdbError",
    "CollectorError",
    "MonkeyError",
    "ReportError",
    "ServiceError",
    # 工具
    "handle_errors",
]