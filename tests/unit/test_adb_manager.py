"""
ADB Manager 鍗曞厓娴嬭瘯

娴嬭瘯閲嶇偣锛?1. 鍛戒护鎵ц�屾祦绋�
2. 璁惧�囪繛鎺ョ姸鎬?3. 瓒呮椂澶勭悊
4. 寮傚父鍦烘櫙锛堜娇鐢ㄧ粺涓�鐨?FakeAdbResponseFactory锛?5. 杈圭晫鏉′欢

閬靛惊鍘熷垯锛?- 浣跨敤缁熶竴鐨?FakeAdbResponseFactory
- 涓嶆祴璇曞疄鐜扮粏鑺傦紝娴嬭瘯琛屼负
- 瑕嗙洊姝ｅ父娴佺▼鍜屽紓甯告祦绋?"""

import pytest
from unittest.mock import patch, MagicMock, call

from utils.adb_manager import AdbManager, AdbResult, DeviceInfo
from core import AdbError, DeviceError
from tests.utils.fake_adb_factory import (
    FakeAdbResponseFactory,
    AdbErrorScenario,
    AdbResponse
)


class TestAdbManagerBasic:
    """娴嬭瘯 ADB Manager 鍩烘湰鍔熻兘"""
    
    def test_adb_manager_initialization(self):
        """娴嬭瘯鍒濆�嬪�?""
        adb = AdbManager()
        assert adb is not None
        assert adb.adb_path == 'adb'
        assert adb.timeout == 30
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_shell_command_success(self, mock_run):
        """娴嬭瘯 shell 鍛戒护鎴愬姛鎵ц��"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="test output",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.shell("echo hello")
        
        assert result.success is True
        assert result.output.strip() == "test output"
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_shell_command_failure(self, mock_run):
        """娴嬭瘯 shell 鍛戒护澶辫触"""
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="error message"
        )
        
        adb = AdbManager()
        result = adb.shell("invalid command")
        
        assert result.success is False
        assert result.error == "error message"
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_devices_command(self, mock_run):
        """娴嬭瘯 devices 鍛戒护"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="""List of devices attached
emulator-5554	device
emulator-5556	offline
""",
            stderr=""
        )
        
        adb = AdbManager()
        devices, result = adb.get_devices()
        
        assert result.success is True
        assert len(devices) == 2
        assert devices[0].device_id == 'emulator-5554'
        assert devices[0].status == 'device'
        assert devices[1].device_id == 'emulator-5556'
        assert devices[1].status == 'offline'


class TestAdbManagerTimeout:
    """娴嬭瘯 ADB Manager 瓒呮椂澶勭悊"""
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_command_timeout(self, mock_run):
        """娴嬭瘯鍛戒护瓒呮椂"""
        from subprocess import TimeoutExpired
        
        mock_run.side_effect = TimeoutExpired(
            cmd="adb shell",
            timeout=5
        )
        
        adb = AdbManager(timeout=1)
        result = adb.shell("sleep 10")
        
        assert result.success is False
        assert "瓒呮椂" in result.error
        assert result.return_code == -1
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_long_running_command(self, mock_run):
        """娴嬭瘯闀挎椂闂磋繍琛屽懡浠?""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="slow output",
            stderr=""
        )
        
        adb = AdbManager(timeout=30)
        result = adb.shell("long_running_command")
        
        assert result.success is True


class TestAdbManagerExceptionScenarios:
    """娴嬭瘯寮傚父鍦烘櫙锛堜娇鐢ㄧ粺涓�鐨?FakeAdbResponseFactory锛?""
    
    def test_device_offline_scenario(self):
        """娴嬭瘯璁惧�囩�荤嚎鍦烘櫙"""
        with patch('android_perf_test.utils.adb_manager.subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                returncode=1,
                stdout="",
                stderr="error: device offline"
            )
            
            adb = AdbManager()
            result = adb.shell("some command", device_id="emulator-5554")
            
            assert result.success is False
            assert "device offline" in result.error
    
    def test_permission_denied_scenario(self):
        """娴嬭瘯鏉冮檺涓嶈冻鍦烘櫙"""
        with patch('android_perf_test.utils.adb_manager.subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                returncode=13,
                stdout="",
                stderr="Permission denied"
            )
            
            adb = AdbManager()
            result = adb.shell("some command")
            
            assert result.success is False
            assert "Permission denied" in result.error
    
    def test_command_not_found_scenario(self):
        """娴嬭瘯鍛戒护涓嶅瓨鍦ㄥ満鏅?""
        with patch('android_perf_test.utils.adb_manager.subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                returncode=127,
                stdout="",
                stderr="/system/bin/sh: top: not found"
            )
            
            adb = AdbManager()
            result = adb.shell("top -m 1")
            
            assert result.success is False
            assert "not found" in result.error
    
    def test_adb_not_found(self):
        """娴嬭瘯 ADB 宸ュ叿鏈�鎵惧�?""
        with patch('android_perf_test.utils.adb_manager.subprocess.run') as mock_run:
            mock_run.side_effect = FileNotFoundError()
            
            adb = AdbManager(adb_path="/nonexistent/adb")
            result = adb.shell("echo hello")
            
            assert result.success is False
            assert "鏈�鎵惧�? in result.error
            assert result.return_code == -2


class TestAdbManagerBoundaryConditions:
    """娴嬭瘯杈圭晫鏉′欢"""
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_empty_command(self, mock_run):
        """娴嬭瘯绌哄懡浠?""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.shell("")
        
        # 绌哄懡浠や細鎵ц�屼絾杩斿洖绌鸿緭鍑�
        assert result.success is True
        assert result.output == ""
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_null_device_id(self, mock_run):
        """娴嬭瘯 None 璁惧�嘔D"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="output",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.shell("echo hello", device_id=None)
        
        assert result.success is True
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_large_output(self, mock_run):
        """娴嬭瘯澶ц緭鍑?""
        large_output = "x" * 1024 * 1024  # 1MB
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=large_output,
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.shell("cat /dev/zero")
        
        assert result.success is True
        assert len(result.output) == len(large_output)
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_malformed_output(self, mock_run):
        """娴嬭瘯鏍煎紡寮傚父杈撳嚭"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="PID TID PR CPU%\n1234 5678 10",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.shell("top -m 1")
        
        # 鍛戒护鎵ц�屾垚鍔燂紝浣嗚緭鍑烘牸寮忓紓甯告槸涓婂眰瑙ｆ瀽鍣ㄧ殑闂�棰?        assert result.success is True


class TestAdbManagerPullPush:
    """娴嬭瘯鏂囦欢浼犺緭鍔熻兘"""
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_pull_success(self, mock_run):
        """娴嬭瘯 pull 鎴愬姛"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.pull("/sdcard/test.txt", "/local/test.txt")
        
        assert result.success is True
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_pull_failure(self, mock_run):
        """娴嬭瘯 pull 澶辫触"""
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="remote object '/sdcard/nonexistent.txt' does not exist"
        )
        
        adb = AdbManager()
        result = adb.pull("/sdcard/nonexistent.txt", "/local/test.txt")
        
        assert result.success is False
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_push_success(self, mock_run, tmp_path):
        """娴嬭瘯 push 鎴愬姛"""
        # 鍒涘缓涓存椂鏂囦欢
        local_file = tmp_path / "test.txt"
        local_file.write_text("test content")
        
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.push(str(local_file), "/sdcard/test.txt")
        
        assert result.success is True
    
    def test_push_file_not_exists(self):
        """娴嬭瘯 push 鏈�鍦版枃浠朵笉瀛樺�?""
        adb = AdbManager()
        result = adb.push("/nonexistent/file.txt", "/sdcard/test.txt")
        
        assert result.success is False
        assert result.return_code == -4


class TestAdbManagerConnection:
    """娴嬭瘯杩炴帴绠＄悊"""
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_is_device_connected_success(self, mock_run):
        """娴嬭瘯杩炴帴妫�鏌ユ垚鍔?""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="""List of devices attached
emulator-5554	device
""",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.is_device_connected("emulator-5554")
        
        assert result is True
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_is_device_connected_failure(self, mock_run):
        """娴嬭瘯杩炴帴妫�鏌ュけ璐?""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="""List of devices attached
emulator-5554	offline
""",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.is_device_connected("emulator-5554")
        
        assert result is False
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_is_device_connected_no_device(self, mock_run):
        """娴嬭瘯鏃犺�惧�囪繛鎺?""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="List of devices attached",
            stderr=""
        )
        
        adb = AdbManager()
        result = adb.is_device_connected()
        
        assert result is False


class TestAdbManagerDeviceInfo:
    """娴嬭瘯璁惧�囦俊鎭�鑾峰彇"""
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_get_device_model(self, mock_run):
        """娴嬭瘯鑾峰彇璁惧�囧瀷鍙�"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="Pixel 7",
            stderr=""
        )
        
        adb = AdbManager()
        model = adb.get_device_model("emulator-5554")
        
        assert model == "Pixel 7"
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_get_android_version(self, mock_run):
        """娴嬭瘯鑾峰彇Android鐗堟湰"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="13",
            stderr=""
        )
        
        adb = AdbManager()
        version = adb.get_android_version("emulator-5554")
        
        assert version == "13"
    
    @patch('android_perf_test.utils.adb_manager.subprocess.run')
    def test_get_device_property_failure(self, mock_run):
        """娴嬭瘯鑾峰彇璁惧�囧睘鎬уけ璐?""
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="error"
        )
        
        adb = AdbManager()
        prop = adb.get_device_property("ro.product.model", "emulator-5554")
        
        assert prop is None