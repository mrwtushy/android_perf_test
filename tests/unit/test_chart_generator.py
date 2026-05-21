"""
Chart Generator 娴嬭瘯

娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. 寮傚父娴佺▼ - 閰嶇疆閿欒��銆佹暟鎹�缂哄け銆佹枃浠跺啓鍏ュけ璐?2. 杈圭晫鏁版嵁 - 绌烘暟鎹�銆佸ぇ鏁版嵁閲忋�佹瀬绔�鍊?3. 璧勬簮閲婃斁 - 鏂囦欢鍙ユ焺閲婃斁銆佸唴瀛樻硠婕?4. 閿欒��鎭㈠�� - 閮ㄥ垎鍥捐〃鐢熸垚澶辫触
5. 骞跺彂鎺у埗 - 澶氫釜鍥捐〃鐢熸垚浠诲姟

閬靛惊鍘熷垯锛?- 椋庨櫓椹卞姩娴嬭瘯
- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹㈠拰寮傚父浼犳挱
"""

import pytest
import os
import tempfile
from unittest.mock import patch, MagicMock, call

from analyzer.chart_generator import ChartGenerator


class TestChartGeneratorBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_chart_generator_initialization(self):
        """娴嬭瘯 ChartGenerator 鍒濆�嬪�?""
        config = {
            'global': {
                'output_dir': './output'
            }
        }
        analysis_result = {
            'metrics': {}
        }
        
        generator = ChartGenerator(config, analysis_result)
        
        assert generator.config == config
        assert generator.analysis_result == analysis_result
        assert generator.output_dir == './output'
    
    def test_chart_generator_default_output_dir(self):
        """娴嬭瘯榛樿�よ緭鍑虹洰褰�"""
        config = {}
        analysis_result = {
            'metrics': {}
        }
        
        generator = ChartGenerator(config, analysis_result)
        
        assert generator.output_dir == './output'


class TestChartGeneratorGenerateCharts:
    """鍥捐〃鐢熸垚娴嬭瘯"""
    
    def test_generate_charts_empty_metrics(self):
        """娴嬭瘯鐢熸垚绌烘寚鏍囩殑鍥捐〃"""
        config = {
            'global': {
                'output_dir': './output'
            }
        }
        analysis_result = {
            'metrics': {}
        }
        
        generator = ChartGenerator(config, analysis_result)
        chart_paths = generator.generate_charts()
        
        assert chart_paths == {}
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_generate_charts_with_data(self, mock_plt):
        """娴嬭瘯鐢熸垚鏈夋暟鎹�鐨勫浘琛�"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30, 40, 50],
                        'unit': '%',
                        'min': 10,
                        'max': 50,
                        'avg': 30,
                        'median': 30
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            mock_plt.plot.return_value = MagicMock()
            mock_plt.bar.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            chart_paths = generator.generate_charts()
            
            assert 'cpu' in chart_paths
            assert 'line' in chart_paths['cpu']
            assert 'bar' in chart_paths['cpu']
            assert mock_plt.figure.call_count == 2
            assert mock_plt.savefig.call_count == 2
            assert mock_plt.close.call_count == 2
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_generate_charts_multiple_metrics(self, mock_plt):
        """娴嬭瘯鐢熸垚澶氫釜鎸囨爣鐨勫浘琛?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30],
                        'unit': '%',
                        'min': 10,
                        'max': 30,
                        'avg': 20,
                        'median': 20
                    },
                    'memory': {
                        'data_points': [100, 200, 300],
                        'unit': 'MB',
                        'min': 100,
                        'max': 300,
                        'avg': 200,
                        'median': 200
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            chart_paths = generator.generate_charts()
            
            assert len(chart_paths) == 2
            assert 'cpu' in chart_paths
            assert 'memory' in chart_paths
            assert mock_plt.figure.call_count == 4  # 姣忎釜鎸囨爣2涓�鍥捐�?

class TestChartGeneratorEdgeCases:
    """杈圭晫鏉′欢娴嬭瘯"""
    
    def test_generate_charts_no_analysis_result(self):
        """娴嬭瘯鍒嗘瀽缁撴灉涓虹┖"""
        config = {
            'global': {
                'output_dir': './output'
            }
        }
        analysis_result = {}
        
        generator = ChartGenerator(config, analysis_result)
        chart_paths = generator.generate_charts()
        
        assert chart_paths == {}
    
    def test_generate_charts_missing_metrics_key(self):
        """娴嬭瘯缂哄皯metrics閿?""
        config = {
            'global': {
                'output_dir': './output'
            }
        }
        analysis_result = {
            'other_key': {}
        }
        
        generator = ChartGenerator(config, analysis_result)
        chart_paths = generator.generate_charts()
        
        assert chart_paths == {}
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_generate_charts_empty_data_points(self, mock_plt):
        """娴嬭瘯绌烘暟鎹�鐐�"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [],
                        'unit': '%',
                        'min': 0,
                        'max': 0,
                        'avg': 0,
                        'median': 0
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            chart_paths = generator.generate_charts()
            
            assert 'cpu' in chart_paths
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_generate_charts_large_data(self, mock_plt):
        """娴嬭瘯澶ф暟鎹�閲�"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': list(range(10000)),
                        'unit': '%',
                        'min': 0,
                        'max': 9999,
                        'avg': 4999.5,
                        'median': 4999.5
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            chart_paths = generator.generate_charts()
            
            assert 'cpu' in chart_paths


class TestChartGeneratorErrorHandling:
    """閿欒��澶勭悊娴嬭瘯"""
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_plot_line_exception(self, mock_plt):
        """娴嬭瘯鎶樼嚎鍥剧敓鎴愬紓甯?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30],
                        'unit': '%',
                        'min': 10,
                        'max': 30,
                        'avg': 20,
                        'median': 20
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            mock_plt.plot.side_effect = Exception('Plot error')
            
            generator = ChartGenerator(config, analysis_result)
            
            # 娴嬭瘯浼氭姏鍑哄紓甯革紝鍥犱负_plot_line娌℃湁try-except
            with pytest.raises(Exception):
                generator.generate_charts()
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_plot_bar_exception(self, mock_plt):
        """娴嬭瘯鏌辩姸鍥剧敓鎴愬紓甯?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30],
                        'unit': '%',
                        'min': 10,
                        'max': 30,
                        'avg': 20,
                        'median': 20
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            mock_plt.plot.return_value = MagicMock()
            mock_plt.bar.side_effect = Exception('Bar error')
            
            generator = ChartGenerator(config, analysis_result)
            
            # 娴嬭瘯浼氭姏鍑哄紓甯?            with pytest.raises(Exception):
                generator.generate_charts()
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_savefig_exception(self, mock_plt):
        """娴嬭瘯淇濆瓨鍥捐〃寮傚父"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            readonly_dir = os.path.join(tmp_dir, 'readonly')
            os.makedirs(readonly_dir)
            
            config = {
                'global': {
                    'output_dir': readonly_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30],
                        'unit': '%',
                        'min': 10,
                        'max': 30,
                        'avg': 20,
                        'median': 20
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            mock_plt.savefig.side_effect = PermissionError('Permission denied')
            
            generator = ChartGenerator(config, analysis_result)
            
            # 娴嬭瘯浼氭姏鍑哄紓甯?            with pytest.raises(PermissionError):
                generator.generate_charts()


class TestChartGeneratorResourceManagement:
    """璧勬簮绠＄悊娴嬭瘯"""
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_plot_line_resource_cleanup(self, mock_plt):
        """娴嬭瘯鎶樼嚎鍥捐祫婧愭竻鐞?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30],
                        'unit': '%',
                        'min': 10,
                        'max': 30,
                        'avg': 20,
                        'median': 20
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            generator.generate_charts()
            
            # 楠岃瘉plt.close琚�璋冪�?            assert mock_plt.close.call_count == 2
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_plot_bar_resource_cleanup(self, mock_plt):
        """娴嬭瘯鏌辩姸鍥捐祫婧愭竻鐞?""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'memory': {
                        'data_points': [100, 200, 300],
                        'unit': 'MB',
                        'min': 100,
                        'max': 300,
                        'avg': 200,
                        'median': 200
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            generator.generate_charts()
            
            # 楠岃瘉plt.close琚�璋冪�?            assert mock_plt.close.call_count == 2


class TestChartGeneratorConcurrency:
    """骞跺彂娴嬭瘯"""
    
    @patch('android_perf_test.analyzer.chart_generator.plt')
    def test_multiple_generate_calls(self, mock_plt):
        """娴嬭瘯澶氭�¤皟鐢ㄧ敓鎴愬浘琛�"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = {
                'global': {
                    'output_dir': tmp_dir
                }
            }
            analysis_result = {
                'metrics': {
                    'cpu': {
                        'data_points': [10, 20, 30],
                        'unit': '%',
                        'min': 10,
                        'max': 30,
                        'avg': 20,
                        'median': 20
                    }
                }
            }
            
            mock_plt.figure.return_value = MagicMock()
            
            generator = ChartGenerator(config, analysis_result)
            
            # 澶氭�¤皟鐢�
            chart_paths1 = generator.generate_charts()
            chart_paths2 = generator.generate_charts()
            chart_paths3 = generator.generate_charts()
            
            assert chart_paths1 == chart_paths2 == chart_paths3
            assert mock_plt.figure.call_count == 6  # 姣忔��2涓�鍥捐〃锛屽�?娆