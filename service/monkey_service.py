"""
Monkey测试服务

负责Monkey测试的启动、监控和管理。
"""

import logging
from typing import Dict, Optional

from model.test_result import TestResult
from utils.monkey_runner import MonkeyRunner, MonkeyConfig


class MonkeyService:
    """
    Monkey测试服务类

    提供Monkey测试的启动、停止和状态查询功能。
    """

    def __init__(self, config: Dict[str, any], test_result: TestResult):
        """
        初始化Monkey服务

        Args:
            config: 配置字典
            test_result: 测试结果对象
        """
        self.config = config
        self.test_result = test_result
        
        adb_path = config.get('adb', {}).get('adb_path', 'adb')
        device_id = config.get('device', {}).get('device_id')
        self.runner = MonkeyRunner(adb_path=adb_path, device_id=device_id)
        
        self.logger = logging.getLogger('perf_test')

    def start_monkey(self) -> bool:
        """
        启动Monkey测试

        根据配置构建Monkey命令并执行。
        
        Returns:
            True表示启动成功，False表示失败
        """
        monkey_config = self.config.get('monkey', {})
        
        # 构建Monkey配置
        config = MonkeyConfig(
            package=monkey_config.get('package', ''),
            count=monkey_config.get('count', 10000),
            throttle=monkey_config.get('throttle', 100),
            seed=monkey_config.get('seed'),
            additional_args=monkey_config.get('additional_args', [])
        )
        
        return self.runner.start(config)

    def stop_monkey(self) -> bool:
        """
        停止Monkey测试
        
        Returns:
            True表示停止成功，False表示失败
        """
        return self.runner.stop()

    def get_status(self) -> str:
        """
        获取Monkey测试状态

        Returns:
            状态字符串 (RUNNING/STOPPED)
        """
        return 'RUNNING' if self.runner.is_running() else 'STOPPED'

    def wait_completion(self, timeout: Optional[int] = None) -> None:
        """
        等待Monkey测试完成

        Args:
            timeout: 超时时间（秒），None表示无限等待
        """
        self.runner.wait_for_completion(timeout)
        self.logger.info('Monkey测试执行完成')

    def get_output(self) -> str:
        """
        获取Monkey输出日志
        
        Returns:
            输出日志字符串
        """
        return self.runner.get_output()
