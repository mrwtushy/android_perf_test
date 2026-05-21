"""
测试控制器

负责协调测试流程，管理测试的启动、执行和结束。
"""

from typing import Any, Dict, Optional
import logging

from model.test_result import TestResult
from service.collector_service import CollectorService
from service.monkey_service import MonkeyService
from service.report_service import ReportService
from utils.file_utils import generate_file_name
from utils.time_utils import get_current_datetime


class TestController:
    """
    测试控制器类

    负责管理整个性能测试流程的生命周期。
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """
        初始化测试控制器

        Args:
            config: 配置字典
        """
        self.config: Dict[str, Any] = config
        self.logger: logging.Logger = logging.getLogger('perf_test')
        self.test_result: Optional[TestResult] = None
        self.monkey_service: Optional[MonkeyService] = None
        self.collector_service: Optional[CollectorService] = None
        self.report_service: Optional[ReportService] = None

    def start_test(self) -> TestResult:
        """
        启动性能测试

        Returns:
            测试结果对象
        """
        self.logger.info('开始执行性能测试')
        
        # 初始化测试结果
        self.test_result = self._init_test_result()
        
        try:
            # 初始化服务
            self._init_services()
            
            # 启动数据采集
            self.collector_service.start_collection()
            
            # 启动Monkey测试
            self.monkey_service.start_monkey()
            
            # 等待Monkey完成
            self.monkey_service.wait_completion()
            
            # 停止数据采集
            self.collector_service.stop_collection()
            
            # 生成报告
            self.report_service.generate_report(self.test_result)
            
            # 标记测试完成
            self.test_result.complete()
            
            self.logger.info('性能测试完成')
            
        except Exception as e:
            self.logger.error(f'测试执行失败: {str(e)}', exc_info=True)
            self.test_result.fail()
            raise
        
        return self.test_result

    def _init_test_result(self) -> TestResult:
        """
        初始化测试结果对象

        Returns:
            测试结果对象
        """
        test_id: str = generate_file_name('test', '')
        app_package: str = self.config.get('monkey', {}).get('package', '')
        return TestResult(
            test_id=test_id,
            app_package=app_package,
            start_time=get_current_datetime()
        )

    def _init_services(self) -> None:
        """
        初始化各服务模块
        """
        self.monkey_service = MonkeyService(self.config, self.test_result)
        self.collector_service = CollectorService(self.config, self.test_result)
        self.report_service = ReportService(self.config)
        
        self.logger.debug('所有服务初始化完成')
