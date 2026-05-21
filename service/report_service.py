"""
报告服务

负责生成测试报告，包括CSV和HTML格式。
"""

import logging
from typing import Dict

from analyzer.data_analyzer import DataAnalyzer
from analyzer.chart_generator import ChartGenerator
from model.test_result import TestResult
from report.csv_exporter import CsvExporter
from report.html_generator import HtmlGenerator


class ReportService:
    """
    报告服务类

    提供报告生成和导出功能。
    """

    def __init__(self, config: Dict[str, any]):
        """
        初始化报告服务

        Args:
            config: 配置字典
        """
        self.config = config
        self.logger = logging.getLogger('perf_test')

    def generate_report(self, test_result: TestResult) -> None:
        """
        生成完整报告

        Args:
            test_result: 测试结果对象
        """
        report_config = self.config.get('report', {})
        
        # 生成CSV
        if report_config.get('generate_csv', True):
            csv_exporter = CsvExporter(self.config)
            csv_exporter.export(test_result)
            self.logger.info('CSV报告已生成')
        
        # 数据分析
        analyzer = DataAnalyzer(test_result)
        analysis_result = analyzer.calculate_metrics()
        
        # 生成图表
        if report_config.get('include_charts', True):
            chart_generator = ChartGenerator(self.config, analysis_result)
            chart_paths = chart_generator.generate_charts()
            analysis_result['chart_paths'] = chart_paths
            self.logger.info('性能图表已生成')
        
        # 生成HTML报告
        if report_config.get('generate_html', True):
            html_generator = HtmlGenerator(self.config, analysis_result)
            html_generator.generate(test_result)
            self.logger.info('HTML报告已生成')
