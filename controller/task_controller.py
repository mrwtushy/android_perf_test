"""
任务控制器模块

负责控制测试流程，包括启动/停止 Monkey 和所有 Collector，
管理线程生命周期，控制测试时长。
"""

import logging
import threading
import time
import os
from typing import Dict, List, Optional, Any
from pathlib import Path

# 导入必要的模块
from utils.adb_manager import AdbManager
from utils.monkey_runner import MonkeyRunner, MonkeyConfig
from collector.cpu_collector import CpuCollector
from collector.mem_collector import MemCollector
from collector.fps_collector import FpsCollector
from collector.logcat_collector import LogcatCollector

logger = logging.getLogger('perf_test')


class TaskController:
    """
    任务控制器类

    负责协调 Monkey 测试和性能数据采集的执行流程。
    """

    def __init__(self, config: Dict[str, Any]):
        """
        初始化任务控制器

        Args:
            config: 配置字典，包含 adb、monkey、global 等配置项
        """
        self.config = config
        self.adb_manager = AdbManager(
            adb_path=config.get('adb', {}).get('adb_path', 'adb'),
            timeout=config.get('adb', {}).get('timeout', 30)
        )
        
        # 输出目录配置
        self.output_dir = Path(config.get('global', {}).get('output_dir', './output'))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 测试时长（秒）
        self.test_duration = config.get('monkey', {}).get('test_duration', 300)
        
        # 设备 ID
        self.device_id = None
        
        # 组件实例
        self.monkey_runner = None
        self.collectors: List[Any] = []
        
        # 线程管理
        self._stop_event = threading.Event()
        self._test_thread = None
        
        # 测试状态
        self.test_start_time = None
        self.test_end_time = None
        self.test_result = {
            'success': False,
            'message': '',
            'duration': 0,
            'crash_count': 0,
            'anr_count': 0
        }
        
        logger.info('TaskController 初始化完成')

    def _initialize_components(self) -> bool:
        """
        初始化所有组件

        Returns:
            bool: 初始化是否成功
        """
        try:
            # 获取设备列表
            devices, result = self.adb_manager.get_devices()
            if not result.success or not devices:
                logger.error('未找到连接的设备')
                return False
            
            # 使用第一个设备
            self.device_id = devices[0].device_id
            logger.info(f'使用设备: {self.device_id}')
            
            # 创建 MonkeyRunner
            adb_path = self.config.get('adb', {}).get('adb_path', 'adb')
            self.monkey_runner = MonkeyRunner(adb_path=adb_path, device_id=self.device_id)
            
            # 创建采集器
            self.collectors = []
            
            # CPU 采集器
            cpu_collector = CpuCollector(self.config, self.device_id)
            self.collectors.append(cpu_collector)
            
            # 内存采集器
            mem_collector = MemCollector(self.config, self.device_id)
            self.collectors.append(mem_collector)
            
            # FPS 采集器
            fps_collector = FpsCollector(self.config, self.device_id)
            self.collectors.append(fps_collector)
            
            # Logcat 采集器
            logcat_collector = LogcatCollector(self.config, self.device_id)
            self.collectors.append(logcat_collector)
            
            logger.info(f'已初始化 {len(self.collectors)} 个采集器')
            return True
            
        except Exception as e:
            logger.error(f'组件初始化失败: {e}', exc_info=True)
            return False

    def start(self) -> bool:
        """
        启动测试任务

        Returns:
            bool: 启动是否成功
        """
        logger.info('=' * 60)
        logger.info('开始执行性能测试任务')
        logger.info('=' * 60)
        
        # 初始化组件
        if not self._initialize_components():
            self.test_result['message'] = '组件初始化失败'
            return False
        
        try:
            # 1. 启动所有采集器
            logger.info('启动数据采集器...')
            for collector in self.collectors:
                collector.start()
                time.sleep(0.5)  # 给每个采集器启动时间
            
            # 2. 启动 Monkey
            logger.info('启动 Monkey 测试...')
            monkey_config = MonkeyConfig(
                package=self.config.get('monkey', {}).get('package', ''),
                count=self.config.get('monkey', {}).get('count', 10000),
                throttle=self.config.get('monkey', {}).get('throttle', 100),
                seed=self.config.get('monkey', {}).get('seed', None),
                pct_touch=self.config.get('monkey', {}).get('pct_touch', 50),
                pct_motion=self.config.get('monkey', {}).get('pct_motion', 30),
                pct_trackball=self.config.get('monkey', {}).get('pct_trackball', 10),
                pct_nav=self.config.get('monkey', {}).get('pct_nav', 5),
                pct_syskeys=self.config.get('monkey', {}).get('pct_syskeys', 5),
                ignore_crashes=True,
                ignore_timeouts=True,
                ignore_security_exceptions=True,
                monitor_native_crashes=True
            )
            monkey_success = self.monkey_runner.start(monkey_config)
            
            if not monkey_success:
                logger.error('Monkey 启动失败')
                self._stop_collectors()
                self.test_result['message'] = 'Monkey 启动失败'
                return False
            
            self.test_start_time = time.time()
            
            # 3. 创建测试线程监控
            self._test_thread = threading.Thread(target=self._monitor_test, daemon=True)
            self._test_thread.start()
            
            logger.info(f'测试已启动，预计时长: {self.test_duration}秒')
            return True
            
        except Exception as e:
            logger.error(f'测试启动失败: {e}', exc_info=True)
            self._stop_collectors()
            self.test_result['message'] = f'测试启动失败: {e}'
            return False

    def _monitor_test(self) -> None:
        """
        监控测试执行状态
        """
        try:
            # 等待测试结束（通过停止事件或超时）
            end_time = self.test_start_time + self.test_duration
            
            while not self._stop_event.is_set():
                remaining = end_time - time.time()
                if remaining <= 0:
                    logger.info('测试时长已到达')
                    break
                
                # 检查 Monkey 状态
                if self.monkey_runner:
                    if not self.monkey_runner.is_running():
                        logger.info('Monkey 已停止')
                        break
                
                # 检查是否有严重错误（如多次崩溃）
                logcat_collector = self._get_collector(LogcatCollector)
                if logcat_collector:
                    crash_count = logcat_collector.get_crash_count()
                    if crash_count >= 5:  # 超过5次崩溃自动停止
                        logger.warning(f'检测到 {crash_count} 次崩溃，提前终止测试')
                        break
                
                time.sleep(1)
            
        except Exception as e:
            logger.error(f'测试监控异常: {e}', exc_info=True)
        finally:
            # 4. 停止所有采集器
            self._stop_collectors()
            
            # 5. 停止 Monkey（如果还在运行）
            if self.monkey_runner:
                self.monkey_runner.stop()
            
            # 6. 收集结果
            self._collect_results()
            
            # 7. 输出结果
            self._print_summary()

    def _get_collector(self, collector_type: type) -> Optional[Any]:
        """
        获取指定类型的采集器

        Args:
            collector_type: 采集器类型
        
        Returns:
            Optional[Any]: 采集器实例，如果未找到返回 None
        """
        for collector in self.collectors:
            if isinstance(collector, collector_type):
                return collector
        return None

    def _stop_collectors(self) -> None:
        """
        停止所有采集器
        """
        logger.info('停止数据采集器...')
        for collector in reversed(self.collectors):
            try:
                collector.stop()
            except Exception as e:
                logger.warning(f'停止采集器 {type(collector).__name__} 失败: {e}')
        
        logger.info('所有采集器已停止')

    def _collect_results(self) -> None:
        """
        收集测试结果
        """
        self.test_end_time = time.time()
        self.test_result['duration'] = round(self.test_end_time - self.test_start_time, 2)
        self.test_result['success'] = True
        self.test_result['message'] = '测试完成'
        
        # 收集崩溃和 ANR 统计
        logcat_collector = self._get_collector(LogcatCollector)
        if logcat_collector:
            self.test_result['crash_count'] = logcat_collector.get_crash_count()
            self.test_result['anr_count'] = logcat_collector.get_anr_count()

    def _print_summary(self) -> None:
        """
        打印测试总结
        """
        logger.info('=' * 60)
        logger.info('性能测试任务完成')
        logger.info('=' * 60)
        logger.info(f'测试时长: {self.test_result["duration"]}秒')
        logger.info(f'崩溃次数: {self.test_result["crash_count"]}')
        logger.info(f'ANR 次数: {self.test_result["anr_count"]}')
        
        # 输出各采集器的数据文件
        logger.info('\n输出文件列表:')
        for collector in self.collectors:
            csv_path = collector.get_csv_path()
            if csv_path:
                logger.info(f'  • {type(collector).__name__}: {csv_path}')
        
        logcat_collector = self._get_collector(LogcatCollector)
        if logcat_collector:
            log_path = logcat_collector.get_log_file()
            if log_path:
                logger.info(f'  • Logcat日志: {log_path}')
        
        logger.info('=' * 60)

    def stop(self) -> None:
        """
        优雅停止测试任务
        """
        logger.info('收到停止信号，正在优雅退出...')
        self._stop_event.set()
        
        # 等待测试线程结束
        if self._test_thread:
            self._test_thread.join(timeout=10)
        
        # 确保 Monkey 停止
        if self.monkey_runner:
            self.monkey_runner.stop()
        
        logger.info('任务已停止')

    def get_result(self) -> Dict[str, Any]:
        """
        获取测试结果

        Returns:
            Dict[str, Any]: 测试结果字典
        """
        return self.test_result

    def wait(self, timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        等待测试完成

        Args:
            timeout: 超时时间（秒），None 表示无限等待
        
        Returns:
            Dict[str, Any]: 测试结果字典
        """
        if self._test_thread:
            self._test_thread.join(timeout=timeout)
        return self.get_result()


def main():
    """
    演示入口函数
    """
    import yaml
    
    # 加载配置
    config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 创建控制器
    controller = TaskController(config)
    
    # 启动测试
    success = controller.start()
    if not success:
        print('测试启动失败')
        return
    
    # 等待测试完成
    print('测试进行中...')
    result = controller.wait()
    
    print(f'\n测试结果: {result}')


if __name__ == '__main__':
    main()
