"""
采集器抽象基类

定义采集器的统一接口，所有具体采集器必须继承此类并实现抽象方法。
"""

import threading
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from model.perf_data import PerfData


class BaseCollector(ABC):
    """
    采集器抽象基类

    定义性能数据采集器的标准接口。
    """

    def __init__(self, config: Dict[str, Any], device_id: Optional[str] = None) -> None:
        """
        初始化采集器

        Args:
            config: 采集器配置字典
            device_id: 设备ID，None表示自动检测
        """
        self.config: Dict[str, Any] = config
        self.device_id: Optional[str] = device_id
        self._running: bool = False
        self._lock: threading.Lock = threading.Lock()
        self.logger: logging.Logger = logging.getLogger('perf_test')

    @abstractmethod
    def start(self) -> None:
        """
        启动采集

        开始定期采集性能数据。
        """
        pass

    @abstractmethod
    def stop(self) -> None:
        """
        停止采集

        停止数据采集并清理资源。
        """
        pass

    @abstractmethod
    def collect(self) -> PerfData:
        """
        执行单次数据采集

        Returns:
            性能数据对象
        """
        pass

    @abstractmethod
    def _parse_output(self, raw_output: str) -> PerfData:
        """
        解析原始输出为性能数据对象

        Args:
            raw_output: 原始命令输出

        Returns:
            解析后的性能数据对象
        """
        pass

    @property
    def running(self) -> bool:
        """
        检查采集器是否正在运行

        Returns:
            True表示正在运行，False表示已停止
        """
        with self._lock:
            return self._running

    def _get_adb_command(self) -> str:
        """
        获取ADB命令前缀

        Returns:
            ADB命令前缀，包含设备指定
        """
        adb_path: str = self.config.get('adb', {}).get('adb_path', 'adb')
        
        if self.device_id:
            return f'{adb_path} -s {self.device_id}'
        
        return adb_path
