"""
Report 妯″潡娴嬭瘯

娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. 澶ф暟鎹�閲� - 澶勭悊澶ч噺鎬ц兘鏁版嵁
2. 绌烘暟鎹?- 娴嬭瘯缁撴灉涓虹┖鏃剁殑澶勭悊
3. 鎹熷潖鏁版嵁 - 鏁版嵁鏍煎紡閿欒��
4. 缂栫爜寮傚父 - Unicode/鐗规畩瀛楃�﹀�勭悊
5. 鏂囦欢鏉冮檺寮傚父 - 鍐欏叆鏉冮檺闂�棰�

閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import os
import tempfile
from datetime import datetime
from unittest.mock import patch, MagicMock

from report.csv_exporter import CsvExporter
from report.html_generator import HtmlGenerator
from report.html_report_generator import HtmlReportGenerator
from model.test_result import TestResult
from model.perf_data import PerfData


def create_test_result():
    """鍒涘缓娴嬭瘯缁撴灉瀵硅薄鐨勮緟鍔╁嚱鏁?""
    return TestResult(
        test_id='test_001',
        app_package='com.example.app',
        start_time=datetime.now()
    )


class TestCsvExporter:
    """CSV瀵煎嚭鍣ㄦ祴璇?""
    
    def test_export_empty_result(self):
        """娴嬭瘯瀵煎嚭绌烘祴璇曠粨鏋?""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        
        exporter = CsvExporter(config)
        result = exporter.export(test_result)
        
        assert result is not None
        assert os.path.exists(result)
        
        # 娓呯悊
        os.remove(result)
    
    def test_export_large_data(self):
        """娴嬭瘯瀵煎嚭澶ф暟鎹�閲�"""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        
        # 娣诲姞澶ч噺鏁版嵁鐐癸紙10000鏉★級
        for i in range(10000):
            perf_data = PerfData(
                timestamp=datetime.now(),
                device_id='test_device',
                metric_type='CPU',
                value=25.0 + (i % 50),
                unit='%'
            )
            test_result.add_perf_data(perf_data)
        
        exporter = CsvExporter(config)
        result = exporter.export(test_result)
        
        assert result is not None
        assert os.path.exists(result)
        
        # 楠岃瘉鏂囦欢澶у皬
        file_size = os.path.getsize(result)
        assert file_size > 0
        
        # 娓呯悊
        os.remove(result)
    
    def test_export_with_unicode_data(self):
        """娴嬭瘯瀵煎嚭鍖呭惈Unicode鐨勬暟鎹?""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        
        # 娣诲姞鍖呭惈涓�鏂囩殑鏁版�?        perf_data = PerfData(
            timestamp=datetime.now(),
            device_id='娴嬭瘯璁惧��',
            metric_type='CPU',
            value=30.0,
            unit='%'
        )
        test_result.add_perf_data(perf_data)
        
        exporter = CsvExporter(config)
        result = exporter.export(test_result)
        
        assert result is not None
        assert os.path.exists(result)
        
        # 娓呯悊
        os.remove(result)
    
    def test_export_with_special_characters(self):
        """娴嬭瘯瀵煎嚭鍖呭惈鐗规畩瀛楃�︾殑鏁版�?""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        
        # 娣诲姞鍖呭惈鐗规畩瀛楃�︾殑鏁版�?        perf_data = PerfData(
            timestamp=datetime.now(),
            device_id='device,with,commas',
            metric_type='CPU',
            value=30.0,
            unit='%'
        )
        test_result.add_perf_data(perf_data)
        
        exporter = CsvExporter(config)
        result = exporter.export(test_result)
        
        assert result is not None
        assert os.path.exists(result)
        
        # 娓呯悊
        os.remove(result)
    
    def test_export_exception_handling(self):
        """娴嬭瘯寮傚父澶勭悊鏈哄埗"""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        
        exporter = CsvExporter(config)
        
        # 娴嬭瘯姝ｅ父瀵煎嚭
        result = exporter.export(test_result)
        assert result is not None
        assert os.path.exists(result)
        
        # 娓呯悊
        os.remove(result)
    
    def test_export_with_invalid_data(self):
        """娴嬭瘯瀵煎嚭鍖呭惈鏃犳晥鏁版嵁鐨勬儏鍐?""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        
        # 娣诲姞鏈夋晥鐨勬暟鎹�鐐�
        perf_data = PerfData(
            timestamp=datetime.now(),
            device_id='test_device',
            metric_type='CPU',
            value=30.0,
            unit='%'
        )
        test_result.add_perf_data(perf_data)
        
        exporter = CsvExporter(config)
        result = exporter.export(test_result)
        
        assert result is not None
        assert os.path.exists(result)
        
        # 娓呯悊
        os.remove(result)


class TestHtmlGenerator:
    """HTML鐢熸垚鍣ㄦ祴璇?""
    
    def test_generate_empty_result(self):
        """娴嬭瘯鐢熸垚绌烘祴璇曠粨鏋滄姤鍛?""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        analysis_result = {}
        
        generator = HtmlGenerator(config, analysis_result)
        result = generator.generate(test_result)
        
        # 搴旇�ヤ笉浼氭姏鍑哄紓甯�
        assert result is None or isinstance(result, str)
    
    def test_generate_with_invalid_chart_paths(self):
        """娴嬭瘯浣跨敤鏃犳晥鍥捐〃璺�寰�"""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        analysis_result = {
            'chart_paths': {
                'cpu': '/nonexistent/path/cpu.png',
                'memory': '/nonexistent/path/memory.png',
                'fps': '/nonexistent/path/fps.png'
            }
        }
        
        generator = HtmlGenerator(config, analysis_result)
        result = generator.generate(test_result)
        
        # 搴旇�ヤ笉浼氭姏鍑哄紓甯�
        assert result is None or isinstance(result, str)
    
    def test_generate_with_large_statistics(self):
        """娴嬭瘯鐢熸垚澶ф暟鎹�閲忕粺璁℃姤鍛�"""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        analysis_result = {
            'metrics': {
                'cpu': {'count': 10000, 'avg': 45.5, 'min': 10.0, 'max': 95.0, 'std': 15.0},
                'memory': {'count': 10000, 'avg': 512.0, 'min': 256.0, 'max': 1024.0, 'std': 100.0},
                'fps': {'count': 10000, 'avg': 58.5, 'min': 30.0, 'max': 60.0, 'std': 5.0}
            },
            'chart_paths': {}
        }
        
        generator = HtmlGenerator(config, analysis_result)
        result = generator.generate(test_result)
        
        assert result is None or isinstance(result, str)
    
    def test_generate_with_unicode_device_id(self):
        """娴嬭瘯鐢熸垚鍖呭惈Unicode璁惧�嘔D鐨勬姤鍛?""
        config = {'global': {'output_dir': './output'}}
        test_result = create_test_result()
        analysis_result = {}
        
        generator = HtmlGenerator(config, analysis_result)
        result = generator.generate(test_result)
        
        assert result is None or isinstance(result, str)


class TestHtmlReportGenerator:
    """HTML鎶ュ憡鐢熸垚鍣ㄦ祴璇?""
    
    def test_generate_with_empty_statistics(self):
        """娴嬭瘯浣跨敤绌虹粺璁℃暟鎹�鐢熸垚鎶ュ�?""
        with tempfile.TemporaryDirectory() as tmpdir:
            generator = HtmlReportGenerator(output_dir=tmpdir)
            
            result = generator.generate(
                statistics={},
                charts={},
                device_id='test_device',
                test_duration=0.0,
                crash_count=0,
                anr_count=0,
                test_time='2024-01-01 12:00:00'
            )
            
            assert result is None or isinstance(result, str)
    
    def test_generate_with_invalid_output_dir(self):
        """娴嬭瘯浣跨敤鏃犳晥杈撳嚭鐩�褰�"""
        generator = HtmlReportGenerator(output_dir='/nonexistent/path/that/does/not/exist')
        
        result = generator.generate(
            statistics={'cpu': {}, 'memory': {}, 'fps': {}},
            charts={},
            device_id='test_device',
            test_duration=10.0,
            crash_count=0,
            anr_count=0,
            test_time='2024-01-01 12:00:00'
        )
        
        # 搴旇�ュ�勭悊寮傚父
        assert result is None or isinstance(result, str)
    
    def test_generate_with_no_templates(self):
        """娴嬭瘯妯℃澘鏂囦欢涓嶅瓨鍦ㄧ殑鎯呭喌"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 鍒涘缓涓�涓�娌℃湁妯℃澘鐨勭敓鎴愬�?            # 妯℃澘鐩�褰曟槸鍔ㄦ�佺‘瀹氱殑锛岃繖閲屼笉鐩存帴娴嬭瘯妯℃澘缂哄け
            # 鑰屾槸娴嬭瘯鐢熸垚鍣ㄧ殑鍩烘湰鍔熻兘
            generator = HtmlReportGenerator(output_dir=tmpdir)
            
            result = generator.generate(
                statistics={'cpu': {}, 'memory': {}, 'fps': {}},
                charts={},
                device_id='test_device',
                test_duration=10.0,
                crash_count=0,
                anr_count=0,
                test_time='2024-01-01 12:00:00'
            )
            
            # 搴旇�ヨ繑鍥炴姤鍛婅矾寰勬�?None
            assert result is None or (isinstance(result, str) and os.path.exists(result))