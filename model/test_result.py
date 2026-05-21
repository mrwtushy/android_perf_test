"""
测试结果模型

定义测试结果的数据结构和相关操作。
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional

from model.perf_data import PerfData


@dataclass
class TestResult:
    """
    测试结果模型

    用于存储完整的测试结果数据。
    """

    test_id: str
    """测试唯一标识"""
    
    app_package: str
    """被测应用包名"""
    
    start_time: datetime
    """测试开始时间"""
    
    end_time: Optional[datetime] = None
    """测试结束时间"""
    
    duration: Optional[timedelta] = None
    """测试时长"""
    
    perf_data_list: List[PerfData] = field(default_factory=list)
    """性能数据列表"""
    
    monkey_log: Optional[str] = None
    """Monkey日志路径"""
    
    logcat_path: Optional[str] = None
    """Logcat文件路径"""
    
    status: str = 'RUNNING'
    """测试状态 (RUNNING/COMPLETED/FAILED)"""

    def add_perf_data(self, perf_data: PerfData) -> None:
        """
        添加性能数据

        Args:
            perf_data: 性能数据对象
        """
        self.perf_data_list.append(perf_data)

    def get_summary(self) -> dict:
        """
        获取测试摘要

        Returns:
            测试摘要字典
        """
        return {
            'test_id': self.test_id,
            'app_package': self.app_package,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S'),
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else None,
            'duration': str(self.duration) if self.duration else None,
            'data_points': len(self.perf_data_list),
            'status': self.status
        }

    def complete(self, end_time: Optional[datetime] = None) -> None:
        """
        标记测试完成

        Args:
            end_time: 结束时间，默认为当前时间
        """
        if end_time is None:
            end_time = datetime.now()
        self.end_time = end_time
        self.duration = end_time - self.start_time
        self.status = 'COMPLETED'

    def fail(self, end_time: Optional[datetime] = None) -> None:
        """
        标记测试失败

        Args:
            end_time: 结束时间，默认为当前时间
        """
        if end_time is None:
            end_time = datetime.now()
        self.end_time = end_time
        self.duration = end_time - self.start_time
        self.status = 'FAILED'
