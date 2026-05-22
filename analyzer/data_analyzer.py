"""
数据分析仪

负责对性能数据进行统计分析。
"""

import logging
from statistics import mean, median, stdev
from typing import Dict, List

from model.perf_data import PerfData
from model.test_result import TestResult


class DataAnalyzer:
    """
    数据分析仪类

    提供性能数据的统计分析功能。
    """

    def __init__(self, test_result: TestResult):
        """
        初始化数据分析仪

        Args:
            test_result: 测试结果对象
        """
        self.test_result = test_result
        self.logger = logging.getLogger("perf_test")

    def calculate_metrics(self) -> Dict[str, any]:
        """
        计算性能指标

        Returns:
            分析结果字典
        """
        result = {
            "summary": self.test_result.get_summary(),
            "metrics": {}
        }

        # 按指标类型分组
        grouped_data = self._group_by_metric_type()

        # 计算各指标的统计值
        for metric_type, data_list in grouped_data.items():
            if data_list:
                values = [data.value for data in data_list]
                # 将metric_type转换为小写，以便HTML报告生成器正确读取
                metric_key = metric_type.lower()
                result["metrics"][metric_key] = {
                    "count": len(values),
                    "min": min(values),
                    "max": max(values),
                    "avg": mean(values),
                    "median": median(values),
                    "std": stdev(values) if len(values) > 1 else 0,
                    "unit": data_list[0].unit,
                    "data_points": values
                }

        self.logger.debug("性能指标计算完成")
        return result

    def _group_by_metric_type(self) -> Dict[str, List[PerfData]]:
        """
        按指标类型分组数据（内部方法）

        Returns:
            按指标类型分组的数据字典
        """
        grouped = {}

        for data in self.test_result.perf_data_list:
            if data.metric_type not in grouped:
                grouped[data.metric_type] = []
            grouped[data.metric_type].append(data)

        return grouped
