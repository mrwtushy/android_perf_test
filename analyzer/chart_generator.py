"""
图表生成器

负责生成性能数据的可视化图表。
"""

import logging
import os
from typing import Dict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from utils.time_utils import get_current_timestamp


class ChartGenerator:
    """
    图表生成器类

    提供性能数据图表的生成功能。
    """

    def __init__(self, config: Dict[str, any], analysis_result: Dict[str, any]):
        """
        初始化图表生成器

        Args:
            config: 配置字典
            analysis_result: 分析结果字典
        """
        self.config = config
        self.analysis_result = analysis_result
        self.output_dir = config.get("global", {}).get("output_dir", "./output")
        self.logger = logging.getLogger("perf_test")
        
        # 确保输出目录存在
        os.makedirs(f"{self.output_dir}/charts", exist_ok=True)
        
        # 配置 matplotlib 使用中文字体
        self._setup_chinese_font()

    def generate_charts(self) -> Dict[str, str]:
        """
        生成所有图表

        Returns:
            图表路径字典
        """
        chart_paths = {}
        metrics = self.analysis_result.get("metrics", {})

        for metric_type, data in metrics.items():
            chart_paths[metric_type] = {}

            # 生成折线图
            line_path = self._plot_line(metric_type, data)
            chart_paths[metric_type]["line"] = line_path

            # 生成柱状图（统计值）
            bar_path = self._plot_bar(metric_type, data)
            chart_paths[metric_type]["bar"] = bar_path

        self.logger.info("图表生成完成")
        return chart_paths

    def _setup_chinese_font(self):
        """
        配置 matplotlib 使用中文字体
        优先使用系统中文字体，fallback到默认字体
        """
        import matplotlib.font_manager as fm
        
        # 尝试查找系统中文字体
        chinese_fonts = ["SimHei", "SimSun", "Microsoft YaHei", "WenQuanYi Micro Hei", 
                        "SimHei.ttf", "SimSun.ttf", "msyh.ttf"]
        
        font_path = None
        for font_name in chinese_fonts:
            try:
                font_path = fm.findfont(font_name)
                self.logger.info(f"找到中文字体: {font_name} -> {font_path}")
                break
            except Exception:
                continue
        
        if font_path:
            # 使用字体属性设置
            font_prop = fm.FontProperties(fname=font_path)
            plt.rcParams["font.family"] = font_prop.get_name()
            plt.rcParams["font.sans-serif"] = [font_prop.get_name()]
            plt.rcParams["axes.prop_cycle"] = plt.cycler('color', ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd'])
        else:
            # 如果找不到中文字体，尝试使用系统字体路径
            self._try_system_font_paths()
        
        # 确保负号正常显示
        plt.rcParams["axes.unicode_minus"] = False
        self.logger.info(f"matplotlib 字体配置完成: {plt.rcParams['font.family']}")

    def _try_system_font_paths(self):
        """
        尝试从常见的系统字体路径查找中文字体
        """
        import os
        
        # Windows 常见字体路径
        font_paths = [
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
            "C:/Windows/Fonts/msyh.ttf",
            "C:/Windows/Fonts/msyhbd.ttf",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/truetype/arphic/ukai.ttc",
        ]
        
        for path in font_paths:
            if os.path.exists(path):
                self.logger.info(f"找到系统字体: {path}")
                font_prop = fm.FontProperties(fname=path)
                plt.rcParams["font.family"] = font_prop.get_name()
                plt.rcParams["font.sans-serif"] = [font_prop.get_name()]
                return
        
        self.logger.warning("未找到中文字体，图表中的中文可能显示为方块")

    def _plot_line(self, metric_type: str, data: Dict[str, any]) -> str:
        """
        生成折线图（内部方法）

        Args:
            metric_type: 指标类型
            data: 数据字典

        Returns:
            图表文件路径
        """
        plt.figure(figsize=(12, 6))
        plt.plot(data["data_points"])
        plt.title(f"{metric_type} 变化趋势")
        plt.xlabel("采样点")
        plt.ylabel(f'{metric_type} ({data["unit"]})')
        plt.grid(True)

        timestamp = get_current_timestamp()
        filepath = f"{self.output_dir}/charts/{metric_type}_line_{timestamp}.png"
        plt.savefig(filepath, dpi=100, bbox_inches="tight")
        plt.close()

        return filepath

    def _plot_bar(self, metric_type: str, data: Dict[str, any]) -> str:
        """
        生成柱状图（内部方法）

        Args:
            metric_type: 指标类型
            data: 数据字典

        Returns:
            图表文件路径
        """
        plt.figure(figsize=(8, 6))
        labels = ["最小值", "最大值", "平均值", "中位数"]
        values = [data["min"], data["max"], data["avg"], data["median"]]

        plt.bar(labels, values)
        plt.title(f"{metric_type} 统计值")
        plt.ylabel(f'{metric_type} ({data["unit"]})')
        plt.grid(axis="y")

        timestamp = get_current_timestamp()
        filepath = f"{self.output_dir}/charts/{metric_type}_bar_{timestamp}.png"
        plt.savefig(filepath, dpi=100, bbox_inches="tight")
        plt.close()

        return filepath
