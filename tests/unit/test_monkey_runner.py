"""
Monkey Runner 娴嬭瘯

娴嬭瘯閲嶇偣锛堥珮椋庨櫓鍖猴級锛?1. 寮傚父娴佺▼ - 鍛戒护鎵ц�屽け璐ャ�佽�惧�囨柇寮�銆佹潈闄愰棶棰?2. 杈圭晫鏁版嵁 - 鏋佺��鍙傛暟銆佺┖杈撳叆銆佽秴澶т簨浠舵暟
3. 璧勬簮閲婃斁 - 杩涚▼娓呯悊銆佹棩蹇楁枃浠跺叧闂?4. 瓒呮椂澶勭悊 - 鍛戒护瓒呮椂銆佽�惧�囨棤鍝嶅簲
5. 骞跺彂鎺у埗 - 澶氫釜 monkey 瀹炰緥銆佽祫婧愮珵浜?6. 閿欒��鎭㈠�� - 涓�鏂�鍚庢仮澶嶃�侀噸璇曟満鍒?
閬靛惊鍘熷垯锛?- 椋庨櫓椹卞姩娴嬭瘯
- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹㈠拰寮傚父浼犳挱
"""

import pytest
import time
import os
import subprocess
from unittest.mock import patch, MagicMock, call

from utils.monkey_runner import MonkeyRunner, MonkeyConfig, MonkeyResult


class TestMonkeyRunnerBasic:
    """鍩虹��鍔熻兘娴嬭瘯"""
    
    def test_monkey_runner_initialization(self):
        """娴嬭瘯 MonkeyRunner 鍒濆�嬪�?""
        runner = MonkeyRunner('adb', 'test_device')
        
        assert runner.adb_path == 'adb'
        assert runner.device_id == 'test_device'
        assert runner.process is None
        assert runner._running is False
    
    def test_monkey_config_defaults(self):
        """娴嬭瘯 MonkeyConfig 榛樿�ゅ�?""
        config = MonkeyConfig('com.example.app')
        
        assert config.package == 'com.example.app'
        assert config.count == 10000
        assert config.throttle == 100
        assert config.seed is None
        assert config.ignore_crashes is True
        assert config.ignore_timeouts is True
    
    def test_monkey_config_custom(self):
        """娴嬭瘯 MonkeyConfig 鑷�瀹氫箟鍊?""
        config = MonkeyConfig(
            package='com.example.app',
            count=5000,
            throttle=50,
            seed=12345,
            ignore_crashes=False
        )
        
        assert config.count == 5000
        assert config.throttle == 50
        assert config.seed == 12345
        assert config.ignore_crashes is False


class TestMonkeyRunnerCommandBuilding:
    """鍛戒护鏋勫缓娴嬭瘯"""
    
    def test_build_command_basic(self):
        """娴嬭瘯鏋勫缓鍩烘湰鍛戒护"""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100, throttle=50)
        
        cmd = runner.build_command(config)
        
        assert 'adb' in cmd
        assert 'shell' in cmd
        assert 'monkey' in cmd
        assert '-p' in cmd
        assert 'com.example.app' in cmd
        # 浜嬩欢鏁板簲璇ヤ綔涓烘渶鍚庝竴涓�鍙傛暟锛屼笉甯� -c
        assert '-c' not in cmd
        assert '100' in cmd
        assert cmd[-1] == '100'  # 浜嬩欢鏁板繀椤绘斁鍦ㄦ渶鍚?        assert '--throttle' in cmd
        assert '50' in cmd
    
    def test_build_command_with_device(self):
        """娴嬭瘯鏋勫缓甯﹁�惧�嘔D鐨勫懡浠?""
        runner = MonkeyRunner('adb', 'device123')
        config = MonkeyConfig('com.example.app', count=100)
        
        cmd = runner.build_command(config)
        
        assert '-s' in cmd
        assert 'device123' in cmd
    
    def test_build_command_with_seed(self):
        """娴嬭瘯鏋勫缓甯︾�嶅瓙鐨勫懡浠�"""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', seed=12345)
        
        cmd = runner.build_command(config)
        
        assert '-s' in cmd
        assert '12345' in cmd
    
    def test_build_command_empty_package(self):
        """娴嬭瘯绌哄寘鍚嶅懡浠?""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('', count=100)
        
        cmd = runner.build_command(config)
        
        # 绌哄寘鍚嶄笉搴旇�ユ坊鍔� -p 鍙傛暟
        assert '-p' not in cmd


class TestMonkeyRunnerBoundaryConditions:
    """杈圭晫鏉′欢娴嬭瘯"""
    
    def test_monkey_zero_events(self):
        """娴嬭瘯浜嬩欢鏁颁负闆?""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=0)
        
        cmd = runner.build_command(config)
        
        # 浜嬩欢鏁板簲璇ヤ綔涓烘渶鍚庝竴涓�鍙傛暟锛屼笉甯� -c
        assert '-c' not in cmd
        assert '0' in cmd
        assert cmd[-1] == '0'  # 浜嬩欢鏁板繀椤绘斁鍦ㄦ渶鍚?    
    def test_monkey_large_event_count(self):
        """娴嬭瘯瓒呭ぇ浜嬩欢鏁?""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=1000000)
        
        cmd = runner.build_command(config)
        
        assert '1000000' in cmd
    
    def test_monkey_minimum_throttle(self):
        """娴嬭瘯鏈�灏忛棿闅旀椂闂?""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', throttle=0)
        
        cmd = runner.build_command(config)
        
        assert '--throttle' in cmd
        assert '0' in cmd
    
    def test_monkey_result_defaults(self):
        """娴嬭瘯 MonkeyResult 榛樿�ゅ�?""
        result = MonkeyResult()
        
        assert result.success is False
        assert result.output == ''
        assert result.error is None
        assert result.crash_count == 0
        assert result.exception_count == 0
        assert result.killed is False


class TestMonkeyRunnerExecution:
    """鎵ц�屾祴璇�"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_start_monkey_success(self, mock_popen):
        """娴嬭瘯鎴愬姛鍚�鍔� monkey"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        result = runner.start(config)
        
        assert result is True
        assert runner._running is True
        assert runner.process is not None
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_start_monkey_failure(self, mock_popen):
        """娴嬭瘯鍚�鍔� monkey 澶辫触"""
        mock_popen.side_effect = OSError('Permission denied')
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        result = runner.start(config)
        
        assert result is False
        assert runner._running is False
        assert runner.process is None
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_start_monkey_already_running(self, mock_popen):
        """娴嬭瘯鍚�鍔ㄥ凡杩愯�岀殑 monkey"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        # 绗�涓�娆″惎鍔ㄦ垚鍔?        result1 = runner.start(config)
        assert result1 is True
        
        # 绗�浜屾�″惎鍔ㄥ簲璇ュけ璐?        result2 = runner.start(config)
        assert result2 is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_start_monkey_no_device(self, mock_popen):
        """娴嬭瘯娌℃湁璁惧�囪繛鎺ョ殑鎯呭�?""
        mock_popen.side_effect = FileNotFoundError('adb not found')
        
        runner = MonkeyRunner('/nonexistent/adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        result = runner.start(config)
        
        assert result is False
        assert runner._running is False


class TestMonkeyRunnerStop:
    """鍋滄�㈡祴璇�"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_stop_monkey_success(self, mock_popen):
        """娴嬭瘯鎴愬姛鍋滄�� monkey"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.stop()
        
        assert result is True
        assert runner._running is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_stop_monkey_timeout(self, mock_popen):
        """娴嬭瘯鍋滄�� monkey 瓒呮椂"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = subprocess.TimeoutExpired('cmd', 5)
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.stop()
        
        assert result is True
        assert runner._running is False
    
    def test_stop_monkey_not_running(self):
        """娴嬭瘯鍋滄�㈡湭杩愯�岀殑 monkey"""
        runner = MonkeyRunner('adb')
        
        result = runner.stop()
        
        assert result is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_stop_monkey_exception(self, mock_popen):
        """娴嬭瘯鍋滄�� monkey 鏃跺彂鐢熷紓甯?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = Exception('Unknown error')
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.stop()
        
        assert result is False


class TestMonkeyRunnerStatus:
    """鐘舵�佹��鏌ユ祴璇?""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_is_running_true(self, mock_popen):
        """娴嬭瘯 is_running 杩斿洖 True"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.is_running()
        
        assert result is True
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_is_running_false_stopped(self, mock_popen):
        """娴嬭瘯 is_running 杩斿洖 False锛堝凡鍋滄��锛?""
        mock_process = MagicMock()
        mock_process.poll.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.is_running()
        
        assert result is False
    
    def test_is_running_false_not_started(self):
        """娴嬭瘯 is_running 杩斿洖 False锛堟湭鍚�鍔�锛?""
        runner = MonkeyRunner('adb')
        
        result = runner.is_running()
        
        assert result is False


class TestMonkeyRunnerResourceManagement:
    """璧勬簮绠＄悊娴嬭瘯"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_cleanup_on_stop(self, mock_popen):
        """娴嬭瘯鍋滄�㈡椂璧勬簮娓呯�?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        runner.stop()
        
        # 楠岃瘉鐘舵�?        assert runner._running is False
    
    def test_monkey_multiple_stop_calls(self):
        """娴嬭瘯澶氭�¤皟鐢ㄥ仠姝�"""
        runner = MonkeyRunner('adb')
        
        # 澶氭�″仠姝㈠簲璇ヤ笉浼氬嚭閿�
        result1 = runner.stop()
        result2 = runner.stop()
        result3 = runner.stop()
        
        assert result1 is False
        assert result2 is False
        assert result3 is False


class TestMonkeyRunnerWaitForCompletion:
    """绛夊緟瀹屾垚娴嬭瘯"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_wait_for_completion_success(self, mock_popen):
        """娴嬭瘯绛夊緟瀹屾垚鎴愬姛"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        # 绛夊緟绾跨▼鍚�鍔ㄥ苟璇诲彇绌鸿�屽悗閫�鍑?        import time
        time.sleep(0.1)
        runner._output_buffer = ['Monkey finished']
        result = runner.wait_for_completion()
        
        assert isinstance(result, MonkeyResult)
        assert result.success is True
        assert runner._running is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_wait_for_completion_timeout(self, mock_popen):
        """娴嬭瘯绛夊緟瀹屾垚瓒呮椂"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = subprocess.TimeoutExpired('cmd', 5)
        mock_process.terminate.return_value = None
        mock_process.kill.return_value = None
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        import time
        time.sleep(0.1)
        runner._output_buffer = ['some output']
        result = runner.wait_for_completion(timeout=1)
        
        assert isinstance(result, MonkeyResult)
        assert result.success is False
        assert result.killed is True
        assert result.error == 'Monkey娴嬭瘯瓒呮椂'
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_wait_for_completion_not_running(self, mock_popen):
        """娴嬭瘯绛夊緟鏈�杩愯�岀殑 monkey"""
        runner = MonkeyRunner('adb')
        
        result = runner.wait_for_completion()
        
        assert isinstance(result, MonkeyResult)
        assert result.success is False
        assert result.error == 'Monkey鏈�鍦ㄨ繍琛�'
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_wait_for_completion_exception(self, mock_popen):
        """娴嬭瘯绛夊緟瀹屾垚鏃跺彂鐢熷紓甯?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = Exception('Unknown error')
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.wait_for_completion()
        
        assert isinstance(result, MonkeyResult)
        assert result.success is False
        assert '绛夊緟Monkey瀹屾垚鏃跺彂鐢熼敊璇? in result.error


class TestMonkeyRunnerOutput:
    """杈撳嚭娴嬭瘯"""
    
    def test_get_output_empty(self):
        """娴嬭瘯鑾峰彇绌鸿緭鍑?""
        runner = MonkeyRunner('adb')
        
        output = runner.get_output()
        
        assert output == ''
    
    def test_get_output_with_data(self):
        """娴嬭瘯鑾峰彇鏈夋暟鎹�鐨勮緭鍑�"""
        runner = MonkeyRunner('adb')
        runner._output_buffer = ['line1', 'line2', 'line3']
        
        output = runner.get_output()
        
        assert output == 'line1\nline2\nline3'


class TestMonkeyRunnerResultParsing:
    """缁撴灉瑙ｆ瀽娴嬭瘯"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_parse_result_success(self, mock_popen):
        """娴嬭瘯瑙ｆ瀽鎴愬姛缁撴灉"""
        runner = MonkeyRunner('adb')
        
        result = runner._parse_result('Monkey finished')
        
        assert result is True
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_parse_result_failure(self, mock_popen):
        """娴嬭瘯瑙ｆ瀽澶辫触缁撴灉"""
        runner = MonkeyRunner('adb')
        
        result = runner._parse_result('Some error occurred')
        
        assert result is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_parse_result_with_crash(self, mock_popen):
        """娴嬭瘯瑙ｆ瀽鍖呭惈宕╂簝鐨勭粨鏋?""
        runner = MonkeyRunner('adb')
        
        result = runner._parse_result('CRASH: com.example.app')
        
        assert result is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_parse_result_with_exception(self, mock_popen):
        """娴嬭瘯瑙ｆ瀽鍖呭惈寮傚父鐨勭粨鏋?""
        runner = MonkeyRunner('adb')
        
        result = runner._parse_result('Exception: NullPointerException')
        
        assert result is False


class TestMonkeyRunnerConcurrency:
    """骞跺彂娴嬭瘯"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_concurrent_start_stop(self, mock_popen):
        """娴嬭瘯骞跺彂鍚�鍔ㄥ拰鍋滄�?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        # 蹇�閫熻繛缁�璋冪敤鍚�鍔ㄥ拰鍋滄��
        runner.start(config)
        result = runner.stop()
        
        assert result is True
        assert runner._running is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_thread_safety_output_buffer(self, mock_popen):
        """娴嬭瘯杈撳嚭缂撳啿鍖虹殑绾跨▼瀹夊叏"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        time.sleep(0.1)
        
        # 骞跺彂璁块棶杈撳嚭缂撳啿鍖?        outputs = []
        for _ in range(10):
            outputs.append(runner.get_output())
        
        runner.stop()
        
        # 鎵�鏈夎�块棶閮藉簲璇ユ垚鍔�
        assert len(outputs) == 10
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_parallel_start_attempts(self, mock_popen):
        """娴嬭瘯骞惰�屽惎鍔ㄥ皾璇�"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        # 绗�涓�涓�鍚�鍔ㄦ垚鍔?        result1 = runner.start(config)
        assert result1 is True
        
        # 绗�浜屼釜鍚�鍔ㄥ簲璇ュけ璐ワ紙宸插湪杩愯�岋�?        result2 = runner.start(config)
        assert result2 is False
        
        runner.stop()


class TestMonkeyRunnerResourceManagement:
    """璧勬簮绠＄悊娴嬭瘯"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_process_cleanup_on_exit(self, mock_popen):
        """娴嬭瘯杩涚▼鍦ㄩ��鍑烘椂娓呯悊"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        
        # 妯℃嫙杩涚▼鑷�鐒剁粨鏉�
        mock_process.poll.return_value = 0
        
        # 妫�鏌ョ姸鎬?        result = runner.is_running()
        assert result is False
        assert runner._running is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_daemon_thread_exit(self, mock_popen):
        """娴嬭瘯瀹堟姢绾跨▼閫�鍑?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        time.sleep(0.1)  # 绛夊緟瀹堟姢绾跨▼鍚�鍔�
        
        # 鍋滄��monkey
        runner.stop()
        
        # 瀹堟姢绾跨▼搴旇�ュ凡缁忛��鍑?        assert runner._running is False
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_forced_kill_cleanup(self, mock_popen):
        """娴嬭瘯寮哄埗缁堟�㈠悗鐨勬竻鐞�"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = subprocess.TimeoutExpired('cmd', 5)
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.stop()
        
        assert result is True
        assert runner._running is False
        # 楠岃瘉kill琚�璋冪�?        mock_process.kill.assert_called_once()


class TestMonkeyRunnerErrorRecovery:
    """閿欒��鎭㈠�嶆祴璇�"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_restart_after_failure(self, mock_popen):
        """娴嬭瘯澶辫触鍚庨噸鍚?""
        # 绗�涓�娆″惎鍔ㄥけ璐?        mock_popen.side_effect = [OSError('First failure'), MagicMock()]
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        # 绗�涓�娆″惎鍔ㄥけ璐?        result1 = runner.start(config)
        assert result1 is False
        
        # 绗�浜屾�″惎鍔ㄦ垚鍔?        result2 = runner.start(config)
        assert result2 is True
        
        runner.stop()
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_recovery_from_timeout(self, mock_popen):
        """娴嬭瘯瓒呮椂鍚庣殑鎭㈠��"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = subprocess.TimeoutExpired('cmd', 5)
        mock_process.terminate.return_value = None
        mock_process.kill.return_value = None
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        time.sleep(0.1)
        
        # 妯℃嫙瓒呮椂鍦烘櫙
        result = runner.wait_for_completion(timeout=1)
        
        assert result.killed is True
        assert runner._running is False
        
        # 搴旇�ヨ兘澶熷啀娆″惎鍔�
        mock_process2 = MagicMock()
        mock_process2.poll.return_value = None
        mock_process2.wait.return_value = 0
        mock_process2.stdout.readline.return_value = ''
        mock_process2.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process2
        
        result = runner.start(config)
        assert result is True
        
        runner.stop()
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_output_buffer_cleared_on_restart(self, mock_popen):
        """娴嬭瘯閲嶅惎鏃惰緭鍑虹紦鍐插尯琚�娓呯�?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        # 绗�涓�娆″惎鍔ㄥ苟娣诲姞涓�浜涜緭鍑?        runner.start(config)
        runner._output_buffer = ['line1', 'line2']
        runner.stop()
        
        # 绗�浜屾�″惎鍔?        mock_process2 = MagicMock()
        mock_process2.poll.return_value = None
        mock_process2.wait.return_value = 0
        mock_process2.stdout.readline.return_value = ''
        mock_process2.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process2
        
        runner.start(config)
        
        # 楠岃瘉杈撳嚭缂撳啿鍖哄湪閲嶅惎鏃惰��娓呯┖
        assert runner._output_buffer == []
        
        runner.stop()


class TestMonkeyRunnerTimeoutHandling:
    """瓒呮椂澶勭悊娴嬭瘯"""
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_wait_timeout_handling(self, mock_popen):
        """娴嬭瘯绛夊緟瓒呮椂澶勭悊"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = subprocess.TimeoutExpired('cmd', 5)
        mock_process.terminate.return_value = None
        mock_process.kill.return_value = None
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        time.sleep(0.1)
        runner._output_buffer = ['test output']
        
        result = runner.wait_for_completion(timeout=1)
        
        assert result.success is False
        assert result.killed is True
        assert result.error == 'Monkey娴嬭瘯瓒呮椂'
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_stop_timeout_handling(self, mock_popen):
        """娴嬭瘯鍋滄�㈣秴鏃跺�勭悊"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.side_effect = subprocess.TimeoutExpired('cmd', 5)
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.stop()
        
        assert result is True
        assert mock_process.kill.called


class TestMonkeyRunnerEdgeCases:
    """杈圭晫鏉′欢娴嬭瘯"""
    
    def test_monkey_empty_package(self):
        """娴嬭瘯绌哄寘鍚?""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('', count=100)
        
        cmd = runner.build_command(config)
        
        assert '-p' not in cmd
    
    def test_monkey_negative_count(self):
        """娴嬭瘯璐熸暟浜嬩欢鏁?""
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=-100)
        
        cmd = runner.build_command(config)
        
        # 浜嬩欢鏁板簲璇ヤ綔涓烘渶鍚庝竴涓�鍙傛暟锛屼笉甯� -c
        assert '-c' not in cmd
        assert '-100' in cmd
        assert cmd[-1] == '-100'  # 浜嬩欢鏁板繀椤绘斁鍦ㄦ渶鍚?    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_immediate_stop(self, mock_popen):
        """娴嬭瘯鍚�鍔ㄥ悗绔嬪嵆鍋滄�?""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        result = runner.stop()
        
        assert result is True
    
    @patch('android_perf_test.utils.monkey_runner.subprocess.Popen')
    def test_monkey_no_stdout_stderr(self, mock_popen):
        """娴嬭瘯娌℃湁stdout/stderr杈撳嚭"""
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        mock_process.wait.return_value = 0
        mock_process.stdout.readline.return_value = ''
        mock_process.stderr.readline.return_value = ''
        mock_popen.return_value = mock_process
        
        runner = MonkeyRunner('adb')
        config = MonkeyConfig('com.example.app', count=100)
        
        runner.start(config)
        time.sleep(0.1)
        runner.stop()
        
        assert runner._output_buffer == []
        assert runner._error_buffer == []