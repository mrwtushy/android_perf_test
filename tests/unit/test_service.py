"""
Service 妯″潡娴嬭瘯

娴嬭瘯閲嶇偣锛?1. CollectorService - 閲囬泦鍣ㄥ崗璋冨拰绠＄悊
2. MonkeyService - Monkey娴嬭瘯绠＄悊
3. ReportService - 鎶ュ憡鐢熸垚鏈嶅姟

閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import threading
import time
from datetime import datetime
from unittest.mock import patch, MagicMock

from service.collector_service import CollectorService
from service.monkey_service import MonkeyService
from service.report_service import ReportService
from model.test_result import TestResult


def create_test_result():
    """鍒涘缓娴嬭瘯缁撴灉瀵硅薄鐨勮緟鍔╁嚱鏁?""
    return TestResult(
        test_id='test_001',
        app_package='com.example.app',
        start_time=datetime.now()
    )


class TestCollectorService:
    """閲囬泦鏈嶅姟娴嬭瘯"""
    
    def test_service_initialization(self):
        """娴嬭瘯鏈嶅姟鍒濆�嬪�?""
        config = {
            'collectors': {
                'cpu': {'enabled': False},
                'memory': {'enabled': False},
                'fps': {'enabled': False},
                'logcat': {'enabled': False}
            }
        }
        test_result = create_test_result()
        
        service = CollectorService(config, test_result)
        
        assert service.collectors == {}
        assert service._running is False
    
    @patch('android_perf_test.service.collector_service.CpuCollector')
    @patch('android_perf_test.service.collector_service.MemCollector')
    def test_start_collection_with_collectors(self, mock_mem, mock_cpu):
        """娴嬭瘯鍚�鍔ㄩ噰闆嗘湇鍔★紙甯﹂噰闆嗗櫒锛�"""
        config = {
            'collectors': {
                'cpu': {'enabled': True, 'interval': 1000},
                'memory': {'enabled': True, 'interval': 2000},
                'fps': {'enabled': False},
                'logcat': {'enabled': False}
            },
            'device': {'device_id': 'test_device'}
        }
        test_result = create_test_result()
        
        service = CollectorService(config, test_result)
        service.start_collection()
        
        assert service._running is True
        assert len(service.collectors) == 2
        assert 'cpu' in service.collectors
        assert 'memory' in service.collectors
        mock_cpu.return_value.start.assert_called_once()
        mock_mem.return_value.start.assert_called_once()
        
        service.stop_collection()
    
    @patch('android_perf_test.service.collector_service.CpuCollector')
    def test_start_no_enabled_collectors(self, mock_cpu):
        """娴嬭瘯鍚�鍔ㄦ椂娌℃湁鍚�鐢ㄧ殑閲囬泦鍣?""
        config = {
            'collectors': {
                'cpu': {'enabled': False},
                'memory': {'enabled': False},
                'fps': {'enabled': False},
                'logcat': {'enabled': False}
            }
        }
        test_result = create_test_result()
        
        service = CollectorService(config, test_result)
        service.start_collection()
        
        assert service._running is True
        assert len(service.collectors) == 0
        
        service.stop_collection()
    
    @patch('android_perf_test.service.collector_service.CpuCollector')
    def test_stop_collection(self, mock_cpu):
        """娴嬭瘯鍋滄�㈤噰闆嗘湇鍔�"""
        config = {
            'collectors': {
                'cpu': {'enabled': True, 'interval': 1000}
            }
        }
        test_result = create_test_result()
        
        service = CollectorService(config, test_result)
        service.start_collection()
        
        assert service._running is True
        
        service.stop_collection()
        
        assert service._running is False
        mock_cpu.return_value.stop.assert_called_once()
    
    @patch('android_perf_test.service.collector_service.CpuCollector')
    def test_stop_not_running(self, mock_cpu):
        """娴嬭瘯鍋滄�㈡湭杩愯�岀殑鏈嶅姟"""
        config = {
            'collectors': {
                'cpu': {'enabled': True}
            }
        }
        test_result = create_test_result()
        
        service = CollectorService(config, test_result)
        
        # 涓嶄細鎶涘嚭寮傚父
        service.stop_collection()


class TestMonkeyService:
    """Monkey鏈嶅姟娴嬭瘯"""
    
    def test_service_initialization(self):
        """娴嬭瘯鏈嶅姟鍒濆�嬪�?""
        config = {
            'adb': {'adb_path': 'adb'},
            'device': {'device_id': 'test_device'},
            'monkey': {'package': 'com.example.app'}
        }
        test_result = create_test_result()
        
        service = MonkeyService(config, test_result)
        
        assert service.config == config
    
    @patch('android_perf_test.service.monkey_service.MonkeyRunner')
    def test_start_monkey_success(self, mock_runner):
        """娴嬭瘯鍚�鍔∕onkey鎴愬姛"""
        config = {
            'adb': {'adb_path': 'adb'},
            'device': {'device_id': 'test_device'},
            'monkey': {
                'package': 'com.example.app',
                'count': 1000,
                'throttle': 100
            }
        }
        test_result = create_test_result()
        
        mock_instance = mock_runner.return_value
        mock_instance.start.return_value = True
        
        service = MonkeyService(config, test_result)
        result = service.start_monkey()
        
        assert result is True
        mock_instance.start.assert_called_once()
    
    @patch('android_perf_test.service.monkey_service.MonkeyRunner')
    def test_start_monkey_failure(self, mock_runner):
        """娴嬭瘯鍚�鍔∕onkey澶辫触"""
        config = {
            'adb': {'adb_path': 'adb'},
            'device': {'device_id': 'test_device'},
            'monkey': {
                'package': 'com.example.app'
            }
        }
        test_result = create_test_result()
        
        mock_instance = mock_runner.return_value
        mock_instance.start.return_value = False
        
        service = MonkeyService(config, test_result)
        result = service.start_monkey()
        
        assert result is False
    
    @patch('android_perf_test.service.monkey_service.MonkeyRunner')
    def test_stop_monkey(self, mock_runner):
        """娴嬭瘯鍋滄��Monkey"""
        config = {
            'adb': {'adb_path': 'adb'},
            'device': {'device_id': 'test_device'},
            'monkey': {'package': 'com.example.app'}
        }
        test_result = create_test_result()
        
        mock_instance = mock_runner.return_value
        mock_instance.stop.return_value = True
        
        service = MonkeyService(config, test_result)
        result = service.stop_monkey()
        
        assert result is True
        mock_instance.stop.assert_called_once()
    
    @patch('android_perf_test.service.monkey_service.MonkeyRunner')
    def test_get_status_running(self, mock_runner):
        """娴嬭瘯鑾峰彇杩愯�岀姸鎬?""
        config = {
            'adb': {'adb_path': 'adb'},
            'device': {'device_id': 'test_device'},
            'monkey': {'package': 'com.example.app'}
        }
        test_result = create_test_result()
        
        mock_instance = mock_runner.return_value
        mock_instance.is_running.return_value = True
        
        service = MonkeyService(config, test_result)
        status = service.get_status()
        
        assert status == 'RUNNING'
    
    @patch('android_perf_test.service.monkey_service.MonkeyRunner')
    def test_get_status_stopped(self, mock_runner):
        """娴嬭瘯鑾峰彇鍋滄�㈢姸鎬?""
        config = {
            'adb': {'adb_path': 'adb'},
            'device': {'device_id': 'test_device'},
            'monkey': {'package': 'com.example.app'}
        }
        test_result = create_test_result()
        
        mock_instance = mock_runner.return_value
        mock_instance.is_running.return_value = False
        
        service = MonkeyService(config, test_result)
        status = service.get_status()
        
        assert status == 'STOPPED'


class TestReportService:
    """鎶ュ憡鏈嶅姟娴嬭瘯"""
    
    def test_service_initialization(self):
        """娴嬭瘯鏈嶅姟鍒濆�嬪�?""
        config = {
            'report': {
                'generate_csv': True,
                'generate_html': True,
                'include_charts': True
            },
            'global': {'output_dir': './output'}
        }
        
        service = ReportService(config)
        
        assert service.config == config
    
    @patch('android_perf_test.service.report_service.CsvExporter')
    @patch('android_perf_test.service.report_service.DataAnalyzer')
    @patch('android_perf_test.service.report_service.ChartGenerator')
    @patch('android_perf_test.service.report_service.HtmlGenerator')
    def test_generate_report(self, mock_html, mock_chart, mock_analyzer, mock_csv):
        """娴嬭瘯鐢熸垚鎶ュ憡"""
        config = {
            'report': {
                'generate_csv': True,
                'generate_html': True,
                'include_charts': True
            },
            'global': {'output_dir': './output'}
        }
        
        test_result = create_test_result()
        
        mock_analyzer_instance = mock_analyzer.return_value
        mock_analyzer_instance.calculate_metrics.return_value = {}
        
        mock_chart_instance = mock_chart.return_value
        mock_chart_instance.generate_charts.return_value = ['chart1.png', 'chart2.png']
        
        service = ReportService(config)
        service.generate_report(test_result)
        
        mock_csv.return_value.export.assert_called_once_with(test_result)
        mock_analyzer.assert_called_once_with(test_result)
        mock_chart_instance.generate_charts.assert_called_once()
        mock_html.return_value.generate.assert_called_once_with(test_result)
    
    @patch('android_perf_test.service.report_service.CsvExporter')
    @patch('android_perf_test.service.report_service.DataAnalyzer')
    @patch('android_perf_test.service.report_service.ChartGenerator')
    @patch('android_perf_test.service.report_service.HtmlGenerator')
    def test_generate_report_csv_only(self, mock_html, mock_chart, mock_analyzer, mock_csv):
        """娴嬭瘯浠呯敓鎴怌SV鎶ュ憡"""
        config = {
            'report': {
                'generate_csv': True,
                'generate_html': False,
                'include_charts': False
            },
            'global': {'output_dir': './output'}
        }
        
        test_result = create_test_result()
        
        service = ReportService(config)
        service.generate_report(test_result)
        
        mock_csv.return_value.export.assert_called_once()
        mock_html.return_value.generate.assert_not_called()
        mock_chart_instance = mock_chart.return_value
        mock_chart_instance.generate_charts.assert_not_called()
    
    @patch('android_perf_test.service.report_service.CsvExporter')
    @patch('android_perf_test.service.report_service.DataAnalyzer')
    @patch('android_perf_test.service.report_service.ChartGenerator')
    @patch('android_perf_test.service.report_service.HtmlGenerator')
    def test_generate_report_empty_result(self, mock_html, mock_chart, mock_analyzer, mock_csv):
        """娴嬭瘯绌烘祴璇曠粨鏋滅敓鎴愭姤鍛?""
        config = {
            'report': {
                'generate_csv': True,
                'generate_html': True,
                'include_charts': True
            },
            'global': {'output_dir': './output'}
        }
        
        test_result = create_test_result()
        
        service = ReportService(config)
        
        # 涓嶅簲鎶涘嚭寮傚父
        service.generate_report(test_result)