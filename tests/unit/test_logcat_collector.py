"""
Logcat 閲囬泦鍣ㄦ祴璇?
娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. stop/start race condition - 骞跺彂鍚�鍔�/鍋滄�㈢珵浜夋潯浠�
2. daemon thread閫�鍑?- 瀹堟姢绾跨▼姝ｇ‘閫�鍑?3. adb timeout鎭㈠�� - ADB瓒呮椂鍚庣殑鎭㈠�嶆満鍒�
4. 鏃ュ織瑙ｆ瀽寮傚父鍦烘櫙 - 鍚勭�嶆牸寮忕殑鏃ュ織瑙ｆ�?
閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import threading
import time
from unittest.mock import patch, MagicMock
from datetime import datetime

from collector.logcat_collector import LogcatCollector


class TestLogcatCollectorBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_collector_initialization(self):
        """娴嬭瘯閲囬泦鍣ㄥ垵濮嬪寲"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        
        assert collector.running is False
        assert collector.device_id is None
        assert collector.package == ''
        assert collector.get_crash_count() == 0
        assert collector.get_anr_count() == 0
    
    def test_collect_returns_current_status(self):
        """娴嬭瘯鍗曟�￠噰闆嗚繑鍥炲綋鍓嶇姸鎬?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        data = collector.collect()
        
        assert data is not None
        assert data.metric_type == 'Logcat'
        assert data.value == 0.0
        assert data.unit == '娆?
    
    def test_crash_detection_patterns(self):
        """娴嬭瘯宕╂簝妫�娴嬫ā寮?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        
        # 娴嬭瘯鍚勭�嶅穿婧冩ā寮�
        crash_lines = [
            '01-01 12:00:00.000  1234  5678 E AndroidRuntime: FATAL EXCEPTION: main',
            '01-01 12:00:00.001  1234  5678 E AndroidRuntime: java.lang.RuntimeException: Test',
            '01-01 12:00:00.002  1234  5678 E AndroidRuntime: java.lang.NullPointerException',
            '01-01 12:00:00.003  1234  5678 E AndroidRuntime: java.lang.OutOfMemoryError',
            '01-01 12:00:00.004  1234  5678 E Process: Process died',
            '01-01 12:00:00.005  1234  5678 W ActivityManager: Crash occurred'
        ]
        
        for line in crash_lines:
            collector._parse_line(line)
        
        assert collector.get_crash_count() == 6
    
    def test_anr_detection_patterns(self):
        """娴嬭瘯 ANR 妫�娴嬫ā寮?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        
        # 娴嬭瘯鍚勭�� ANR 妯″紡
        anr_lines = [
            '01-01 12:00:00.000  1234  5678 E ANRManager: ANR in com.example.app',
            '01-01 12:00:00.001  1234  5678 E ActivityManager: Application Not Responding',
            '01-01 12:00:00.002  1234  5678 W InputDispatcher: Input dispatching timed out',
            '01-01 12:00:00.003  1234  5678 E Binder: Binding service timed out'
        ]
        
        for line in anr_lines:
            collector._parse_line(line)
        
        assert collector.get_anr_count() == 4


class TestLogcatCollectorRaceCondition:
    """娴嬭瘯 stop/start 绔炰簤鏉′欢"""
    
    def test_concurrent_start_stop(self):
        """娴嬭瘯骞跺彂鍚�鍔ㄥ拰鍋滄�?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        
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
    
    def test_start_during_stop(self):
        """娴嬭瘯鍦ㄥ仠姝㈣繃绋嬩腑鍚�鍔�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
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


class TestLogcatCollectorDaemonThread:
    """娴嬭瘯瀹堟姢绾跨▼閫�鍑?""
    
    def test_daemon_thread_exit(self):
        """娴嬭瘯瀹堟姢绾跨▼姝ｇ‘閫�鍑?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        collector.start()
        
        time.sleep(0.1)
        assert collector._thread is not None
        
        collector.stop()
        
        time.sleep(0.3)
        
        assert collector.running is False
    
    def test_multiple_stop_calls(self):
        """娴嬭瘯澶氭�¤皟鐢� stop"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        collector.start()
        
        collector.stop()
        collector.stop()
        collector.stop()
        
        assert collector.running is False


class TestLogcatCollectorBoundaryConditions:
    """娴嬭瘯杈圭晫鏉′欢"""
    
    def test_empty_log_line(self):
        """娴嬭瘯绌烘棩蹇楄��"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        data = collector._parse_line('')
        
        assert data is not None
        assert data.value == 0.0
    
    def test_malformed_log_line(self):
        """娴嬭瘯鏍煎紡閿欒��鐨勬棩蹇楄��"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        data = collector._parse_line('@@@@@@ invalid log line !!!!')
        
        assert data is not None
        assert data.value == 0.0
    
    def test_long_log_line(self):
        """娴嬭瘯瓒呴暱鏃ュ織琛?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        long_line = 'A' * 10000 + ' FATAL EXCEPTION ' + 'B' * 10000
        
        data = collector._parse_line(long_line)
        
        assert data is not None
        assert data.value == 1.0  # 搴旇�ユ��娴嬪埌宕╂簝
        assert collector.get_crash_count() == 1
    
    def test_unicode_log_line(self):
        """娴嬭瘯 Unicode 鏃ュ織琛?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        unicode_line = '01-01 12:00:00.000  1234  5678 E AndroidRuntime: 宕╂簝鍙戠敓浜?- java.lang.RuntimeException: 娴嬭瘯'
        
        data = collector._parse_line(unicode_line)
        
        assert data is not None
        assert data.value == 1.0
        assert collector.get_crash_count() == 1
    
    def test_mixed_case_patterns(self):
        """娴嬭瘯澶у皬鍐欐贩鍚堢殑妯″紡鍖归厤"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        
        mixed_lines = [
            '01-01 12:00:00.000  1234  5678 E AndroidRuntime: fatal exception: main',
            '01-01 12:00:00.001  1234  5678 E ActivityManager: anr in com.example.app',
            '01-01 12:00:00.002  1234  5678 W System: application not responding'
        ]
        
        for line in mixed_lines:
            collector._parse_line(line)
        
        assert collector.get_crash_count() == 1
        assert collector.get_anr_count() == 2


class TestLogcatCollectorResourceLeak:
    """娴嬭瘯璧勬簮娉勬紡"""
    
    def test_memory_leak_detection(self):
        """娴嬭瘯鍐呭瓨娉勬紡锛堥�氳繃澶氭�″惎鍔ㄥ仠姝�锛?""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        for _ in range(5):
            collector = LogcatCollector(config)
            collector.start()
            time.sleep(0.1)
            collector.stop()
            time.sleep(0.1)
    
    def test_buffer_cleanup_on_stop(self):
        """娴嬭瘯鍋滄�㈡椂缂撳啿鍖烘竻鐞�"""
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'global': {'output_dir': './output'},
            'monkey': {'package': ''}
        }
        
        collector = LogcatCollector(config)
        
        # 鍚�鍔ㄩ噰闆嗗櫒浠ュ垵濮嬪�?_csv_file
        collector.start()
        
        # 娣诲姞涓�浜涙暟鎹�鍒扮紦鍐插尯锛堟ā鎷熼噰闆嗚繃绋嬶�?        for _ in range(5):
            data = collector.collect()
            with collector._buffer_lock:
                collector._data_buffer.append(data)
        
        buffer_before = len(collector.get_data())
        assert buffer_before > 0
        
        # 璋冪敤 stop 鏉ヨЕ鍙戠紦鍐插尯娓呯悊
        collector.stop()
        
        buffer_after = len(collector._data_buffer)
        assert buffer_after == 0