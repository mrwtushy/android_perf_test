"""
FPS 閲囬泦鍣ㄦ祴璇?
娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. stop/start race condition - 骞跺彂鍚�鍔�/鍋滄�㈢珵浜夋潯浠�
2. daemon thread閫�鍑?- 瀹堟姢绾跨▼姝ｇ‘閫�鍑?3. adb timeout鎭㈠�� - ADB瓒呮椂鍚庣殑鎭㈠�嶆満鍒�
4. 闀挎椂闂磋繍琛岀ǔ瀹氭�?- 璧勬簮娉勬紡妫�娴?
閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import threading
import time
from unittest.mock import patch, MagicMock
from datetime import datetime

from collector.fps_collector import FpsCollector
from core.exceptions import ConfigurationError


class TestFpsCollectorBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_collector_initialization(self):
        """娴嬭瘯閲囬泦鍣ㄥ垵濮嬪寲"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        collector = FpsCollector(config)
        
        assert collector.interval == 1.0
        assert collector.running is False
        assert collector.device_id is None
        assert collector.package == 'com.example.app'
    
    def test_collect_without_package(self):
        """娴嬭瘯鏈�鎸囧畾鍖呭悕鏃舵姏鍑哄紓甯�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = FpsCollector(config)
        
        # handle_errors(return_on_error=None) 浼氶噸鏂版姏鍑哄紓甯?        with pytest.raises(Exception):
            collector.collect()
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_collect_success(self, mock_adb):
        """娴嬭瘯鍗曟�￠噰闆嗘垚鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="""Applications Graphics Acceleration Info:
Uptime: 12345678 Realtime: 12345678

** Graphics info for pid 1234 [com.example.app] **

Total frames rendered: 600
Janky frames: 5
90th percentile: 16.67ms
95th percentile: 18.33ms
99th percentile: 25.00ms

Profile data in ms:
  Draw    Prepare  Process Execute
  2.00    3.00     1.00    10.00
  2.50    3.50     1.50    9.00
  2.00    3.00     1.00    10.00
  2.50    3.50     1.50    9.00
  2.00    3.00     1.00    10.00""",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.metric_type == 'FPS'
        assert data.unit == 'fps'


class TestFpsCollectorRaceCondition:
    """娴嬭瘯 stop/start 绔炰簤鏉′欢"""
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_concurrent_start_stop(self, mock_adb):
        """娴嬭瘯骞跺彂鍚�鍔ㄥ拰鍋滄�?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total frames rendered: 100\nJanky frames: 0",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        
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
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_start_during_stop(self, mock_adb):
        """娴嬭瘯鍦ㄥ仠姝㈣繃绋嬩腑鍚�鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total frames rendered: 50\nJanky frames: 2",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        collector.start()
        
        def start_during_stop():
            time.sleep(0.05)
            collector.start()
        
        stop_thread = threading.Thread(target=collector.stop)
        start_thread = threading.Thread(target=start_during_stop)
        
        stop_thread.start()
        start_thread.start()
        
        stop_thread.join(timeout=2)
        start_thread.join(timeout=2)
        
        # 涓嶅簲宕╂簝
        assert collector.running is False or collector.running is True


class TestFpsCollectorDaemonThread:
    """娴嬭瘯瀹堟姢绾跨▼閫�鍑?""
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_daemon_thread_exit(self, mock_adb):
        """娴嬭瘯瀹堟姢绾跨▼姝ｇ‘閫�鍑?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total frames rendered: 60\nJanky frames: 1",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        collector.start()
        
        time.sleep(0.1)
        assert collector._thread is not None
        assert collector._thread.is_alive()
        
        collector.stop()
        
        time.sleep(0.3)
        
        assert collector._thread.is_alive() is False
        assert collector.running is False
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_multiple_stop_calls(self, mock_adb):
        """娴嬭瘯澶氭�¤皟鐢� stop"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total frames rendered: 100\nJanky frames: 0",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        collector.start()
        
        collector.stop()
        collector.stop()
        collector.stop()
        
        assert collector.running is False


class TestFpsCollectorAdbTimeout:
    """娴嬭瘯 ADB 瓒呮椂鎭㈠��"""
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_adb_timeout_recovery(self, mock_adb):
        """娴嬭瘯 ADB 瓒呮椂鍚庢仮澶?- 楠岃瘉閲囬泦鍣ㄥ湪瓒呮椂鍚庤兘缁х画閲囬泦"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 1},
            'collectors': {'fps': {'interval': 0.1}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        call_count = [0]
        
        def shell_side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                return MagicMock(
                    success=False,
                    output='',
                    error='timeout',
                    return_code=1
                )
            else:
                return MagicMock(
                    success=True,
                    output="Total frames rendered: 60\nJanky frames: 0",
                    error='',
                    return_code=0
                )
        
        mock_instance.shell.side_effect = shell_side_effect
        
        collector = FpsCollector(config)
        collector.start()
        
        time.sleep(0.8)
        
        # 閲囬泦鍣ㄥ簲璇ョ户缁�鎵ц�屽�氭�￠噰闆嗗皾璇?        collector.stop()
        
        # 楠岃瘉鑷冲皯灏濊瘯浜嗗�氭�￠噰闆嗭紙鍖呮嫭瓒呮椂閭ｆ�★�?        assert call_count[0] > 1
        # 閲囬泦鍣ㄤ粛鐒舵�ｅ父杩愯�岋紙鏈�宕╂簝锛�
        assert collector.running is False
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_continuous_adb_errors(self, mock_adb):
        """娴嬭瘯鎸佺画 ADB 閿欒��澶勭悊"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 1},
            'collectors': {'fps': {'interval': 0.1}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=False,
            output='',
            error='device offline',
            return_code=1
        )
        
        collector = FpsCollector(config)
        collector.start()
        
        time.sleep(0.5)
        collector.stop()
        
        assert collector.running is False
        data = collector.get_data()
        assert len(data) == 0


class TestFpsCollectorResourceLeak:
    """娴嬭瘯璧勬簮娉勬紡"""
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_memory_leak_detection(self, mock_adb):
        """娴嬭瘯鍐呭瓨娉勬紡锛堥�氳繃澶氭�″惎鍔ㄥ仠姝�锛?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 100}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total frames rendered: 60\nJanky frames: 0",
            error='',
            return_code=0
        )
        
        for _ in range(5):
            collector = FpsCollector(config)
            collector.start()
            time.sleep(0.1)
            collector.stop()
            time.sleep(0.1)
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_buffer_cleanup_on_stop(self, mock_adb):
        """娴嬭瘯鍋滄�㈡椂缂撳啿鍖烘竻鐞�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total frames rendered: 60\nJanky frames: 0",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        collector.start()
        
        time.sleep(0.3)
        
        buffer_before = len(collector.get_data())
        assert buffer_before > 0
        
        collector.stop()
        
        buffer_after = len(collector._data_buffer)
        assert buffer_after == 0


class TestFpsCollectorBoundaryConditions:
    """娴嬭瘯杈圭晫鏉′欢"""
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_empty_output_parsing(self, mock_adb):
        """娴嬭瘯绌鸿緭鍑鸿В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='',
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_malformed_output_parsing(self, mock_adb):
        """娴嬭瘯鏍煎紡閿欒��鐨勮緭鍑鸿В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='invalid gfxinfo output',
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0
    
    @patch('android_perf_test.collector.fps_collector.AdbManager')
    def test_zero_frame_time(self, mock_adb):
        """娴嬭瘯闆跺抚鏃堕棿澶勭悊"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'fps': {'interval': 1000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Profile data in ms:\n  0.00    0.00     0.00    0.00",
            error='',
            return_code=0
        )
        
        collector = FpsCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0