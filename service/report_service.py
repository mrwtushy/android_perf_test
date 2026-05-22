"""
报告服务

负责生成测试报告，包括 CSV 和 HTML 格式。
"""

import logging
from typing import Dict

from analyzer.chart_generator import ChartGenerator
from analyzer.data_analyzer import DataAnalyzer
from model.test_result import TestResult
from report.csv_exporter import CsvExporter
from report.html_report_generator import HtmlReportGenerator
from utils.file_utils import cleanup_old_files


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
        self.logger = logging.getLogger("perf_test")

    def generate_report(self, test_result: TestResult) -> None:
        """
        生成完整报告

        Args:
            test_result: 测试结果对象
        """
        report_config = self.config.get("report", {})

        if report_config.get("generate_csv", True):
            csv_exporter = CsvExporter(self.config)
            csv_exporter.export(test_result)
            self.logger.info("CSV 报告已生成")

        analyzer = DataAnalyzer(test_result)
        analysis_result = analyzer.calculate_metrics()

        if report_config.get("include_charts", True):
            chart_generator = ChartGenerator(self.config, analysis_result)
            chart_paths = chart_generator.generate_charts()
            analysis_result["chart_paths"] = chart_paths
            self.logger.info("性能图表已生成")

        if report_config.get("generate_html", True):
            output_dir = self.config.get("global", {}).get("output_dir", "./output")
            html_generator = HtmlReportGenerator(output_dir=output_dir)

            summary = test_result.get_summary()
            statistics = analysis_result.get("metrics", {})
            charts = analysis_result.get("chart_paths", {})

            html_generator.generate(
                statistics=statistics,
                charts=charts,
                device_id=summary.get("app_package", "未知应用"),
                test_duration=test_result.duration.total_seconds() if test_result.duration else 0.0,
                crash_count=0,
                anr_count=0,
                test_time=test_result.start_time.strftime("%Y-%m-%d %H:%M:%S")
            )
            self.logger.info("HTML 报告已生成")

        output_dir = self.config.get("global", {}).get("output_dir", "./output")

        csv_dir = f"{output_dir}/csv"
        charts_dir = f"{output_dir}/charts"
        report_dir = f"{output_dir}/report"
        logs_dir = f"{output_dir}/logs"

        cleanup_old_files(csv_dir, "cpu_*.csv", 3)
        cleanup_old_files(csv_dir, "memory_*.csv", 3)
        cleanup_old_files(csv_dir, "fps_*.csv", 3)
        cleanup_old_files(csv_dir, "logcat_*.csv", 3)
        cleanup_old_files(csv_dir, "test_*.csv", 3)
        cleanup_old_files(charts_dir, "*.png", 6)
        cleanup_old_files(report_dir, "report_*.html", 3)
        cleanup_old_files(logs_dir, "logcat_*.log", 3)

        self.logger.info("旧文件清理完成")
