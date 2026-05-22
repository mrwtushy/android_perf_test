"""
文件工具函数

提供文件和目录操作的辅助功能。
"""

import os
from pathlib import Path
from typing import List


def ensure_directory(path: str) -> Path:
    """
    确保目录存在，如果不存在则创建

    Args:
        path: 目录路径

    Returns:
        目录路径对象
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def get_file_size(file_path: str) -> int:
    """
    获取文件大小

    Args:
        file_path: 文件路径

    Returns:
        文件大小（字节）
    """
    return os.path.getsize(file_path)


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小

    Args:
        size_bytes: 文件大小（字节）

    Returns:
        格式化的文件大小字符串
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def generate_file_name(prefix: str, suffix: str = ".csv") -> str:
    """
    生成带时间戳的文件名

    Args:
        prefix: 文件名前缀
        suffix: 文件扩展名

    Returns:
        生成的文件名
    """
    from utils.time_utils import get_current_timestamp
    return f"{prefix}_{get_current_timestamp()}{suffix}"


def list_files(directory: str, pattern: str = "*") -> list:
    """
    列出目录中的文件

    Args:
        directory: 目录路径
        pattern: 文件匹配模式

    Returns:
        文件路径列表
    """
    dir_path = Path(directory)
    return sorted(dir_path.glob(pattern))


def read_file(file_path: str) -> str:
    """
    读取文件内容

    Args:
        file_path: 文件路径

    Returns:
        文件内容字符串
    """
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def write_file(file_path: str, content: str) -> None:
    """
    写入文件内容

    Args:
        file_path: 文件路径
        content: 要写入的内容
    """
    ensure_directory(str(Path(file_path).parent))
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def append_file(file_path: str, content: str) -> None:
    """
    追加内容到文件

    Args:
        file_path: 文件路径
        content: 要追加的内容
    """
    ensure_directory(str(Path(file_path).parent))
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(content)


def delete_file(file_path: str) -> bool:
    """
    删除文件

    Args:
        file_path: 文件路径

    Returns:
        是否删除成功
    """
    try:
        os.remove(file_path)
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False


def cleanup_old_files(directory: str, pattern: str, keep_count: int = 3) -> int:
    """
    清理目录中的旧文件，只保留最新的指定数量

    Args:
        directory: 目录路径
        pattern: 文件匹配模式（如 "cpu_*.csv"）
        keep_count: 保留的文件数量

    Returns:
        删除的文件数量
    """
    dir_path = Path(directory)
    if not dir_path.exists():
        return 0

    files = sorted(dir_path.glob(pattern), key=lambda x: x.stat().st_mtime, reverse=True)
    files_to_delete = files[keep_count:]

    deleted_count = 0
    for file_path in files_to_delete:
        try:
            file_path.unlink()
            deleted_count += 1
        except Exception:
            pass

    return deleted_count
