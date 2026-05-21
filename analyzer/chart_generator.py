"""
图表生成器

负责生成性能数据的可视化图表。
"""

import logging
from typing import Dict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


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
        self.output_dir = config.get('global', {}).get('output_dir', './output')
        self.logger = logging.getLogger('perf_test')

    def generate_charts(self) -> Dict[str, str]:
        """
        生成所有图表

        Returns:
            图表路径字典
        """
        chart_paths = {}
        metrics = self.analysis_result.get('metrics', {})
        
        for metric_type, data in metrics.items():
            chart_paths[metric_type] = {}
            
            # 生成折线图
            line_path = self._plot_line(metric_type, data)
            chart_paths[metric_type]['line'] = line_path
            
            # 生成柱状图（统计值）
            bar_path = self._plot_bar(metric_type, data)
            chart_paths[metric_type]['bar'] = bar_path
        
        self.logger.info('图表生成完成')
        return chart_paths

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
        plt.plot(data['data_points'])
        plt.title(f'{metric_type} 变化趋势')
        plt.xlabel('采样点')
        plt.ylabel(f'{metric_type} ({data["unit"]})')
        plt.grid(True)
        
        filepath = f'{self.output_dir}/charts/{metric_type}_line.png'
        plt.savefig(filepath, dpi=100, bbox_inches='tight')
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
        labels = ['最小值', '最大值', '平均值', '中位数']
        values = [data['min'], data['max'], data['avg'], data['median']]
        
        plt.bar(labels, values)
        plt.title(f'{metric_type} 统计值')
        plt.ylabel(f'{metric_type} ({data["unit"]})')
        plt.grid(axis='y')
        
        filepath = f'{self.output_dir}/charts/{metric_type}_bar.png'
        plt.savefig(filepath, dpi=100, bbox_inches='tight')
        plt.close()
        
        return filepath
