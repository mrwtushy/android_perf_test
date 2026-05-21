"""
HTML生成器适配器

将 HtmlReportGenerator 适配为 HtmlGenerator 接口，保持向后兼容。

@deprecated 此类为兼容层，建议使用 HtmlReportGenerator
迁移说明：
1. 此类已替换为适配器实现
2. 内部使用 HtmlReportGenerator 生成报告
3. 接口保持不变，确保向后兼容
4. 原实现已备份至 backup/report/html_generator_original.py
"""

import logging
from typing import Dict, Any
from datetime import datetime

from model.test_result import TestResult
from report.html_report_generator import HtmlReportGenerator
from core.exceptions import ReportError, handle_errors

logger = logging.getLogger('perf_test')


class HtmlGenerator:
    """
    HTML生成器适配器类
    
    使用 HtmlReportGenerator 实现，保持与旧版 HtmlGenerator 接口兼容。
    
    @deprecated 此类为兼容层，建议使用 HtmlReportGenerator
    """

    def __init__(self, config: Dict[str, Any], analysis_result: Dict[str, Any]):
        """
        初始化HTML生成器适配器

        Args:
            config: 配置字典
            analysis_result: 分析结果字典
        """
        self.config = config
        self.analysis_result = analysis_result
        self.output_dir = config.get('global', {}).get('output_dir', './output')
        
        logger.info('HtmlGenerator 适配器已初始化（使用 HtmlReportGenerator 实现）')

    @handle_errors(return_on_error=None)
    def generate(self, test_result: TestResult) -> str:
        """
        生成HTML报告

        Args:
            test_result: 测试结果对象

        Returns:
            HTML文件路径
        
        Raises:
            ReportError: 报告生成失败时
        """
        try:
            logger.info('开始生成HTML报告（适配器模式）')
            
            # 创建内部生成器
            inner_generator = HtmlReportGenerator(output_dir=self.output_dir)
            
            # 从 analysis_result 提取数据
            statistics = self._extract_statistics()
            charts = self._extract_charts()
            
            # 从 test_result 提取元数据
            device_id = self._extract_device_id(test_result)
            test_duration = self._extract_test_duration(test_result)
            crash_count = self._extract_crash_count(test_result)
            anr_count = self._extract_anr_count(test_result)
            test_time = self._extract_test_time(test_result)
            
            # 调用内部生成器
            report_path = inner_generator.generate(
                statistics=statistics,
                charts=charts,
                device_id=device_id,
                test_duration=test_duration,
                crash_count=crash_count,
                anr_count=anr_count,
                test_time=test_time
            )
            
            if report_path:
                logger.info(f'HTML报告已生成: {report_path}')
                return report_path
            else:
                raise ReportError(
                    message='HTML报告生成失败',
                    report_type='html'
                )
                
        except ReportError:
            raise
        except Exception as e:
            raise ReportError(
                message=f"HTML报告生成异常: {e}",
                report_type='html'
            )

    def _extract_statistics(self) -> Dict[str, Dict[str, float]]:
        """
        从 analysis_result 提取统计数据

        Returns:
            统计数据字典
        """
        metrics = self.analysis_result.get('metrics', {})
        
        return {
            'cpu': metrics.get('cpu', {
                'count': 0, 'avg': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0
            }),
            'memory': metrics.get('memory', {
                'count': 0, 'avg': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0
            }),
            'fps': metrics.get('fps', {
                'count': 0, 'avg': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0
            })
        }

    def _extract_charts(self) -> Dict[str, str]:
        """
        从 analysis_result 提取图表路径

        Returns:
            图表路径字典
        """
        chart_paths = self.analysis_result.get('chart_paths', {})
        
        return {
            'cpu': chart_paths.get('cpu', ''),
            'memory': chart_paths.get('memory', ''),
            'fps': chart_paths.get('fps', '')
        }

    def _extract_device_id(self, test_result: TestResult) -> str:
        """
        从 test_result 提取设备ID

        Args:
            test_result: 测试结果对象

        Returns:
            设备ID
        """
        summary = test_result.get_summary()
        return summary.get('device_id', '未知设备')

    def _extract_test_duration(self, test_result: TestResult) -> float:
        """
        从 test_result 提取测试时长

        Args:
            test_result: 测试结果对象

        Returns:
            测试时长（秒）
        """
        if test_result.duration:
            return test_result.duration.total_seconds()
        return 0.0

    def _extract_crash_count(self, test_result: TestResult) -> int:
        """
        从 test_result 提取崩溃次数

        Args:
            test_result: 测试结果对象

        Returns:
            崩溃次数
        """
        summary = test_result.get_summary()
        return summary.get('crash_count', 0)

    def _extract_anr_count(self, test_result: TestResult) -> int:
        """
        从 test_result 提取ANR次数

        Args:
            test_result: 测试结果对象

        Returns:
            ANR次数
        """
        summary = test_result.get_summary()
        return summary.get('anr_count', 0)

    def _extract_test_time(self, test_result: TestResult) -> str:
        """
        从 test_result 提取测试时间

        Args:
            test_result: 测试结果对象

        Returns:
            测试时间字符串
        """
        summary = test_result.get_summary()
        return summary.get('start_time', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))