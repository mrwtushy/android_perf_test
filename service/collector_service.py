"""
采集服务

负责协调和管理各采集器的工作。
"""

import threading
import time
from typing import Dict, Optional

from collector.cpu_collector import CpuCollector
from collector.fps_collector import FpsCollector
from collector.logcat_collector import LogcatCollector
from collector.mem_collector import MemCollector
from core.exceptions import ServiceError
from core.logging import get_logger
from model.test_result import TestResult


class CollectorService:
    """
    采集服务类

    负责管理所有数据采集器的启动、调度和停止。

    设计原则：
    - 幂等性：多次调用 start/stop 不会产生副作用
    - 线程安全：使用锁保护共享状态
    - 生命周期统一：采集器由服务统一创建和销毁
    - 无重复采集：采集器内部自行管理采集线程
    """

    def __init__(self, config: Dict[str, any], test_result: TestResult):
        """
        初始化采集服务

        Args:
            config: 配置字典
            test_result: 测试结果对象
        """
        self.config = config
        self.test_result = test_result
        self.collectors: Dict[str, any] = {}
        self._running = False
        self._lock = threading.Lock()
        self._start_time: Optional[float] = None
        self.logger = get_logger("collector_service")
        self.logger.info("CollectorService 初始化完成")

    def start_collection(self) -> None:
        """
        启动所有启用的采集器

        幂等性保证：多次调用不会重复启动
        线程安全：使用锁保护状态转换
        """
        with self._lock:
            if self._running:
                self.logger.warning("采集服务已在运行中，忽略重复启动请求")
                return

            collectors_config = self.config.get("collectors", {})
            device_id = self.config.get("device", {}).get("device_id")

            # 初始化采集器（确保每个采集器只创建一次）
            self.collectors = {}

            if collectors_config.get("cpu", {}).get("enabled", False):
                self.collectors["cpu"] = CpuCollector(self.config, device_id)
                self.logger.debug("CPU 采集器已创建")

            if collectors_config.get("memory", {}).get("enabled", False):
                self.collectors["memory"] = MemCollector(self.config, device_id)
                self.logger.debug("内存采集器已创建")

            if collectors_config.get("fps", {}).get("enabled", False):
                self.collectors["fps"] = FpsCollector(self.config, device_id)
                self.logger.debug("FPS 采集器已创建")

            if collectors_config.get("logcat", {}).get("enabled", False):
                self.collectors["logcat"] = LogcatCollector(self.config, device_id)
                self.logger.debug("Logcat 采集器已创建")

            # 启动每个采集器（采集器内部自行管理线程）
            started_count = 0
            for name, collector in self.collectors.items():
                try:
                    collector.start()
                    started_count += 1
                    self.logger.debug(f"{name} 采集器已启动")
                except Exception as e:
                    self.logger.error(f"启动 {name} 采集器失败: {e}", exc_info=True)
                    # 尝试停止已启动的采集器
                    self._stop_all_collectors()
                    raise ServiceError(f"启动采集器失败: {name}") from e

            self._running = True
            self._start_time = time.time()
            self.logger.info(f"采集服务已启动，共 {started_count} 个采集器")

    def stop_collection(self, timeout: int = 30) -> None:
        """
        停止所有采集器

        幂等性保证：多次调用不会产生错误
        线程安全：使用锁保护状态转换
        资源清理：确保所有线程正确退出，防止线程泄漏

        Args:
            timeout: 停止超时时间（秒），默认30秒
        """
        with self._lock:
            if not self._running:
                self.logger.warning("采集服务未运行，忽略停止请求")
                return

            start_time = time.time()
            self._stop_all_collectors(timeout)

            elapsed = time.time() - start_time
            self.logger.debug(f"采集器停止耗时: {elapsed:.2f}秒")

            self._running = False
            self._start_time = None
            self.collectors = {}  # 清理采集器实例
            self.logger.info("采集服务已停止")

    def _stop_all_collectors(self, timeout: int = 30) -> None:
        """
        停止所有已启动的采集器（内部方法）

        保证所有采集器都能正确停止，即使某个采集器停止失败也不影响其他采集器

        Args:
            timeout: 单个采集器停止超时时间（秒）
        """
        stopped_count = 0
        failed_count = 0

        for name, collector in self.collectors.items():
            try:
                # 尝试优雅停止
                collector.stop()

                # 等待采集器停止
                wait_start = time.time()
                while getattr(collector, "running", False) and (time.time() - wait_start) < timeout:
                    time.sleep(0.1)

                # 将采集的数据添加到测试结果
                if hasattr(collector, "get_data"):
                    try:
                        collected_data = collector.get_data()
                        if collected_data:
                            for data in collected_data:
                                self.test_result.add_perf_data(data)
                            self.logger.debug(f"{name} 采集器已收集 {len(collected_data)} 条数据")
                    except Exception as e:
                        self.logger.error(f"获取 {name} 采集器数据失败: {e}", exc_info=True)

                if getattr(collector, "running", False):
                    self.logger.warning(f"{name} 采集器停止超时")
                    failed_count += 1
                else:
                    stopped_count += 1
                    self.logger.debug(f"{name} 采集器已停止")

            except Exception as e:
                self.logger.error(f"停止 {name} 采集器失败: {e}", exc_info=True)
                failed_count += 1

        if failed_count > 0:
            self.logger.warning(f"停止完成，但有 {failed_count} 个采集器停止失败")

        self.logger.info(f"已停止 {stopped_count} 个采集器")

    def get_collector(self, name: str):
        """
        获取指定名称的采集器

        Args:
            name: 采集器名称 (cpu/memory/fps/logcat)

        Returns:
            采集器实例，如果不存在返回 None
        """
        with self._lock:
            return self.collectors.get(name)

    def is_running(self) -> bool:
        """
        检查采集服务是否正在运行

        Returns:
            True 表示正在运行，False 表示已停止
        """
        with self._lock:
            return self._running

    def get_collector_status(self) -> Dict[str, bool]:
        """
        获取所有采集器的运行状态

        Returns:
            字典，key 为采集器名称，value 为运行状态
        """
        with self._lock:
            status = {}
            for name, collector in self.collectors.items():
                try:
                    status[name] = getattr(collector, "running", False)
                except Exception as e:
                    self.logger.error(f"获取 {name} 采集器状态失败: {e}")
                    status[name] = False
            return status

    def check_health(self) -> Dict[str, bool]:
        """
        检查所有采集器的健康状态

        Returns:
            字典，key 为采集器名称，value 为健康状态（True 表示健康）
        """
        with self._lock:
            health = {}
            for name, collector in self.collectors.items():
                try:
                    # 检查线程是否存活
                    thread_alive = False
                    if hasattr(collector, "_thread") and collector._thread:
                        thread_alive = collector._thread.is_alive()

                    # 检查运行状态
                    is_running = getattr(collector, "running", False)

                    # 综合判断健康状态
                    health[name] = thread_alive and is_running

                    if not health[name]:
                        self.logger.warning(f"{name} 采集器状态异常: 线程={thread_alive}, 运行中={is_running}")

                except Exception as e:
                    self.logger.error(f"检查 {name} 采集器健康状态失败: {e}")
                    health[name] = False

            return health

    def get_running_collectors(self) -> list:
        """
        获取当前运行中的采集器名称列表

        Returns:
            运行中采集器名称列表
        """
        with self._lock:
            return [name for name, collector in self.collectors.items()
                    if getattr(collector, "running", False)]

    def get_uptime(self) -> Optional[float]:
        """
        获取服务运行时长（秒）

        Returns:
            运行时长（秒），如果未运行返回 None
        """
        with self._lock:
            if self._start_time and self._running:
                return time.time() - self._start_time
            return None
