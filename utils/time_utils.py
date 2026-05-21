"""
时间工具函数

提供时间相关的辅助功能。
"""

from datetime import datetime, timedelta
from typing import Optional


def get_current_timestamp() -> str:
    """
    获取当前时间戳字符串

    Returns:
        格式化的时间戳字符串，格式为 YYYYMMDD_HHMMSS
    """
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def get_current_datetime() -> datetime:
    """
    获取当前日期时间

    Returns:
        当前日期时间对象
    """
    return datetime.now()


def format_datetime(dt: datetime, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
    """
    格式化日期时间

    Args:
        dt: 日期时间对象
        format_str: 格式化字符串

    Returns:
        格式化后的字符串
    """
    return dt.strftime(format_str)


def parse_datetime(date_str: str, format_str: str = '%Y-%m-%d %H:%M:%S') -> datetime:
    """
    解析日期时间字符串

    Args:
        date_str: 日期时间字符串
        format_str: 格式字符串

    Returns:
        日期时间对象
    """
    return datetime.strptime(date_str, format_str)


def calculate_duration(start_time: datetime, end_time: Optional[datetime] = None) -> timedelta:
    """
    计算时间间隔

    Args:
        start_time: 开始时间
        end_time: 结束时间，默认为当前时间

    Returns:
        时间间隔对象
    """
    if end_time is None:
        end_time = datetime.now()
    return end_time - start_time


def format_duration(duration: timedelta) -> str:
    """
    格式化时间间隔

    Args:
        duration: 时间间隔对象

    Returns:
        格式化的时间间隔字符串
    """
    hours = duration.seconds // 3600
    minutes = (duration.seconds % 3600) // 60
    seconds = duration.seconds % 60
    milliseconds = duration.microseconds // 1000
    
    if hours > 0:
        return f'{hours}小时{minutes}分钟{seconds}秒{milliseconds}毫秒'
    elif minutes > 0:
        return f'{minutes}分钟{seconds}秒{milliseconds}毫秒'
    elif seconds > 0:
        return f'{seconds}秒{milliseconds}毫秒'
    else:
        return f'{milliseconds}毫秒'
