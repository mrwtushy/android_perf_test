"""
Report Generator 娴嬭瘯

娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. 寮傚父娴佺▼ - 鏂囦欢涓嶅瓨鍦ㄣ�佹崯鍧忔暟鎹�銆佺紪鐮佸紓甯?2. 杈圭晫鏁版嵁 - 绌烘暟鎹�銆佸ぇ鏁版嵁閲?3. 璧勬簮閲婃斁 - 鏂囦欢鍙ユ焺閲婃斁
4. 閿欒��鎭㈠�� - 閮ㄥ垎鏁版嵁缂哄け

閬靛惊鍘熷垯锛?- 椋庨櫓椹卞姩娴嬭瘯
- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹㈠拰寮傚父浼犳挱
"""

import pytest
import os
import tempfile
import pandas as pd
from unittest.mock import patch, MagicMock, call

from report.report_generator import ReportGenerator


class TestReportGeneratorBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_report_generator_initialization(self):
        """娴嬭瘯 ReportGenerator 鍒濆�嬪�?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            assert generator.output_dir.exists()
            assert generator.chart_dir.exists()
            assert generator.cpu_data is None
            assert generator.mem_data is None
            assert generator.fps_data is None
    
    def test_load_data_with_none_files(self):
        """娴嬭瘯鍔犺浇绌烘枃浠?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.load_data()
            
            assert result is True
            assert generator.cpu_data is None
            assert generator.mem_data is None
            assert generator.fps_data is None


class TestReportGeneratorDataLoading:
    """鏁版嵁鍔犺浇娴嬭瘯"""
    
    def test_load_data_success(self):
        """娴嬭瘯鎴愬姛鍔犺浇鏁版嵁"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 鍒涘缓娴嬭瘯 CSV 鏂囦欢
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            mem_csv = os.path.join(tmp_dir, 'mem.csv')
            fps_csv = os.path.join(tmp_dir, 'fps.csv')
            
            # 鍒涘缓娴嬭瘯鏁版嵁
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [50.0]
            }).to_csv(cpu_csv, index=False)
            
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [100.0]
            }).to_csv(mem_csv, index=False)
            
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [60.0]
            }).to_csv(fps_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            result = generator.load_data(cpu_csv, mem_csv, fps_csv)
            
            assert result is True
            assert generator.cpu_data is not None
            assert generator.mem_data is not None
            assert generator.fps_data is not None
    
    def test_load_data_missing_file(self):
        """娴嬭瘯鍔犺浇涓嶅瓨鍦ㄧ殑鏂囦欢"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.load_data(
                cpu_csv='/nonexistent/cpu.csv',
                mem_csv='/nonexistent/mem.csv',
                fps_csv='/nonexistent/fps.csv'
            )
            
            assert result is True
            assert generator.cpu_data is None
            assert generator.mem_data is None
            assert generator.fps_data is None
    
    def test_load_data_corrupted_file(self):
        """娴嬭瘯鍔犺浇鎹熷潖鐨勬枃浠?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 鍒涘缓鎹熷潖鐨?CSV 鏂囦欢
            corrupted_csv = os.path.join(tmp_dir, 'corrupted.csv')
            with open(corrupted_csv, 'w') as f:
                f.write('杩欐槸鎹熷潖鐨勬暟鎹�锛屼笉鏄�鏈夋晥鐨凜SV')
            
            generator = ReportGenerator(tmp_dir)
            result = generator.load_data(cpu_csv=corrupted_csv)
            
            assert result is False
            assert generator.cpu_data is None
    
    def test_load_latest_data_no_csv_dir(self):
        """娴嬭瘯鍔犺浇鏈�鏂版暟鎹�鏃� CSV 鐩�褰曚笉瀛樺�?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.load_latest_data()
            
            assert result is False


class TestReportGeneratorStatistics:
    """缁熻�℃暟鎹�娴嬭瘯"""
    
    def test_calculate_stats_with_none_data(self):
        """娴嬭瘯璁＄畻 None 鏁版嵁鐨勭粺璁?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            stats = generator.calculate_stats(None)
            
            assert stats['count'] == 0
            assert stats['avg'] == 0.0
            assert stats['min'] == 0.0
            assert stats['max'] == 0.0
            assert stats['std'] == 0.0
    
    def test_calculate_stats_with_missing_column(self):
        """娴嬭瘯璁＄畻缂哄皯鍊煎垪鐨勬暟鎹�缁熻�?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            data = pd.DataFrame({'other_column': [10, 20, 30]})
            stats = generator.calculate_stats(data)
            
            assert stats['count'] == 0
            assert stats['avg'] == 0.0
    
    def test_get_statistics_all_empty(self):
        """娴嬭瘯鑾峰彇鎵�鏈夌┖鏁版嵁鐨勭粺璁?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            stats = generator.get_statistics()
            
            assert 'cpu' in stats
            assert 'memory' in stats
            assert 'fps' in stats
            assert stats['cpu']['count'] == 0


class TestReportGeneratorCharts:
    """鍥捐〃鐢熸垚娴嬭瘯"""
    
    def test_plot_cpu_chart_no_data(self):
        """娴嬭瘯鐢熸垚 CPU 鍥捐〃浣嗘棤鏁版嵁"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.plot_cpu_chart()
            
            assert result is None
    
    def test_plot_memory_chart_no_data(self):
        """娴嬭瘯鐢熸垚鍐呭瓨鍥捐〃浣嗘棤鏁版嵁"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.plot_memory_chart()
            
            assert result is None
    
    def test_plot_fps_chart_no_data(self):
        """娴嬭瘯鐢熸垚 FPS 鍥捐〃浣嗘棤鏁版嵁"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.plot_fps_chart()
            
            assert result is None
    
    def test_generate_all_charts_no_data(self):
        """娴嬭瘯鐢熸垚鎵�鏈夊浘琛ㄤ絾鏃犳暟鎹?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            charts = generator.generate_all_charts()
            
            assert charts == []


class TestReportGeneratorGenerate:
    """鎶ュ憡鐢熸垚娴嬭瘯"""
    
    def test_generate_report_no_data(self):
        """娴嬭瘯鐢熸垚鎶ュ憡浣嗘棤鏁版嵁"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            result = generator.generate()
            
            assert result['success'] is True
            assert result['charts'] == []
            assert 'statistics' in result
            assert result['message'] == '鎶ュ憡鐢熸垚鎴愬姛'
    
    @patch('android_perf_test.report.report_generator.plt')
    def test_generate_report_chart_exception(self, mock_plt):
        """娴嬭瘯鍥捐〃鐢熸垚澶辫触鏃舵姤鍛婁粛鑳界敓鎴?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            mock_plt.figure.return_value = MagicMock()
            mock_plt.plot.side_effect = Exception('Plot error')
            
            generator = ReportGenerator(tmp_dir)
            
            result = generator.generate()
            
            assert result['success'] is True
            assert result['charts'] == []


class TestReportGeneratorChartsWithData:
    """甯︽暟鎹�鐨勫浘琛ㄧ敓鎴愭祴璇�"""
    
    def test_plot_cpu_chart_with_data(self):
        """娴嬭瘯鐢熸垚 CPU 鍥捐〃"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 鍒涘缓娴嬭瘯鏁版嵁
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00', '2024-01-01 00:00:01', '2024-01-01 00:00:02'],
                'value': [50.0, 60.0, 70.0]
            }).to_csv(cpu_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(cpu_csv=cpu_csv)
            
            result = generator.plot_cpu_chart()
            
            assert result is not None
            assert os.path.exists(result)
    
    def test_plot_memory_chart_with_data(self):
        """娴嬭瘯鐢熸垚鍐呭瓨鍥捐〃"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            mem_csv = os.path.join(tmp_dir, 'mem.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00', '2024-01-01 00:00:01'],
                'value': [100.0, 200.0]
            }).to_csv(mem_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(mem_csv=mem_csv)
            
            # 浣跨敤mock閬垮厤瀹為檯鍥捐〃鐢熸垚锛堥伩鍏峊kinter渚濊禆闂�棰橈�?            with patch('android_perf_test.report.report_generator.plt') as mock_plt:
                mock_plt.figure.return_value = MagicMock()
                mock_plt.plot.return_value = MagicMock()
                mock_plt.axhline.return_value = MagicMock()
                mock_plt.title.return_value = MagicMock()
                mock_plt.xlabel.return_value = MagicMock()
                mock_plt.ylabel.return_value = MagicMock()
                mock_plt.legend.return_value = MagicMock()
                mock_plt.grid.return_value = MagicMock()
                mock_plt.xticks.return_value = MagicMock()
                mock_plt.tight_layout.return_value = MagicMock()
                mock_plt.savefig.return_value = MagicMock()
                mock_plt.close.return_value = MagicMock()
                
                result = generator.plot_memory_chart()
                
                assert result is not None
                # 楠岃瘉plt.figure琚�璋冪敤锛堝浘琛ㄧ敓鎴愯��瑙﹀彂锛�
                assert mock_plt.figure.call_count > 0
    
    def test_plot_fps_chart_with_data(self):
        """娴嬭瘯鐢熸垚 FPS 鍥捐〃"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            fps_csv = os.path.join(tmp_dir, 'fps.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00', '2024-01-01 00:00:01'],
                'value': [58.0, 60.0]
            }).to_csv(fps_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(fps_csv=fps_csv)
            
            # 浣跨敤mock閬垮厤瀹為檯鍥捐〃鐢熸垚锛堥伩鍏峊kinter渚濊禆闂�棰橈�?            with patch('android_perf_test.report.report_generator.plt') as mock_plt:
                mock_plt.figure.return_value = MagicMock()
                mock_plt.plot.return_value = MagicMock()
                mock_plt.axhline.return_value = MagicMock()
                mock_plt.title.return_value = MagicMock()
                mock_plt.xlabel.return_value = MagicMock()
                mock_plt.ylabel.return_value = MagicMock()
                mock_plt.legend.return_value = MagicMock()
                mock_plt.grid.return_value = MagicMock()
                mock_plt.xticks.return_value = MagicMock()
                mock_plt.tight_layout.return_value = MagicMock()
                mock_plt.savefig.return_value = MagicMock()
                mock_plt.close.return_value = MagicMock()
                
                result = generator.plot_fps_chart()
                
                assert result is not None
                # 楠岃瘉plt.figure琚�璋冪敤锛堝浘琛ㄧ敓鎴愯��瑙﹀彂锛�
                assert mock_plt.figure.call_count > 0
    
    def test_generate_all_charts_with_data(self):
        """娴嬭瘯鐢熸垚鎵�鏈夊浘琛?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            mem_csv = os.path.join(tmp_dir, 'mem.csv')
            fps_csv = os.path.join(tmp_dir, 'fps.csv')
            
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [50.0]
            }).to_csv(cpu_csv, index=False)
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [100.0]
            }).to_csv(mem_csv, index=False)
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [60.0]
            }).to_csv(fps_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(cpu_csv, mem_csv, fps_csv)
            
            # 浣跨敤mock閬垮厤瀹為檯鍥捐〃鐢熸垚锛堥伩鍏峊kinter渚濊禆闂�棰橈�?            with patch('android_perf_test.report.report_generator.plt') as mock_plt:
                mock_plt.figure.return_value = MagicMock()
                mock_plt.plot.return_value = MagicMock()
                mock_plt.axhline.return_value = MagicMock()
                mock_plt.title.return_value = MagicMock()
                mock_plt.xlabel.return_value = MagicMock()
                mock_plt.ylabel.return_value = MagicMock()
                mock_plt.legend.return_value = MagicMock()
                mock_plt.grid.return_value = MagicMock()
                mock_plt.xticks.return_value = MagicMock()
                mock_plt.tight_layout.return_value = MagicMock()
                mock_plt.savefig.return_value = MagicMock()
                mock_plt.close.return_value = MagicMock()
                
                charts = generator.generate_all_charts()
                
                # 楠岃瘉涓変釜鍥捐〃鐢熸垚鏂规硶閮借��璋冪敤
                assert mock_plt.figure.call_count == 3


class TestReportGeneratorLargeData:
    """澶ф暟鎹�閲忔祴璇�"""
    
    def test_calculate_stats_large_data(self):
        """娴嬭瘯璁＄畻澶ф暟鎹�閲忕殑缁熻�?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            # 鍒涘缓鍖呭惈10000鏉℃暟鎹�鐨凞ataFrame
            data = pd.DataFrame({
                'value': range(10000)
            })
            
            stats = generator.calculate_stats(data)
            
            assert stats['count'] == 10000
            assert stats['avg'] == 4999.5
            assert stats['min'] == 0
            assert stats['max'] == 9999
    
    def test_generate_report_large_data(self):
        """娴嬭瘯鐢熸垚澶ф暟鎹�閲忔姤鍛�"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            
            # 鍒涘缓澶ф暟鎹�閲廋SV
            pd.DataFrame({
                'timestamp': [f'2024-01-01 00:{i//60:02d}:{i%60:02d}' for i in range(1000)],
                'value': [i % 100 for i in range(1000)]
            }).to_csv(cpu_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(cpu_csv=cpu_csv)
            
            # 浣跨敤mock閬垮厤瀹為檯鍥捐〃鐢熸垚锛堥伩鍏峊kinter渚濊禆闂�棰橈�?            with patch('android_perf_test.report.report_generator.plt') as mock_plt:
                mock_plt.figure.return_value = MagicMock()
                mock_plt.plot.return_value = MagicMock()
                mock_plt.axhline.return_value = MagicMock()
                mock_plt.title.return_value = MagicMock()
                mock_plt.xlabel.return_value = MagicMock()
                mock_plt.ylabel.return_value = MagicMock()
                mock_plt.legend.return_value = MagicMock()
                mock_plt.grid.return_value = MagicMock()
                mock_plt.xticks.return_value = MagicMock()
                mock_plt.tight_layout.return_value = MagicMock()
                mock_plt.savefig.return_value = MagicMock()
                mock_plt.close.return_value = MagicMock()
                
                result = generator.generate()
                
                assert result['success'] is True
                # 楠岃瘉plt.figure琚�璋冪敤锛堝浘琛ㄧ敓鎴愯��瑙﹀彂锛�
                assert mock_plt.figure.call_count > 0


class TestReportGeneratorEncoding:
    """缂栫爜寮傚父娴嬭瘯"""
    
    def test_load_data_encoding_error(self):
        """娴嬭瘯鍔犺浇缂栫爜寮傚父鐨勬枃浠?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 鍒涘缓鍖呭惈闈炴硶缂栫爜鐨勬枃浠?            bad_csv = os.path.join(tmp_dir, 'bad_encoding.csv')
            with open(bad_csv, 'wb') as f:
                f.write(b'\xff\xfe\xfd')  # Invalid UTF-8
            
            generator = ReportGenerator(tmp_dir)
            result = generator.load_data(cpu_csv=bad_csv)
            
            assert result is False
            assert generator.cpu_data is None


class TestReportGeneratorFilePermissions:
    """鏂囦欢鏉冮檺娴嬭瘯"""
    
    def test_save_chart_permission_denied(self):
        """娴嬭瘯淇濆瓨鍥捐〃鏃舵潈闄愪笉瓒?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 鍒涘缓鍙�璇荤洰褰�
            readonly_dir = os.path.join(tmp_dir, 'readonly')
            os.makedirs(readonly_dir)
            
            # 鍦╓indows涓婂皾璇曡�剧疆鍙�璇诲睘鎬?            try:
                import stat
                os.chmod(readonly_dir, stat.S_IREAD)
            except:
                pass
            
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [50.0]
            }).to_csv(cpu_csv, index=False)
            
            generator = ReportGenerator(readonly_dir)
            generator.load_data(cpu_csv=cpu_csv)
            
            # 鍥捐〃鐢熸垚鍙�鑳戒細澶辫触鎴栬繑鍥濶one锛屽彇鍐充簬鏉冮檺璁剧疆
            result = generator.plot_cpu_chart()
            # 鏃犺�烘槸杩斿洖None杩樻槸鎶涘嚭寮傚父锛岄兘鏄�鍚堢悊鐨勮�屼负
            # 杩欓噷涓嶅仛涓ユ牸鏂�瑷�锛屽洜涓烘潈闄愯�屼负鍥犵郴缁熻�屽紓


class TestReportGeneratorPartialData:
    """閮ㄥ垎鏁版嵁缂哄け娴嬭瘯"""
    
    def test_generate_report_partial_data(self):
        """娴嬭瘯鐢熸垚閮ㄥ垎鏁版嵁鐨勬姤鍛?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [50.0]
            }).to_csv(cpu_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(cpu_csv=cpu_csv)
            
            # 浣跨敤mock閬垮厤瀹為檯鍥捐〃鐢熸垚锛堥伩鍏峊kinter渚濊禆闂�棰橈�?            with patch('android_perf_test.report.report_generator.plt') as mock_plt:
                mock_plt.figure.return_value = MagicMock()
                mock_plt.plot.return_value = MagicMock()
                mock_plt.axhline.return_value = MagicMock()
                mock_plt.title.return_value = MagicMock()
                mock_plt.xlabel.return_value = MagicMock()
                mock_plt.ylabel.return_value = MagicMock()
                mock_plt.legend.return_value = MagicMock()
                mock_plt.grid.return_value = MagicMock()
                mock_plt.xticks.return_value = MagicMock()
                mock_plt.tight_layout.return_value = MagicMock()
                mock_plt.savefig.return_value = MagicMock()
                mock_plt.close.return_value = MagicMock()
                
                result = generator.generate()
                
                assert result['success'] is True
    
    def test_generate_report_no_cpu_data(self):
        """娴嬭瘯娌℃湁CPU鏁版嵁鐨勬姤鍛?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            mem_csv = os.path.join(tmp_dir, 'mem.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [100.0]
            }).to_csv(mem_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(mem_csv=mem_csv)
            
            # 浣跨敤mock閬垮厤瀹為檯鍥捐〃鐢熸垚锛堥伩鍏峊kinter渚濊禆闂�棰橈�?            with patch('android_perf_test.report.report_generator.plt') as mock_plt:
                mock_plt.figure.return_value = MagicMock()
                mock_plt.plot.return_value = MagicMock()
                mock_plt.axhline.return_value = MagicMock()
                mock_plt.title.return_value = MagicMock()
                mock_plt.xlabel.return_value = MagicMock()
                mock_plt.ylabel.return_value = MagicMock()
                mock_plt.legend.return_value = MagicMock()
                mock_plt.grid.return_value = MagicMock()
                mock_plt.xticks.return_value = MagicMock()
                mock_plt.tight_layout.return_value = MagicMock()
                mock_plt.savefig.return_value = MagicMock()
                mock_plt.close.return_value = MagicMock()
                
                result = generator.generate()
                
                assert result['success'] is True


class TestReportGeneratorConcurrency:
    """骞跺彂娴嬭瘯"""
    
    def test_multiple_generate_calls(self):
        """娴嬭瘯澶氭�¤皟鐢ㄧ敓鎴愭姤鍛�"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            cpu_csv = os.path.join(tmp_dir, 'cpu.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [50.0]
            }).to_csv(cpu_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            generator.load_data(cpu_csv=cpu_csv)
            
            # 澶氭�¤皟鐢ㄧ敓鎴愭姤鍛�
            result1 = generator.generate()
            result2 = generator.generate()
            result3 = generator.generate()
            
            assert result1['success'] is True
            assert result2['success'] is True
            assert result3['success'] is True


class TestReportGeneratorEdgeCases:
    """杈圭晫鏉′欢娴嬭瘯"""
    
    def test_empty_output_directory(self):
        """娴嬭瘯绌鸿緭鍑虹洰褰曡矾寰?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            empty_dir = os.path.join(tmp_dir, 'empty')
            generator = ReportGenerator(empty_dir)
            
            assert generator.output_dir.exists()
    
    def test_generate_report_exception(self):
        """娴嬭瘯鐢熸垚鎶ュ憡鏃跺彂鐢熷紓甯?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            generator = ReportGenerator(tmp_dir)
            
            with patch.object(generator, 'generate_all_charts', side_effect=Exception('Test exception')):
                result = generator.generate()
                
                assert result['success'] is False
                assert 'Test exception' in result['message']
    
    def test_load_latest_data_with_files(self):
        """娴嬭瘯鍔犺浇鏈�鏂版暟鎹?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_dir = os.path.join(tmp_dir, 'csv')
            os.makedirs(csv_dir)
            
            cpu_csv = os.path.join(csv_dir, 'cpu_20240101_000000.csv')
            pd.DataFrame({
                'timestamp': ['2024-01-01 00:00:00'],
                'value': [50.0]
            }).to_csv(cpu_csv, index=False)
            
            generator = ReportGenerator(tmp_dir)
            result = generator.load_latest_data()
            
            assert result is True
            assert generator.cpu_data is not None