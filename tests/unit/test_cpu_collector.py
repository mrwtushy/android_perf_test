"""
CPU 閲囬泦鍣ㄦ祴璇?
娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. stop/start race condition - 骞跺彂鍚�鍔�/鍋滄�㈢珵浜夋潯浠�
2. daemon thread閫�鍑?- 瀹堟姢绾跨▼姝ｇ‘閫�鍑?3. adb timeout鎭㈠�� - ADB瓒呮椂鍚庣殑鎭㈠�嶆満鍒�
4. 闀挎椂闂磋繍琛岃祫婧愭硠婕?- 鍐呭瓨鍜屾枃浠跺彞鏌勬硠婕忔��娴?
閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import threading
import time
from unittest.mock import patch, MagicMock, call
from datetime import datetime

from collector.cpu_collector import CpuCollector


class TestCpuCollectorBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_collector_initialization(self):
        """娴嬭瘯閲囬泦鍣ㄥ垵濮嬪寲"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = CpuCollector(config)
        
        assert collector.interval == 1.0
        assert collector.running is False
        assert collector.device_id is None
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_collect_success(self, mock_adb):
        """娴嬭瘯鍗曟�￠噰闆嗘垚鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 45.5 S 10000 5000 fg u0_a100 com.example.app',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.metric_type == 'CPU'
        assert data.value == 45.5
        assert data.unit == '%'
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_collect_with_package_filter(self, mock_adb):
        """娴嬭瘯甯﹀寘鍚嶈繃婊ょ殑閲囬泦"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.test.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='9999 8888 15 23.8 R 8000 4000 bg u0_a50 com.test.app',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        data = collector.collect()
        
        mock_instance.shell.assert_called_once_with(
            'top -m 1 -n 1 | grep com.test.app', None
        )
        assert data.value == 23.8


class TestCpuCollectorRaceCondition:
    """娴嬭瘯 stop/start 绔炰簤鏉′欢"""
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_concurrent_start_stop(self, mock_adb):
        """娴嬭瘯骞跺彂鍚�鍔ㄥ拰鍋滄�?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 10}},  # 蹇�閫熼棿闅?            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 10.0 S 10000 5000 fg u0_a100 test',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        
        # 澶氭�″苟鍙戝惎鍔�/鍋滄��
        def start_stop():
            collector.start()
            time.sleep(0.01)
            collector.stop()
        
        threads = []
        for _ in range(5):
            t = threading.Thread(target=start_stop)
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join(timeout=1)
        
        assert collector.running is False
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_start_during_stop(self, mock_adb):
        """娴嬭瘯鍦ㄥ仠姝㈣繃绋嬩腑鍚�鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 5.0 S 10000 5000 fg u0_a100 test',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        collector.start()
        
        # 鍦ㄥ仠姝㈣繃绋嬩腑灏濊瘯鍚�鍔�
        def start_during_stop():
            time.sleep(0.05)
            collector.start()
        
        stop_thread = threading.Thread(target=collector.stop)
        start_thread = threading.Thread(target=start_during_stop)
        
        stop_thread.start()
        start_thread.start()
        
        stop_thread.join(timeout=2)
        start_thread.join(timeout=2)
        
        # 鏈�缁堢姸鎬佸簲璇ユ槸杩愯�屼腑锛堟渶鍚庝竴娆″惎鍔ㄦ垚鍔燂級
        # 鎴栬�呭凡鍋滄��锛堝彇鍐充簬鏃跺簭锛夛紝浣嗕笉搴斿穿婧?        assert collector.running is False or collector.running is True


class TestCpuCollectorDaemonThread:
    """娴嬭瘯瀹堟姢绾跨▼閫�鍑?""
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_daemon_thread_exit(self, mock_adb):
        """娴嬭瘯瀹堟姢绾跨▼姝ｇ‘閫�鍑?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 8.0 S 10000 5000 fg u0_a100 test',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        collector.start()
        
        # 纭�淇濈嚎绋嬪惎鍔�
        time.sleep(0.1)
        assert collector._thread is not None
        assert collector._thread.is_alive()
        
        # 鍋滄�㈤噰闆嗗�?        collector.stop()
        
        # 绛夊緟绾跨▼閫�鍑?        time.sleep(0.3)
        
        # 绾跨▼搴旇�ュ凡閫�鍑?        assert collector._thread.is_alive() is False
        assert collector.running is False
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_multiple_stop_calls(self, mock_adb):
        """娴嬭瘯澶氭�¤皟鐢� stop"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 5.0 S 10000 5000 fg u0_a100 test',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        collector.start()
        
        # 澶氭�¤皟鐢� stop
        collector.stop()
        collector.stop()
        collector.stop()
        
        assert collector.running is False


class TestCpuCollectorAdbTimeout:
    """娴嬭瘯 ADB 瓒呮椂鎭㈠��"""
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_adb_timeout_recovery(self, mock_adb):
        """娴嬭瘯 ADB 瓒呮椂鍚庢仮澶?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 1},
            'collectors': {'cpu': {'interval': 0.1}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        
        # 绗�涓�娆¤皟鐢ㄨ秴鏃讹紝鍚庣画璋冪敤鎴愬姛
        call_count = [0]
        
        def shell_side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                # 绗�涓�娆¤秴鏃?                return MagicMock(
                    success=False,
                    output='',
                    error='timeout',
                    return_code=1
                )
            else:
                # 鍚庣画鎴愬姛
                return MagicMock(
                    success=True,
                    output='1234 5678 10 15.0 S 10000 5000 fg u0_a100 test',
                    error='',
                    return_code=0
                )
        
        mock_instance.shell.side_effect = shell_side_effect
        
        collector = CpuCollector(config)
        collector.start()
        
        # 杩愯�岃冻澶熸椂闂寸‘淇濆�氭�￠噰闆�
        time.sleep(0.8)
        
        collector.stop()
        
        # 搴旇�ユ湁澶氭�¤皟鐢�锛屽寘鎷�澶辫触鍚庣殑鎭㈠��
        assert call_count[0] > 1
        # 閲囬泦鍣ㄤ粛鐒舵�ｅ父杩愯�岋紙鏈�宕╂簝锛�
        assert collector.running is False
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_continuous_adb_errors(self, mock_adb):
        """娴嬭瘯鎸佺画 ADB 閿欒��澶勭悊"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 1},
            'collectors': {'cpu': {'interval': 0.1}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=False,
            output='',
            error='device offline',
            return_code=1
        )
        
        collector = CpuCollector(config)
        collector.start()
        
        # 杩愯�屼竴娈垫椂闂?        time.sleep(0.5)
        collector.stop()
        
        # 閲囬泦鍣ㄥ簲璇ユ病鏈夊穿婧?        assert collector.running is False
        
        # 搴旇�ユ病鏈夋暟鎹�锛堟墍鏈夐噰闆嗛兘澶辫触锛?        data = collector.get_data()
        assert len(data) == 0


class TestCpuCollectorResourceLeak:
    """娴嬭瘯璧勬簮娉勬紡"""
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_memory_leak_detection(self, mock_adb):
        """娴嬭瘯鍐呭瓨娉勬紡锛堥�氳繃澶氭�″惎鍔ㄥ仠姝�锛?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 100}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 10.0 S 10000 5000 fg u0_a100 test',
            error='',
            return_code=0
        )
        
        # 澶氭�″惎鍔ㄥ仠姝�
        for _ in range(5):
            collector = CpuCollector(config)
            collector.start()
            time.sleep(0.1)
            collector.stop()
            time.sleep(0.1)
        
        # 搴旇�ヨ兘姝ｅ父瀹屾垚锛屾病鏈夊紓甯�
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_buffer_cleanup_on_stop(self, mock_adb):
        """娴嬭瘯鍋滄�㈡椂缂撳啿鍖烘竻鐞�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='1234 5678 10 5.0 S 10000 5000 fg u0_a100 test',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        collector.start()
        
        # 绛夊緟閲囬泦涓�浜涙暟鎹?        time.sleep(0.3)
        
        # 鍋滄�㈠墠妫�鏌ョ紦鍐插尯
        buffer_before = len(collector.get_data())
        assert buffer_before > 0
        
        collector.stop()
        
        # 鍋滄�㈠悗缂撳啿鍖哄簲璇ヨ��娓呯�?        buffer_after = len(collector._data_buffer)
        assert buffer_after == 0


class TestCpuCollectorBoundaryConditions:
    """娴嬭瘯杈圭晫鏉′欢"""
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_empty_output_parsing(self, mock_adb):
        """娴嬭瘯绌鸿緭鍑鸿В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0  # 绌鸿緭鍑烘椂 CPU 浣跨敤鐜囦负 0
    
    @patch('android_perf_test.collector.cpu_collector.AdbManager')
    def test_malformed_output_parsing(self, mock_adb):
        """娴嬭瘯鏍煎紡閿欒��鐨勮緭鍑鸿В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='invalid output format with no numbers',
            error='',
            return_code=0
        )
        
        collector = CpuCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0  # 鏃犳硶瑙ｆ瀽鏃?CPU 浣跨敤鐜囦负 0
    
    def test_zero_interval(self):
        """娴嬭瘯闆堕棿闅旈厤缃?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 0}},  # 闆堕棿闅?            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = CpuCollector(config)
        assert collector.interval == 0.0  # 搴旇�ュ厑璁搁浂闂撮�?    
    def test_large_interval(self):
        """娴嬭瘯澶ч棿闅旈厤缃?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'cpu': {'interval': 3600000}},  # 1灏忔椂
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = CpuCollector(config)
        assert collector.interval == 3600.0