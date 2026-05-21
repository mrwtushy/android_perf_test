"""
Logcat 监控器

负责实时监听 Android 设备的 logcat 日志，检测 Crash 和 ANR 事件。
"""

import csv
import logging
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from collector.base_collector import BaseCollector
from model.perf_data import PerfData
from utils.adb_manager import AdbManager
from core.exceptions import AdbError, handle_errors


class LogcatCollector(BaseCollector):
    """
    Logcat 采集器类

    实时监听 logcat 日志，检测 Crash 和 ANR 事件。
    """

    def __init__(self, config: Dict[str, Any], device_id: Optional[str] = None):
        """
        初始化 Logcat 采集器

        Args:
            config: 采集器配置字典
            device_id: 设备 ID，None 表示自动检测
        """
        super().__init__(config, device_id)
        
        self.adb_manager = AdbManager(
            adb_path=config.get('adb', {}).get('adb_path', 'adb'),
            timeout=config.get('adb', {}).get('timeout', 30)
        )
        
        self.output_dir = Path(config.get('global', {}).get('output_dir', './output'))
        self.logs_dir = self.output_dir / 'logs'
        self.csv_path = self.output_dir / 'csv'
        self.package = config.get('monkey', {}).get('package', '')
        
        self._data_buffer: List[PerfData] = []
        self._buffer_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._csv_file: Optional[str] = None
        self._log_file: Optional[str] = None
        
        # 异常检测
        self._crash_count = 0
        self._anr_count = 0
        self._crash_patterns = [
            r'FATAL EXCEPTION',
            r'java.lang.RuntimeException',
            r'java.lang.NullPointerException',
            r'java.lang.OutOfMemoryError',
            r'android.content.ActivityNotFoundException',
            r'Process died',
            r'Crash occurred'
        ]
        self._anr_patterns = [
            r'ANR in',
            r'Application Not Responding',
            r'Input dispatching timed out',
            r'Binding service timed out'
        ]
        
        self.logger.info('Logcat 采集器初始化完成')

    def start(self) -> None:
        """
        启动 Logcat 采集

        启动后台线程持续监听 logcat 日志。
        """
        if self._running:
            self.logger.warning('Logcat 采集器已经在运行中')
            return
        
        self._running = True
        self._data_buffer = []
        self._crash_count = 0
        self._anr_count = 0
        
        # 确保输出目录存在
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.csv_path.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self._log_file = str(self.logs_dir / f'logcat_{timestamp}.log')
        self._csv_file = str(self.csv_path / f'logcat_{timestamp}.csv')
        
        # 初始化 CSV 文件
        self._init_csv()
        
        # 启动采集线程
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        
        self.logger.info(f'Logcat 采集器已启动，日志保存到：{self._log_file}')

    def stop(self) -> None:
        """
        停止 Logcat 采集

        停止采集线程并保存剩余数据。
        """
        if not self._running:
            self.logger.warning('Logcat 采集器未运行')
            return
        
        self._running = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
        
        # 保存剩余数据
        self._save_buffer()
        
        self.logger.info(f'Logcat 采集器已停止，发现 {self._crash_count} 次崩溃，{self._anr_count} 次 ANR')

    @handle_errors(return_on_error=None)
    def collect(self) -> PerfData:
        """
        执行单次 Logcat 数据采集

        Returns:
            PerfData 对象，包含日志数据
        
        Raises:
            CollectorError: 采集过程中发生错误时
        """
        # Logcat 是持续监听模式，单次采集返回当前状态
        return PerfData(
            timestamp=datetime.now(),
            device_id=self.device_id or 'unknown',
            metric_type='Logcat',
            value=float(self._crash_count + self._anr_count),
            unit='次',
            raw_data=f'Crash: {self._crash_count}, ANR: {self._anr_count}'
        )

    def _parse_output(self, raw_output: str) -> PerfData:
        """
        解析 logcat 输出为 PerfData 对象

        Args:
            raw_output: logcat 的原始输出

        Returns:
            解析后的 PerfData 对象
        """
        timestamp = datetime.now()
        device_id = self.device_id or 'unknown'
        
        # 检测异常
        crash_detected = len(re.findall('|'.join(self._crash_patterns), raw_output, re.IGNORECASE))
        anr_detected = len(re.findall('|'.join(self._anr_patterns), raw_output, re.IGNORECASE))
        
        # 更新计数
        self._crash_count += crash_detected
        self._anr_count += anr_detected
        
        # 保存日志到文件
        self._append_log(raw_output)
        
        return PerfData(
            timestamp=timestamp,
            device_id=device_id,
            metric_type='Logcat',
            value=float(crash_detected + anr_detected),
            unit='次',
            raw_data=raw_output[:500]  # 限制长度
        )

    def _run(self) -> None:
        """
        采集线程主循环（内部方法）

        持续监听 logcat 日志。
        """
        self.logger.debug('Logcat 采集线程启动')
        
        try:
            # 构建 logcat 命令
            cmd = [self.adb_manager.adb_path]
            if self.device_id:
                cmd.extend(['-s', self.device_id])
            cmd.extend(['logcat', '-v', 'time'])
            
            # 添加包名过滤（如果指定）
            if self.package:
                cmd.extend(['--pid', self._get_package_pid()])
            
            self.logger.debug(f'执行 logcat 命令：{" ".join(cmd)}')
            
            # 启动进程
            import subprocess
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # 持续读取输出
            while self._running:
                line = process.stdout.readline()
                if not line:
                    time.sleep(0.1)
                    continue
                
                line = line.strip()
                
                # 解析日志
                if line:
                    perf_data = self._parse_line(line)
                    
                    # 添加到缓冲区
                    with self._buffer_lock:
                        self._data_buffer.append(perf_data)
                    
                    # 定期保存到 CSV
                    if len(self._data_buffer) >= 10:
                        self._save_buffer()
            
            # 清理进程
            process.terminate()
            
        except AdbError as e:
            self.logger.warning(f'ADB 错误（可恢复）: {e}')
        except Exception as e:
            self.logger.error(f'未预期异常: {e}', exc_info=True)
        
        self.logger.debug('Logcat 采集线程退出')

    def _parse_line(self, line: str) -> PerfData:
        """
        解析单行 logcat 日志

        Args:
            line: 单行日志

        Returns:
            PerfData 对象
        """
        timestamp = datetime.now()
        device_id = self.device_id or 'unknown'
        
        # 检测异常
        is_crash = any(re.search(pattern, line, re.IGNORECASE) for pattern in self._crash_patterns)
        is_anr = any(re.search(pattern, line, re.IGNORECASE) for pattern in self._anr_patterns)
        
        # 更新计数
        if is_crash:
            self._crash_count += 1
            self.logger.warning(f'检测到崩溃：{line[:100]}')
        if is_anr:
            self._anr_count += 1
            self.logger.warning(f'检测到 ANR：{line[:100]}')
        
        # 保存日志
        self._append_log(line)
        
        value = 0.0
        if is_crash:
            value += 1.0
        if is_anr:
            value += 1.0
        
        return PerfData(
            timestamp=timestamp,
            device_id=device_id,
            metric_type='Logcat',
            value=value,
            unit='次',
            raw_data=line[:500]
        )

    def _get_package_pid(self) -> Optional[str]:
        """
        获取指定包名的进程 ID

        Returns:
            进程 ID，如果未找到返回 None
        """
        if not self.package:
            return None
        
        try:
            result = self.adb_manager.shell('ps | grep ' + self.package)
            if result.success and result.output:
                lines = result.output.strip().split('\n')
                if lines:
                    parts = lines[0].split()
                    if len(parts) >= 2:
                        return parts[1]  # PID 通常在第二列
        except Exception as e:
            self.logger.error(f'获取进程 ID 失败：{e}')
        
        return None

    def _init_csv(self) -> None:
        """
        初始化 CSV 文件（内部方法）

        写入 CSV 表头。
        """
        if not self._csv_file:
            return
        
        with open(self._csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'device_id', 'metric_type', 'value', 'unit'])
            f.flush()

    def _save_buffer(self) -> None:
        """
        保存缓冲区数据到 CSV 文件（内部方法）
        """
        with self._buffer_lock:
            if not self._data_buffer or not self._csv_file:
                return
            
            with open(self._csv_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                for data in self._data_buffer:
                    writer.writerow([
                        data.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                        data.device_id,
                        data.metric_type,
                        data.value,
                        data.unit
                    ])
                f.flush()
            
            self._data_buffer = []

    def _append_log(self, log_line: str) -> None:
        """
        追加日志到文件

        Args:
            log_line: 日志行
        """
        if not self._log_file:
            return
        
        try:
            with open(self._log_file, 'a', encoding='utf-8') as f:
                f.write(log_line + '\n')
        except Exception as e:
            self.logger.error(f'写入日志文件失败：{e}')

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

    def get_log_file(self) -> Optional[str]:
        """
        获取日志文件路径

        Returns:
            日志文件路径，如果未启动返回 None
        """
        return self._log_file

    def get_crash_count(self) -> int:
        """
        获取崩溃次数

        Returns:
            崩溃次数
        """
        return self._crash_count

    def get_anr_count(self) -> int:
        """
        获取 ANR 次数

        Returns:
            ANR 次数
        """
        return self._anr_count


def main():
    """
    Logcat 采集器演示示例
    """
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print('=' * 70)
    print('           Logcat 采集器演示')
    print('=' * 70)
    
    # 配置
    config = {
        'adb': {
            'adb_path': 'adb',
            'timeout': 30
        },
        'global': {
            'output_dir': './output'
        },
        'monkey': {
            'package': ''  # 可设置特定包名
        }
    }
    
    # 创建采集器
    collector = LogcatCollector(config)
    
    print('\n[配置信息]')
    print(f'  输出目录：{collector.output_dir}')
    print(f'  目标包名：{config["monkey"]["package"] or "所有进程"}')
    
    print('\n[开始采集]')
    print('  注意：请确保已连接 Android 设备')
    print('  按 Ctrl+C 停止采集')
    
    try:
        # 启动采集
        collector.start()
        
        # 运行 10 秒
        time.sleep(10)
        
        # 获取统计
        print('\n[采集结果]')
        print(f'  崩溃次数：{collector.get_crash_count()}')
        print(f'  ANR 次数：{collector.get_anr_count()}')
        
        # 显示文件路径
        log_file = collector.get_log_file()
        csv_path = collector.get_csv_path()
        if log_file:
            print('\n[日志文件]')
            print(f'  路径：{log_file}')
        if csv_path:
            print('\n[CSV 文件]')
            print(f'  路径：{csv_path}')
            
    except KeyboardInterrupt:
        print('\n  用户中断')
    finally:
        # 停止采集
        collector.stop()
    
    print('\n' + '=' * 70)
    print('                  演示完成')
    print('=' * 70)


if __name__ == '__main__':
    main()
