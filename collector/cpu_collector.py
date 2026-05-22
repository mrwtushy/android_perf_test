"""
CPU 采集器

负责采集 Android 设备的 CPU 使用率数据。
"""

import csv
import logging
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from collector.base_collector import BaseCollector
from core.exceptions import AdbError, handle_errors
from model.perf_data import PerfData
from utils.adb_manager import AdbManager


class CpuCollector(BaseCollector):
    """
    CPU 采集器类

    通过 adb shell top 命令采集设备的 CPU 使用率数据。
    """

    def __init__(self, config: Dict[str, Any], device_id: Optional[str] = None):
        """
        初始化 CPU 采集器

        Args:
            config: 采集器配置字典
            device_id: 设备 ID，None 表示自动检测
        """
        super().__init__(config, device_id)

        self.adb_manager = AdbManager(
            adb_path=config.get("adb", {}).get("adb_path", "adb"),
            timeout=config.get("adb", {}).get("timeout", 30)
        )

        self.interval = config.get("collectors", {}).get("cpu", {}).get("interval", 1000) / 1000.0
        self.output_dir = Path(config.get("global", {}).get("output_dir", "./output"))
        self.csv_path = self.output_dir / "csv"
        self.package = config.get("monkey", {}).get("package", "")

        self._data_buffer: List[PerfData] = []
        self._buffer_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._csv_file: Optional[str] = None

        self.logger.info(f"CPU 采集器初始化完成，采集间隔：{self.interval}秒")

    def start(self) -> None:
        """
        启动 CPU 采集

        启动后台线程定时采集 CPU 数据。
        """
        if self._running:
            self.logger.warning("CPU 采集器已经在运行中")
            return

        self._running = True
        self._data_buffer = []

        # 确保输出目录存在
        self.csv_path.mkdir(parents=True, exist_ok=True)

        # 生成 CSV 文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._csv_file = str(self.csv_path / f"cpu_{timestamp}.csv")

        # 初始化 CSV 文件
        self._init_csv()

        # 启动采集线程
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

        self.logger.info(f"CPU 采集器已启动，数据保存到：{self._csv_file}")

    def stop(self) -> None:
        """
        停止 CPU 采集

        停止采集线程并保存剩余数据。
        """
        if not self._running:
            self.logger.warning("CPU 采集器未运行")
            return

        self._running = False

        if self._thread:
            self._thread.join(timeout=2.0)

        # 保存剩余数据到CSV，但不清空缓冲区（数据需要被get_data()获取）
        self._save_buffer(keep_data=True)

        self.logger.info("CPU 采集器已停止")

    @handle_errors(return_on_error=None)
    def collect(self) -> PerfData:
        """
        执行单次 CPU 数据采集

        Returns:
            PerfData 对象，包含 CPU 使用率数据

        Raises:
            AdbError: ADB 命令执行失败时
        """
        # 使用 dumpsys cpuinfo 获取 CPU 使用率（比 top 命令更兼容）
        command = "dumpsys cpuinfo"

        result = self.adb_manager.shell(command, self.device_id)

        if result.success:
            return self._parse_output(result.output)
        # 抛出异常
        raise AdbError(
            message=f"ADB 命令执行失败: {result.error}",
            command=command,
            return_code=result.return_code
        )

    def _parse_output(self, raw_output: str) -> PerfData:
        """
        解析 dumpsys cpuinfo 输出为 PerfData 对象

        Args:
            raw_output: dumpsys cpuinfo 命令的原始输出

        Returns:
            解析后的 PerfData 对象
        """
        timestamp = datetime.now()
        device_id = self.device_id or "unknown"

        # 解析 dumpsys cpuinfo 输出
        # 格式示例: 6.3% 19221/com.bento.justfab: 4% user + 2.3% kernel
        cpu_usage = 0.0

        lines = raw_output.strip().split("\n")
        for line in lines:
            line = line.strip()
            if line and self.package and self.package in line:
                # 找到包含目标包名的行
                # 提取开头的 CPU% 数值
                try:
                    # 格式: "6.3% 19221/com.bento.justfab: ..."
                    parts = line.split()
                    if parts:
                        cpu_str = parts[0]  # "6.3%"
                        cpu_usage = float(cpu_str.rstrip("%"))
                    break
                except (ValueError, IndexError):
                    continue

        return PerfData(
            timestamp=timestamp,
            device_id=device_id,
            metric_type="CPU",
            value=cpu_usage,
            unit="%",
            raw_data=raw_output
        )

    def _run(self) -> None:
        """
        采集线程主循环（内部方法）

        定时采集 CPU 数据并保存到缓冲区。
        """
        self.logger.debug("CPU 采集线程启动")

        while self._running:
            try:
                # 采集数据
                data = self.collect()

                if data is None:
                    self.logger.debug("采集返回空数据")
                    time.sleep(self.interval)
                    continue

                # 添加到缓冲区
                with self._buffer_lock:
                    self._data_buffer.append(data)

                # 定期保存到 CSV（每 10 条数据）
                if len(self._data_buffer) >= 10:
                    self._save_buffer()

                # 等待下次采集
                time.sleep(self.interval)

            except AdbError as e:
                self.logger.warning(f"ADB 错误（可恢复）: {e}")
                time.sleep(self.interval)
            except Exception as e:
                self.logger.error(f"未预期异常: {e}", exc_info=True)
                # 非预期异常，等待更长时间后继续
                time.sleep(max(self.interval, 5.0))

        self.logger.debug("CPU 采集线程退出")

    def _init_csv(self) -> None:
        """
        初始化 CSV 文件（内部方法）

        写入 CSV 表头。
        """
        if not self._csv_file:
            return

        with open(self._csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "device_id", "metric_type", "value", "unit"])
            f.flush()

    def _save_buffer(self, keep_data: bool = False) -> None:
        """
        保存缓冲区数据到 CSV 文件（内部方法）

        Args:
            keep_data: 是否保留缓冲区数据，默认False（清空）
        """
        with self._buffer_lock:
            if not self._data_buffer or not self._csv_file:
                return

            with open(self._csv_file, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                for data in self._data_buffer:
                    writer.writerow([
                        data.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        data.device_id,
                        data.metric_type,
                        data.value,
                        data.unit
                    ])
                f.flush()

            if not keep_data:
                self._data_buffer = []

    def get_data(self) -> List[PerfData]:
        """
        获取已采集的数据

        Returns:
            PerfData 对象列表
        """
        with self._buffer_lock:
            return self._data_buffer.copy()

    def get_csv_path(self) -> Optional[str]:
        """
        获取 CSV 文件路径

        Returns:
            CSV 文件路径，如果未启动返回 None
        """
        return self._csv_file


def main():
    """
    CPU 采集器演示示例
    """
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


    # 配置
    config = {
        "adb": {
            "adb_path": "adb",
            "timeout": 30
        },
        "collectors": {
            "cpu": {
                "interval": 1000  # 1 秒
            }
        },
        "global": {
            "output_dir": "./output"
        },
        "monkey": {
            "package": ""  # 可设置特定包名
        }
    }

    # 创建采集器
    collector = CpuCollector(config)



    try:
        # 启动采集
        collector.start()

        # 运行 10 秒
        time.sleep(10)

        # 获取数据
        data = collector.get_data()

        if data:
            for _i, _item in enumerate(data[:5], 1):
                pass

        # 显示 CSV 文件路径
        csv_path = collector.get_csv_path()
        if csv_path:
            pass

    except KeyboardInterrupt:
        pass
    finally:
        # 停止采集
        collector.stop()



if __name__ == "__main__":
    main()
