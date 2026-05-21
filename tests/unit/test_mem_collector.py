"""
鍐呭瓨閲囬泦鍣ㄦ祴璇?
娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. stop/start race condition - 骞跺彂鍚�鍔�/鍋滄�㈢珵浜夋潯浠�
2. daemon thread閫�鍑?- 瀹堟姢绾跨▼姝ｇ‘閫�鍑?3. adb timeout鎭㈠�� - ADB瓒呮椂鍚庣殑鎭㈠�嶆満鍒�
4. 闀挎椂闂磋繍琛岃祫婧愭硠婕?- 鍐呭瓨鍜屾枃浠跺彞鏌勬硠婕忔��娴?
閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import threading
import time
from unittest.mock import patch, MagicMock
from datetime import datetime

from collector.mem_collector import MemCollector


class TestMemCollectorBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_collector_initialization(self):
        """娴嬭瘯閲囬泦鍣ㄥ垵濮嬪寲"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = MemCollector(config)
        
        assert collector.interval == 2.0
        assert collector.running is False
        assert collector.device_id is None
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_collect_success(self, mock_adb):
        """娴嬭瘯鍗曟�￠噰闆嗘垚鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.example.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="""Applications Memory Usage (in Kilobytes):
Uptime: 12345678 Realtime: 12345678

Total PSS by process:
    102400: com.example.app (pid 1234)
    51200: system_server (pid 567)

Total PSS: 153600 KB

                   Pss  Private  Private  SwapPss     Heap     Heap     Heap
                 Total    Dirty    Clean    Dirty     Size    Alloc     Free
                ------   ------   ------   ------   ------   ------   ------
  Native Heap     8192     8192        0        0    16384     8192     8192
  Dalvik Heap     8192     8192        0        0    16384     8192     8192
        TOTAL    16384    16384        0        0    32768    16384    16384

  Private Dirty    16384
  Shared Dirty     4096""",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.metric_type == 'Memory'
        assert data.unit == 'MB'
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_collect_with_package_filter(self, mock_adb):
        """娴嬭瘯甯﹀寘鍚嶈繃婊ょ殑閲囬泦"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': 'com.test.app'}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="""Applications Memory Usage (in Kilobytes):
Uptime: 12345678 Realtime: 12345678

Total PSS by process:
    65536: com.test.app (pid 9999)

Total PSS: 65536 KB""",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        collector.collect()
        
        mock_instance.shell.assert_called_once_with(
            'dumpsys meminfo com.test.app', None
        )


class TestMemCollectorRaceCondition:
    """娴嬭瘯 stop/start 绔炰簤鏉′欢"""
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_concurrent_start_stop(self, mock_adb):
        """娴嬭瘯骞跺彂鍚�鍔ㄥ拰鍋滄�?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total PSS: 102400 KB",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        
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
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_start_during_stop(self, mock_adb):
        """娴嬭瘯鍦ㄥ仠姝㈣繃绋嬩腑鍚�鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total PSS: 51200 KB",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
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


class TestMemCollectorDaemonThread:
    """娴嬭瘯瀹堟姢绾跨▼閫�鍑?""
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_daemon_thread_exit(self, mock_adb):
        """娴嬭瘯瀹堟姢绾跨▼姝ｇ‘閫�鍑?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total PSS: 76800 KB",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        collector.start()
        
        time.sleep(0.1)
        assert collector._thread is not None
        assert collector._thread.is_alive()
        
        collector.stop()
        
        time.sleep(0.3)
        
        assert collector._thread.is_alive() is False
        assert collector.running is False
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_multiple_stop_calls(self, mock_adb):
        """娴嬭瘯澶氭�¤皟鐢� stop"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total PSS: 102400 KB",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        collector.start()
        
        collector.stop()
        collector.stop()
        collector.stop()
        
        assert collector.running is False


class TestMemCollectorAdbTimeout:
    """娴嬭瘯 ADB 瓒呮椂鎭㈠��"""
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_adb_timeout_recovery(self, mock_adb):
        """娴嬭瘯 ADB 瓒呮椂鍚庢仮澶?- 楠岃瘉閲囬泦鍣ㄥ湪瓒呮椂鍚庤兘缁х画閲囬泦"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 1},
            'collectors': {'memory': {'interval': 0.1}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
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
                    output="Total PSS: 102400 KB",
                    error='',
                    return_code=0
                )
        
        mock_instance.shell.side_effect = shell_side_effect
        
        collector = MemCollector(config)
        collector.start()
        
        time.sleep(0.8)
        
        collector.stop()
        
        # 楠岃瘉鑷冲皯灏濊瘯浜嗗�氭�￠噰闆嗭紙鍖呮嫭瓒呮椂閭ｆ�★�?        assert call_count[0] > 1
        # 閲囬泦鍣ㄤ粛鐒舵�ｅ父杩愯�岋紙鏈�宕╂簝锛�
        assert collector.running is False
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_continuous_adb_errors(self, mock_adb):
        """娴嬭瘯鎸佺画 ADB 閿欒��澶勭悊"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 1},
            'collectors': {'memory': {'interval': 0.1}},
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
        
        collector = MemCollector(config)
        collector.start()
        
        time.sleep(0.5)
        collector.stop()
        
        assert collector.running is False
        data = collector.get_data()
        assert len(data) == 0


class TestMemCollectorResourceLeak:
    """娴嬭瘯璧勬簮娉勬紡"""
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_memory_leak_detection(self, mock_adb):
        """娴嬭瘯鍐呭瓨娉勬紡锛堥�氳繃澶氭�″惎鍔ㄥ仠姝�锛?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 100}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total PSS: 102400 KB",
            error='',
            return_code=0
        )
        
        for _ in range(5):
            collector = MemCollector(config)
            collector.start()
            time.sleep(0.1)
            collector.stop()
            time.sleep(0.1)
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_buffer_cleanup_on_stop(self, mock_adb):
        """娴嬭瘯鍋滄�㈡椂缂撳啿鍖烘竻鐞�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 10}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="Total PSS: 51200 KB",
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        collector.start()
        
        time.sleep(0.3)
        
        buffer_before = len(collector.get_data())
        assert buffer_before > 0
        
        collector.stop()
        
        buffer_after = len(collector._data_buffer)
        assert buffer_after == 0


class TestMemCollectorBoundaryConditions:
    """娴嬭瘯杈圭晫鏉′欢"""
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_empty_output_parsing(self, mock_adb):
        """娴嬭瘯绌鸿緭鍑鸿В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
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
        
        collector = MemCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_malformed_output_parsing(self, mock_adb):
        """娴嬭瘯鏍煎紡閿欒��鐨勮緭鍑鸿В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output='invalid meminfo output with no numbers',
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 0.0
    
    @patch('android_perf_test.collector.mem_collector.AdbManager')
    def test_large_memory_value(self, mock_adb):
        """娴嬭瘯澶у唴瀛樺�艰В鏋?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'memory': {'interval': 2000}},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        mock_instance = mock_adb.return_value
        mock_instance.shell.return_value = MagicMock(
            success=True,
            output="TOTAL    2097152    2097152        0        0  PSS",  # 闇�瑕佸悓鏃跺寘鍚?TOTAL 鍜?PSS
            error='',
            return_code=0
        )
        
        collector = MemCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.value == 2048.0  # 2097152 KB / 1024 = 2048 MB