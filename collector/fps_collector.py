"""
FPS 采集器

负责采集 Android 应用的帧率（FPS）数据。
"""

import csv
import logging
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from collector.base_collector import BaseCollector
from core.exceptions import AdbError, ConfigurationError, handle_errors
from model.perf_data import PerfData
from utils.adb_manager import AdbManager


class FpsCollector(BaseCollector):
    """
    FPS 采集器类

    通过 adb shell dumpsys gfxinfo 命令采集应用的帧率数据。
    """

    def __init__(self, config: Dict[str, Any], device_id: Optional[str] = None):
        """
        初始化 FPS 采集器

        Args:
            config: 采集器配置字典
            device_id: 设备 ID，None 表示自动检测
        """
        super().__init__(config, device_id)

        self.adb_manager = AdbManager(
            adb_path=config.get("adb", {}).get("adb_path", "adb"),
            timeout=config.get("adb", {}).get("timeout", 30)
        )

        self.interval = config.get("collectors", {}).get("fps", {}).get("interval", 1000) / 1000.0
        self.output_dir = Path(config.get("global", {}).get("output_dir", "./output"))
        self.csv_path = self.output_dir / "csv"
        self.package = config.get("monkey", {}).get("package", "")

        self._data_buffer: List[PerfData] = []
        self._buffer_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._csv_file: Optional[str] = None

        self.logger.info(f"FPS 采集器初始化完成，采集间隔：{self.interval}秒")

    def start(self) -> None:
        """
        启动 FPS 采集

        启动后台线程定时采集 FPS 数据。
        """
        if self._running:
            self.logger.warning("FPS 采集器已经在运行中")
            return

        self._running = True
        self._data_buffer = []

        # 确保输出目录存在
        self.csv_path.mkdir(parents=True, exist_ok=True)

        # 生成 CSV 文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._csv_file = str(self.csv_path / f"fps_{timestamp}.csv")

        # 初始化 CSV 文件
        self._init_csv()

        # 启动采集线程
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

        self.logger.info(f"FPS 采集器已启动，数据保存到：{self._csv_file}")

    def stop(self) -> None:
        """
        停止 FPS 采集

        停止采集线程并保存剩余数据。
        """
        if not self._running:
            self.logger.warning("FPS 采集器未运行")
            return

        self._running = False

        if self._thread:
            self._thread.join(timeout=2.0)

        # 保存剩余数据到CSV，但不清空缓冲区（数据需要被get_data()获取）
        self._save_buffer(keep_data=True)

        self.logger.info("FPS 采集器已停止")

    @handle_errors(return_on_error=None)
    def collect(self) -> PerfData:
        """
        执行单次 FPS 数据采集

        Returns:
            PerfData 对象，包含 FPS 数据

        Raises:
            AdbError: ADB 命令执行失败时
            ConfigurationError: 未指定包名时
        """
        # 构建 dumpsys gfxinfo 命令
        if not self.package:
            # 没有指定包名时抛出异常
            raise ConfigurationError(
                message="FPS 采集需要指定包名",
                config_key="monkey.package"
            )

        # 使用 dumpsys gfxinfo <package> 命令
        command = f"dumpsys gfxinfo {self.package}"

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
        解析 dumpsys gfxinfo 输出为 PerfData 对象

        Args:
            raw_output: dumpsys gfxinfo 的原始输出

        Returns:
            解析后的 PerfData 对象
        """
        timestamp = datetime.now()
        device_id = self.device_id or "unknown"

        # 解析 gfxinfo 输出，查找 Janky 帧信息
        # 关键指标：Janky 帧数、总帧数、平均帧时间
        fps = 0.0
        janky_count = 0
        total_frames = 0
        avg_frame_time = 0.0

        lines = raw_output.strip().split("\n")

        for line in lines:
            line = line.strip()

            # 查找 Janky 帧数
            if "Janky frames:" in line and "legacy" not in line:
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == "frames:" and i + 1 < len(parts):
                        try:
                            janky_count = int(parts[i + 1])
                        except ValueError:
                            pass

            # 查找总帧数（新版本格式）
            if "Total frames rendered:" in line:
                parts = line.split(":")
                if len(parts) >= 2:
                    try:
                        total_frames = int(parts[1].strip())
                    except ValueError:
                        pass
            # 旧版本格式
            elif "Total frames" in line and "rendered" not in line:
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == "frames" and i > 0:
                        try:
                            total_frames = int(parts[i - 1])
                        except ValueError:
                            pass

            # 从百分位数数据获取平均帧时间（更可靠）
            if "50th percentile:" in line:
                parts = line.split(":")
                if len(parts) >= 2:
                    value_str = parts[1].strip().replace("ms", "")
                    try:
                        avg_frame_time = float(value_str)
                    except ValueError:
                        pass

        # 计算 FPS
        if avg_frame_time > 0:
            fps = 1000.0 / avg_frame_time
            # 限制 FPS 在合理范围内（0-120）
            fps = max(0.0, min(120.0, fps))
            self.logger.debug(f"计算FPS: {fps:.1f} (50th percentile: {avg_frame_time:.2f}ms)")
        elif total_frames > 0:
            # 如果没有百分位数数据，使用默认帧时间估计
            fps = 60.0  # 默认假设60fps
            self.logger.debug(f"使用默认FPS: {fps:.1f}")

        # 将详细信息存入 raw_data
        raw_data = (
            f"FPS: {fps:.1f}, "
            f"Janky Frames: {janky_count}, "
            f"Total Frames: {total_frames}, "
            f"Avg Frame Time: {avg_frame_time:.2f}ms\n"
            f"{raw_output[:500]}"  # 限制原始数据长度
        )

        return PerfData(
            timestamp=timestamp,
            device_id=device_id,
            metric_type="FPS",
            value=fps,
            unit="fps",
            raw_data=raw_data
        )

    def _run(self) -> None:
        """
        采集线程主循环（内部方法）

        定时采集 FPS 数据并保存到缓冲区。
        """
        self.logger.debug("FPS 采集线程启动")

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

        self.logger.debug("FPS 采集线程退出")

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
    FPS 采集器演示示例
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
            "fps": {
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
    collector = FpsCollector(config)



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
