"""
CSV导出器

负责将性能数据导出为CSV格式文件。
"""

import logging
from typing import Dict

from model.test_result import TestResult
from utils.file_utils import ensure_directory, generate_file_name
from core.exceptions import ReportError, handle_errors


class CsvExporter:
    """
    CSV导出器类

    提供性能数据的CSV导出功能。
    """

    def __init__(self, config: Dict[str, any]):
        """
        初始化CSV导出器

        Args:
            config: 配置字典
        """
        self.config = config
        self.output_dir = config.get('global', {}).get('output_dir', './output')
        self.logger = logging.getLogger('perf_test')

    @handle_errors(return_on_error=None)
    def export(self, test_result: TestResult) -> str:
        """
        导出性能数据为CSV文件

        Args:
            test_result: 测试结果对象

        Returns:
            CSV文件路径
        
        Raises:
            ReportError: 导出失败时
        """
        try:
            # 确保输出目录存在
            csv_dir = f'{self.output_dir}/csv'
            ensure_directory(csv_dir)
            
            # 生成文件名
            filename = generate_file_name(test_result.test_id, '.csv')
            filepath = f'{csv_dir}/{filename}'
            
            # 写入CSV文件
            with open(filepath, 'w', encoding='utf-8') as f:
                # 写入表头
                f.write('timestamp,device_id,metric_type,value,unit\n')
                
                # 写入数据
                for data in test_result.perf_data_list:
                    f.write(data.to_csv_row() + '\n')
            
            self.logger.info(f'CSV文件已导出: {filepath}')
            return filepath
        except Exception as e:
            raise ReportError(
                message=f"CSV 导出失败: {e}",
                report_type='csv'
            )
