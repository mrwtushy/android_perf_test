"""
HTML 报告生成器模块

使用 Jinja2 模板引擎生成企业级 HTML 性能测试报告。
"""

import base64
import logging
from pathlib import Path
from typing import Dict, Optional

from jinja2 import Environment, FileSystemLoader

from utils.time_utils import get_current_timestamp

logger = logging.getLogger("perf_test")


class HtmlReportGenerator:
    """
    HTML 报告生成器类

    使用 Jinja2 模板生成美观的企业级性能测试报告。
    """

    def __init__(self, output_dir: str = "./output"):
        """
        初始化 HTML 报告生成器

        Args:
            output_dir: 输出目录，默认 './output'
        """
        self.output_dir = Path(output_dir)
        self.report_dir = self.output_dir / "report"
        self.report_dir.mkdir(parents=True, exist_ok=True)

        # 初始化 Jinja2 环境
        template_dir = Path(__file__).parent / "templates"
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True
        )

        logger.info("HtmlReportGenerator 初始化完成")

    def _load_chart_base64(self, chart_path: str) -> str:
        """
        将图表文件转换为 Base64 编码

        Args:
            chart_path: 图表文件路径

        Returns:
            str: Base64 编码字符串
        """
        try:
            with open(chart_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        except Exception as e:
            logger.warning(f"加载图表失败: {chart_path}, 错误: {e}")
            return ""

    def generate(self,
                 statistics: Dict[str, Dict[str, float]],
                 charts: Dict[str, str],
                 device_id: str = "",
                 test_duration: float = 0.0,
                 crash_count: int = 0,
                 anr_count: int = 0,
                 test_time: str = "") -> Optional[str]:
        """
        生成 HTML 报告

        Args:
            statistics: 统计数据字典
            charts: 图表文件路径字典
            device_id: 设备 ID
            test_duration: 测试时长（秒）
            crash_count: 崩溃次数
            anr_count: ANR 次数
            test_time: 测试时间

        Returns:
            Optional[str]: 报告文件路径，如果失败返回 None
        """
        try:
            # 加载模板
            template = self.env.get_template("report_template.html")

            # 加载图表为 Base64（处理嵌套字典结构，统一使用小写键名）
            cpu_chart = self._load_chart_base64(charts.get("cpu", {}).get("line", ""))
            mem_chart = self._load_chart_base64(charts.get("memory", {}).get("line", ""))
            fps_chart = self._load_chart_base64(charts.get("fps", {}).get("line", ""))

            # 准备模板数据
            data = {
                "device_id": device_id or "未知设备",
                "test_duration": round(test_duration, 2),
                "test_time": test_time or "未知时间",
                "crash_count": crash_count,
                "anr_count": anr_count,
                "cpu_stats": statistics.get("cpu", {
                    "count": 0, "avg": 0.0, "min": 0.0, "max": 0.0, "std": 0.0
                }),
                "mem_stats": statistics.get("memory", {
                    "count": 0, "avg": 0.0, "min": 0.0, "max": 0.0, "std": 0.0
                }),
                "fps_stats": statistics.get("fps", {
                    "count": 0, "avg": 0.0, "min": 0.0, "max": 0.0, "std": 0.0
                }),
                "cpu_chart": cpu_chart,
                "mem_chart": mem_chart,
                "fps_chart": fps_chart
            }

            # 渲染模板
            html_content = template.render(data)

            # 保存 HTML 文件（使用时间戳命名）
            timestamp = get_current_timestamp()
            report_filename = f"report_{timestamp}.html"
            report_path = self.report_dir / report_filename
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(html_content)

            logger.info(f"HTML 报告已生成: {report_path}")
            return str(report_path)

        except Exception as e:
            logger.error(f"生成 HTML 报告失败：{e}", exc_info=True)
            return None
