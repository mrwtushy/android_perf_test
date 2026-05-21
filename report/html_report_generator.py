"""
HTML 报告生成器模块

使用 Jinja2 模板引擎生成企业级 HTML 性能测试报告。
"""

import logging
import base64
from typing import Dict, Any, Optional
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger('perf_test')


class HtmlReportGenerator:
    """
    HTML 报告生成器类

    使用 Jinja2 模板生成美观的企业级性能测试报告。
    """

    def __init__(self, output_dir: str = './output'):
        """
        初始化 HTML 报告生成器

        Args:
            output_dir: 输出目录，默认 './output'
        """
        self.output_dir = Path(output_dir)
        self.report_dir = self.output_dir / 'report'
        self.report_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化 Jinja2 环境
        template_dir = Path(__file__).parent / 'templates'
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True
        )
        
        logger.info('HtmlReportGenerator 初始化完成')

    def _load_chart_base64(self, chart_path: str) -> str:
        """
        将图表文件转换为 Base64 编码

        Args:
            chart_path: 图表文件路径

        Returns:
            str: Base64 编码字符串
        """
        try:
            with open(chart_path, 'rb') as f:
                return base64.b64encode(f.read()).decode('utf-8')
        except Exception as e:
            logger.warning(f'加载图表失败: {chart_path}, 错误: {e}')
            return ''

    def generate(self, 
                 statistics: Dict[str, Dict[str, float]],
                 charts: Dict[str, str],
                 device_id: str = '',
                 test_duration: float = 0.0,
                 crash_count: int = 0,
                 anr_count: int = 0,
                 test_time: str = '') -> Optional[str]:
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
            template = self.env.get_template('report_template.html')
            
            # 加载图表为 Base64
            cpu_chart = self._load_chart_base64(charts.get('cpu', ''))
            mem_chart = self._load_chart_base64(charts.get('memory', ''))
            fps_chart = self._load_chart_base64(charts.get('fps', ''))
            
            # 准备模板数据
            data = {
                'device_id': device_id or '未知设备',
                'test_duration': round(test_duration, 2),
                'test_time': test_time or '未知时间',
                'crash_count': crash_count,
                'anr_count': anr_count,
                'cpu_stats': statistics.get('cpu', {
                    'count': 0, 'avg': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0
                }),
                'mem_stats': statistics.get('memory', {
                    'count': 0, 'avg': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0
                }),
                'fps_stats': statistics.get('fps', {
                    'count': 0, 'avg': 0.0, 'min': 0.0, 'max': 0.0, 'std': 0.0
                }),
                'cpu_chart': cpu_chart,
                'mem_chart': mem_chart,
                'fps_chart': fps_chart
            }
            
            # 渲染模板
            html_content = template.render(data)
            
            # 保存 HTML 文件
            report_path = self.report_dir / 'index.html'
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f'HTML 报告已生成: {report_path}')
            return str(report_path)
            
        except Exception as e:
            logger.error(f'生成 HTML 报告失败: {e}', exc_info=True)
            return None


def main():
    """
    演示入口函数
    """
    import time
    from report.report_generator import ReportGenerator
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print('=' * 70)
    print('          HtmlReportGenerator 演示脚本')
    print('=' * 70)
    
    # 创建图表生成器并生成图表
    chart_generator = ReportGenerator()
    chart_generator.load_latest_data()
    charts = chart_generator.generate_all_charts()
    
    # 获取统计数据
    statistics = chart_generator.get_statistics()
    
    # 创建 HTML 报告生成器
    html_generator = HtmlReportGenerator()
    
    # 构建图表路径字典
    chart_paths = {}
    for chart in charts:
        if 'cpu' in chart.lower():
            chart_paths['cpu'] = chart
        elif 'memory' in chart.lower():
            chart_paths['memory'] = chart
        elif 'fps' in chart.lower():
            chart_paths['fps'] = chart
    
    # 生成报告
    print('\n[生成 HTML 报告]')
    print('-' * 50)
    
    report_path = html_generator.generate(
        statistics=statistics,
        charts=chart_paths,
        device_id='R5CX313PQ3B',
        test_duration=300,
        crash_count=0,
        anr_count=0,
        test_time=time.strftime('%Y-%m-%d %H:%M:%S')
    )
    
    if report_path:
        print(f'  ✓ HTML 报告已生成: {report_path}')
        
        # 打印预览信息
        print('\n[报告预览]')
        print('-' * 50)
        print('  报告已保存，可以直接用浏览器打开查看')
        print('  文件路径:', report_path)
        
        # 打印统计摘要
        print('\n[统计摘要]')
        print('-' * 50)
        print(f'  CPU 平均: {statistics["cpu"]["avg"]}%')
        print(f'  内存平均: {statistics["memory"]["avg"]} MB')
        print(f'  FPS 平均: {statistics["fps"]["avg"]}')
    else:
        print('  ✗ 报告生成失败')
    
    print('\n' + '=' * 70)
    print('                  演示完成')
    print('=' * 70)


if __name__ == '__main__':
    main()
