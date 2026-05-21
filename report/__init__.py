"""
报告模块

提供性能测试报告生成功能，包括图表绘制、统计分析和 HTML 报告生成。
"""

from .report_generator import ReportGenerator
from .html_report_generator import HtmlReportGenerator

__all__ = ['ReportGenerator', 'HtmlReportGenerator']
