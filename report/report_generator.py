"""
报告生成器模块

负责读取性能数据 CSV 文件，生成可视化图表和统计报告。
"""

import logging
import os
from typing import Dict, List, Optional, Any
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams

# 配置中文支持
rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False

logger = logging.getLogger('perf_test')


class ReportGenerator:
    """
    报告生成器类

    读取 CSV 数据文件，生成性能图表和统计报告。
    """

    def __init__(self, output_dir: str = './output'):
        """
        初始化报告生成器

        Args:
            output_dir: 输出目录，默认 './output'
        """
        self.output_dir = Path(output_dir)
        self.chart_dir = self.output_dir / 'charts'
        self.chart_dir.mkdir(parents=True, exist_ok=True)
        
        # 存储加载的数据
        self.cpu_data: Optional[pd.DataFrame] = None
        self.mem_data: Optional[pd.DataFrame] = None
        self.fps_data: Optional[pd.DataFrame] = None
        
        logger.info('ReportGenerator 初始化完成')

    def load_data(self, cpu_csv: str = None, mem_csv: str = None, fps_csv: str = None) -> bool:
        """
        加载 CSV 数据文件

        Args:
            cpu_csv: CPU 数据 CSV 文件路径
            mem_csv: 内存数据 CSV 文件路径
            fps_csv: FPS 数据 CSV 文件路径

        Returns:
            bool: 是否加载成功
        """
        try:
            if cpu_csv and Path(cpu_csv).exists():
                self.cpu_data = pd.read_csv(cpu_csv)
                logger.info(f'已加载 CPU 数据: {cpu_csv}')
            
            if mem_csv and Path(mem_csv).exists():
                self.mem_data = pd.read_csv(mem_csv)
                logger.info(f'已加载 内存数据: {mem_csv}')
            
            if fps_csv and Path(fps_csv).exists():
                self.fps_data = pd.read_csv(fps_csv)
                logger.info(f'已加载 FPS 数据: {fps_csv}')
            
            return True
            
        except Exception as e:
            logger.error(f'加载数据失败: {e}', exc_info=True)
            return False

    def load_latest_data(self) -> bool:
        """
        自动加载最新的数据文件

        Returns:
            bool: 是否加载成功
        """
        csv_dir = self.output_dir / 'csv'
        if not csv_dir.exists():
            logger.error(f'CSV 目录不存在: {csv_dir}')
            return False
        
        # 查找最新的文件
        cpu_files = sorted(csv_dir.glob('cpu_*.csv'), key=os.path.getmtime, reverse=True)
        mem_files = sorted(csv_dir.glob('memory_*.csv'), key=os.path.getmtime, reverse=True)
        fps_files = sorted(csv_dir.glob('fps_*.csv'), key=os.path.getmtime, reverse=True)
        
        cpu_csv = str(cpu_files[0]) if cpu_files else None
        mem_csv = str(mem_files[0]) if mem_files else None
        fps_csv = str(fps_files[0]) if fps_files else None
        
        return self.load_data(cpu_csv, mem_csv, fps_csv)

    def calculate_stats(self, data: pd.DataFrame, value_column: str = 'value') -> Dict[str, float]:
        """
        计算统计数据

        Args:
            data: 数据 DataFrame
            value_column: 值列名，默认为 'value'

        Returns:
            Dict[str, float]: 统计结果字典
        """
        if data is None or value_column not in data.columns:
            return {
                'count': 0,
                'avg': 0.0,
                'min': 0.0,
                'max': 0.0,
                'std': 0.0
            }
        
        values = data[value_column]
        return {
            'count': len(values),
            'avg': round(values.mean(), 2),
            'min': round(values.min(), 2),
            'max': round(values.max(), 2),
            'std': round(values.std(), 2)
        }

    def plot_cpu_chart(self) -> Optional[str]:
        """
        生成 CPU 使用曲线图

        Returns:
            Optional[str]: 图表文件路径，如果失败返回 None
        """
        if self.cpu_data is None:
            logger.warning('CPU 数据为空')
            return None
        
        try:
            plt.figure(figsize=(12, 6))
            
            # 绘制 CPU 使用率曲线
            plt.plot(self.cpu_data['timestamp'], self.cpu_data['value'], 
                     label='CPU 使用率', color='#FF6B6B', linewidth=2)
            
            # 绘制平均值线
            avg_value = self.cpu_data['value'].mean()
            plt.axhline(y=avg_value, color='#4ECDC4', linestyle='--', 
                        label=f'平均值: {avg_value:.2f}%')
            
            plt.title('CPU 使用情况', fontsize=14)
            plt.xlabel('时间', fontsize=12)
            plt.ylabel('CPU 使用率 (%)', fontsize=12)
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            # 保存图表
            file_path = self.chart_dir / 'cpu_chart.png'
            plt.savefig(file_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            logger.info(f'CPU 图表已保存: {file_path}')
            return str(file_path)
            
        except Exception as e:
            logger.error(f'生成 CPU 图表失败: {e}', exc_info=True)
            return None

    def plot_memory_chart(self) -> Optional[str]:
        """
        生成内存使用曲线图

        Returns:
            Optional[str]: 图表文件路径，如果失败返回 None
        """
        if self.mem_data is None:
            logger.warning('内存数据为空')
            return None
        
        try:
            plt.figure(figsize=(12, 6))
            
            # 绘制内存使用曲线
            plt.plot(self.mem_data['timestamp'], self.mem_data['value'], 
                     label='内存使用', color='#45B7D1', linewidth=2)
            
            # 绘制平均值线
            avg_value = self.mem_data['value'].mean()
            plt.axhline(y=avg_value, color='#96CEB4', linestyle='--', 
                        label=f'平均值: {avg_value:.2f}MB')
            
            plt.title('内存使用情况', fontsize=14)
            plt.xlabel('时间', fontsize=12)
            plt.ylabel('内存使用 (MB)', fontsize=12)
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            # 保存图表
            file_path = self.chart_dir / 'memory_chart.png'
            plt.savefig(file_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            logger.info(f'内存图表已保存: {file_path}')
            return str(file_path)
            
        except Exception as e:
            logger.error(f'生成内存图表失败: {e}', exc_info=True)
            return None

    def plot_fps_chart(self) -> Optional[str]:
        """
        生成 FPS 曲线图

        Returns:
            Optional[str]: 图表文件路径，如果失败返回 None
        """
        if self.fps_data is None:
            logger.warning('FPS 数据为空')
            return None
        
        try:
            plt.figure(figsize=(12, 6))
            
            # 绘制 FPS 曲线
            plt.plot(self.fps_data['timestamp'], self.fps_data['value'], 
                     label='FPS', color='#96CEB4', linewidth=2)
            
            # 绘制 60FPS 基准线
            plt.axhline(y=60, color='#FFEAA7', linestyle='--', label='60 FPS 目标')
            
            # 绘制平均值线
            avg_value = self.fps_data['value'].mean()
            plt.axhline(y=avg_value, color='#DDA0DD', linestyle='-.', 
                        label=f'平均值: {avg_value:.2f} FPS')
            
            plt.title('FPS 表现', fontsize=14)
            plt.xlabel('时间', fontsize=12)
            plt.ylabel('FPS', fontsize=12)
            plt.ylim(0, 70)
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            # 保存图表
            file_path = self.chart_dir / 'fps_chart.png'
            plt.savefig(file_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            logger.info(f'FPS 图表已保存: {file_path}')
            return str(file_path)
            
        except Exception as e:
            logger.error(f'生成 FPS 图表失败: {e}', exc_info=True)
            return None

    def generate_all_charts(self) -> List[str]:
        """
        生成所有图表

        Returns:
            List[str]: 生成的图表文件路径列表
        """
        charts = []
        
        cpu_chart = self.plot_cpu_chart()
        if cpu_chart:
            charts.append(cpu_chart)
        
        mem_chart = self.plot_memory_chart()
        if mem_chart:
            charts.append(mem_chart)
        
        fps_chart = self.plot_fps_chart()
        if fps_chart:
            charts.append(fps_chart)
        
        return charts

    def get_statistics(self) -> Dict[str, Dict[str, float]]:
        """
        获取所有统计数据

        Returns:
            Dict[str, Dict[str, float]]: 统计数据字典
        """
        return {
            'cpu': self.calculate_stats(self.cpu_data),
            'memory': self.calculate_stats(self.mem_data),
            'fps': self.calculate_stats(self.fps_data)
        }

    def print_statistics(self) -> None:
        """
        打印统计报告
        """
        stats = self.get_statistics()
        
        print('=' * 70)
        print('                    性能测试统计报告')
        print('=' * 70)
        
        # CPU 统计
        print('\n[CPU 统计]')
        print('-' * 50)
        cpu = stats['cpu']
        print(f'  采集次数: {cpu["count"]}')
        print(f'  平均使用率: {cpu["avg"]}%')
        print(f'  最低使用率: {cpu["min"]}%')
        print(f'  最高使用率: {cpu["max"]}%')
        print(f'  标准差: {cpu["std"]}')
        
        # 内存统计
        print('\n[内存统计]')
        print('-' * 50)
        mem = stats['memory']
        print(f'  采集次数: {mem["count"]}')
        print(f'  平均使用: {mem["avg"]} MB')
        print(f'  最低使用: {mem["min"]} MB')
        print(f'  最高使用: {mem["max"]} MB')
        print(f'  标准差: {mem["std"]}')
        
        # FPS 统计
        print('\n[FPS 统计]')
        print('-' * 50)
        fps = stats['fps']
        print(f'  采集次数: {fps["count"]}')
        print(f'  平均 FPS: {fps["avg"]}')
        print(f'  最低 FPS: {fps["min"]}')
        print(f'  最高 FPS: {fps["max"]}')
        print(f'  标准差: {fps["std"]}')
        
        print('\n' + '=' * 70)

    def generate(self) -> Dict[str, Any]:
        """
        生成完整报告

        Returns:
            Dict[str, Any]: 报告结果字典
        """
        result = {
            'success': False,
            'charts': [],
            'statistics': {},
            'message': ''
        }
        
        try:
            # 生成图表
            charts = self.generate_all_charts()
            result['charts'] = charts
            
            # 获取统计数据
            stats = self.get_statistics()
            result['statistics'] = stats
            
            result['success'] = True
            result['message'] = '报告生成成功'
            
            logger.info('报告生成完成')
            
        except Exception as e:
            logger.error(f'生成报告失败: {e}', exc_info=True)
            result['message'] = f'生成报告失败: {e}'
        
        return result


def main():
    """
    演示入口函数
    """
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print('=' * 70)
    print('           ReportGenerator 演示脚本')
    print('=' * 70)
    
    # 创建报告生成器
    generator = ReportGenerator()
    
    print('\n[功能说明]')
    print('-' * 50)
    print('  ✓ 自动加载最新 CSV 数据')
    print('  ✓ 生成 CPU 曲线图')
    print('  ✓ 生成 Memory 曲线图')
    print('  ✓ 生成 FPS 曲线图')
    print('  ✓ 输出统计数据（平均值、峰值、最低值）')
    
    # 加载数据
    print('\n[加载数据]')
    print('-' * 50)
    success = generator.load_latest_data()
    
    if not success:
        print('  警告：未找到数据文件，请先运行性能测试')
    
    # 生成报告
    print('\n[生成报告]')
    print('-' * 50)
    result = generator.generate()
    
    if result['success']:
        print('  ✓ 报告生成成功')
        
        # 打印统计
        generator.print_statistics()
        
        # 显示图表路径
        print('\n[生成的图表]')
        print('-' * 50)
        for chart in result['charts']:
            print(f'  • {chart}')
    else:
        print(f'  ✗ 报告生成失败: {result["message"]}')
    
    print('\n' + '=' * 70)
    print('                  演示完成')
    print('=' * 70)


if __name__ == '__main__':
    main()
