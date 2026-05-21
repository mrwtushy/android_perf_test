"""
集成测试模块

测试重点：
1. 模块间协作（collector + service）
2. 数据流向正确性
3. 异常传播链路
4. 不允许 mock 内部模块

遵循原则：
- integration：禁止 mock 内部模块
- 测试真实的数据流向
- 测试边界条件和异常传播
"""

import pytest
import os
from datetime import datetime

from android_perf_test.service.report_service import ReportService
from android_perf_test.model.test_result import TestResult
from android_perf_test.model.perf_data import PerfData


def create_test_result():
    """创建测试结果对象的辅助函数"""
    return TestResult(
        test_id='test_integration_001',
        app_package='com.example.app',
        start_time=datetime.now()
    )


class TestReportServiceIntegration:
    """ReportService 集成测试"""
    
    def test_report_service_csv_only(self):
        """测试只生成 CSV 报告"""
        config = {
            'global': {'output_dir': './output'},
            'report': {'generate_html': False, 'generate_csv': True, 'include_charts': False}
        }
        
        test_result = create_test_result()
        
        # 添加一些测试数据
        for i in range(10):
            perf_data = PerfData(
                timestamp=datetime.now(),
                device_id='test_device',
                metric_type='CPU',
                value=25.0 + i,
                unit='%'
            )
            test_result.add_perf_data(perf_data)
        
        service = ReportService(config)
        result = service.generate_report(test_result)
        
        # ReportService.generate_report 返回 None，验证没有抛出异常
        assert result is None
    
    def test_report_service_empty_result_csv_only(self):
        """测试空测试结果只生成 CSV"""
        config = {
            'global': {'output_dir': './output'},
            'report': {'generate_html': False, 'generate_csv': True, 'include_charts': False}
        }
        
        test_result = create_test_result()
        
        service = ReportService(config)
        result = service.generate_report(test_result)
        
        # ReportService.generate_report 返回 None，验证没有抛出异常
        assert result is None
    
    def test_report_service_with_unicode_data(self):
        """测试包含 Unicode 数据的报告生成"""
        config = {
            'global': {'output_dir': './output'},
            'report': {'generate_html': False, 'generate_csv': True, 'include_charts': False}
        }
        
        test_result = create_test_result()
        
        # 添加包含中文的数据
        perf_data = PerfData(
            timestamp=datetime.now(),
            device_id='测试设备',
            metric_type='CPU',
            value=30.0,
            unit='%'
        )
        test_result.add_perf_data(perf_data)
        
        service = ReportService(config)
        result = service.generate_report(test_result)
        
        # 验证没有抛出异常
        assert result is None