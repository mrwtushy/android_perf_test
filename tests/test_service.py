"""
服务测试

测试各服务模块的功能。
"""

import unittest
from unittest.mock import Mock, patch

from service.monkey_service import MonkeyService
from service.collector_service import CollectorService
from service.report_service import ReportService
from model.test_result import TestResult
from datetime import datetime


class TestMonkeyService(unittest.TestCase):
    """
    Monkey服务测试类
    """

    def test_start_monkey(self):
        """
        测试启动Monkey
        """
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'monkey': {'package': 'com.example.app', 'count': 1000, 'throttle': 100},
            'device': {'device_id': None}
        }
        
        test_result = TestResult(
            test_id='test_001',
            app_package='com.example.app',
            start_time=datetime.now()
        )
        
        service = MonkeyService(config, test_result)
        
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.poll.return_value = None
            mock_process.stdout.readline.return_value = ''
            mock_popen.return_value = mock_process
            
            service.start_monkey()
            
            self.assertTrue(service._running)
            mock_popen.assert_called_once()


class TestCollectorService(unittest.TestCase):
    """
    采集服务测试类
    """

    def test_start_collection(self):
        """
        测试启动采集服务
        """
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {
                'cpu': {'enabled': True, 'interval': 2000},
                'memory': {'enabled': True, 'interval': 2000},
                'fps': {'enabled': True, 'interval': 1000},
                'logcat': {'enabled': True}
            },
            'monkey': {'package': 'com.example.app'},
            'device': {'device_id': None}
        }
        
        test_result = TestResult(
            test_id='test_001',
            app_package='com.example.app',
            start_time=datetime.now()
        )
        
        service = CollectorService(config, test_result)
        
        with patch('collector.cpu_collector.CpuCollector') as mock_cpu, \
             patch('collector.mem_collector.MemCollector') as mock_memory, \
             patch('collector.fps_collector.FpsCollector') as mock_fps, \
             patch('collector.logcat_collector.LogcatCollector') as mock_logcat:
            
            mock_cpu.return_value.collect.return_value = Mock()
            mock_memory.return_value.collect.return_value = Mock()
            mock_fps.return_value.collect.return_value = Mock()
            mock_logcat.return_value.collect.return_value = Mock()
            
            service.start_collection()
            
            self.assertTrue(service._running)
            self.assertEqual(len(service.collectors), 4)


class TestReportService(unittest.TestCase):
    """
    报告服务测试类
    """

    def test_generate_report(self):
        """
        测试生成报告
        """
        config = {
            'global': {'output_dir': './output'},
            'report': {
                'generate_csv': True,
                'generate_html': True,
                'include_charts': True
            }
        }
        
        service = ReportService(config)
        
        test_result = TestResult(
            test_id='test_001',
            app_package='com.example.app',
            start_time=datetime.now()
        )
        
        with patch('service.report_service.CsvExporter') as mock_csv, \
             patch('service.report_service.DataAnalyzer') as mock_analyzer, \
             patch('service.report_service.ChartGenerator') as mock_chart, \
             patch('service.report_service.HtmlGenerator') as mock_html:
            
            mock_analyzer.return_value.calculate_metrics.return_value = {
                'summary': test_result.get_summary(),
                'metrics': {}
            }
            mock_chart.return_value.generate_charts.return_value = {}
            
            service.generate_report(test_result)
            
            mock_csv.return_value.export.assert_called_once()


if __name__ == '__main__':
    unittest.main()
