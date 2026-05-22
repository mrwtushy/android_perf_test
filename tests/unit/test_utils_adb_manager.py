"""
ADB管理器单元测试
"""

import subprocess
import unittest
from unittest.mock import patch, MagicMock

from utils.adb_manager import AdbManager, AdbResult, DeviceInfo


class TestAdbResult(unittest.TestCase):
    """
    AdbResult 数据类测试
    """

    def test_adb_result_success(self):
        """测试成功结果"""
        result = AdbResult(success=True, output="test output")
        self.assertTrue(result.success)
        self.assertEqual(result.output, "test output")
        self.assertIsNone(result.error)
        self.assertEqual(result.return_code, 0)

    def test_adb_result_failure(self):
        """测试失败结果"""
        result = AdbResult(success=False, output="", error="test error", return_code=1)
        self.assertFalse(result.success)
        self.assertEqual(result.output, "")
        self.assertEqual(result.error, "test error")
        self.assertEqual(result.return_code, 1)


class TestDeviceInfo(unittest.TestCase):
    """
    DeviceInfo 数据类测试
    """

    def test_device_info_basic(self):
        """测试设备信息基本属性"""
        device = DeviceInfo(device_id="emulator-5554", status="device", is_emulator=True)
        self.assertEqual(device.device_id, "emulator-5554")
        self.assertEqual(device.status, "device")
        self.assertTrue(device.is_emulator)

    def test_device_info_default_emulator(self):
        """测试设备信息默认值"""
        device = DeviceInfo(device_id="abc123", status="device")
        self.assertFalse(device.is_emulator)


class TestAdbManagerExecuteCommand(unittest.TestCase):
    """
    AdbManager._execute_command 方法测试
    """

    def setUp(self):
        self.adb_manager = AdbManager(adb_path="adb", timeout=30)

    @patch("subprocess.run")
    def test_execute_command_success(self, mock_run):
        """测试命令执行成功"""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "success output"
        mock_result.stderr = ""
        mock_run.return_value = mock_result

        result = self.adb_manager._execute_command(["adb", "devices"])

        self.assertTrue(result.success)
        self.assertEqual(result.output, "success output")
        self.assertEqual(result.return_code, 0)

    @patch("subprocess.run")
    def test_execute_command_failure(self, mock_run):
        """测试命令执行失败"""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "error message"
        mock_run.return_value = mock_result

        result = self.adb_manager._execute_command(["adb", "invalid"])

        self.assertFalse(result.success)
        self.assertEqual(result.error, "error message")
        self.assertEqual(result.return_code, 1)

    @patch("subprocess.run")
    def test_execute_command_timeout(self, mock_run):
        """测试命令执行超时"""
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="adb devices", timeout=30)

        result = self.adb_manager._execute_command(["adb", "devices"])

        self.assertFalse(result.success)
        self.assertIn("超时", result.error)
        self.assertEqual(result.return_code, -1)

    @patch("subprocess.run")
    def test_execute_command_not_found(self, mock_run):
        """测试ADB工具未找到"""
        mock_run.side_effect = FileNotFoundError()

        result = self.adb_manager._execute_command(["adb", "devices"])

        self.assertFalse(result.success)
        self.assertIn("未找到", result.error)
        self.assertEqual(result.return_code, -2)

    @patch("subprocess.run")
    def test_execute_command_exception(self, mock_run):
        """测试命令执行异常"""
        mock_run.side_effect = Exception("unknown error")

        result = self.adb_manager._execute_command(["adb", "devices"])

        self.assertFalse(result.success)
        self.assertIn("异常", result.error)
        self.assertEqual(result.return_code, -3)


class TestAdbManagerGetDevices(unittest.TestCase):
    """
    AdbManager.get_devices 方法测试
    """

    def setUp(self):
        self.adb_manager = AdbManager(adb_path="adb", timeout=30)

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_get_devices_empty(self, mock_execute):
        """测试没有设备连接"""
        mock_result = AdbResult(success=True, output="List of devices attached")
        mock_execute.return_value = mock_result

        devices, result = self.adb_manager.get_devices()

        self.assertEqual(len(devices), 0)
        self.assertTrue(result.success)

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_get_devices_single(self, mock_execute):
        """测试单个设备连接"""
        output = "List of devices attached\nemulator-5554 device product:sdk_gphone_x86_64 model:Android_SDK_built_for_x86_64 device"
        mock_result = AdbResult(success=True, output=output)
        mock_execute.return_value = mock_result

        devices, result = self.adb_manager.get_devices()

        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].device_id, "emulator-5554")
        self.assertEqual(devices[0].status, "device")
        self.assertTrue(devices[0].is_emulator)

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_get_devices_multiple(self, mock_execute):
        """测试多个设备连接"""
        output = """List of devices attached
emulator-5554 device product:sdk_gphone_x86_64 model:Android_SDK_built_for_x86_64 device
abc123 device product:Pixel5 model:Pixel_5 device"""
        mock_result = AdbResult(success=True, output=output)
        mock_execute.return_value = mock_result

        devices, result = self.adb_manager.get_devices()

        self.assertEqual(len(devices), 2)
        self.assertTrue(devices[0].is_emulator)
        self.assertFalse(devices[1].is_emulator)

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_get_devices_with_offline(self, mock_execute):
        """测试包含离线设备"""
        output = """List of devices attached
emulator-5554 offline
abc123 device"""
        mock_result = AdbResult(success=True, output=output)
        mock_execute.return_value = mock_result

        devices, result = self.adb_manager.get_devices()

        self.assertEqual(len(devices), 2)
        self.assertEqual(devices[0].status, "offline")
        self.assertEqual(devices[1].status, "device")

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_get_devices_failure(self, mock_execute):
        """测试获取设备列表失败"""
        mock_result = AdbResult(success=False, output="", error="adb server not running")
        mock_execute.return_value = mock_result

        devices, result = self.adb_manager.get_devices()

        self.assertEqual(len(devices), 0)
        self.assertFalse(result.success)


class TestAdbManagerShell(unittest.TestCase):
    """
    AdbManager.shell 方法测试
    """

    def setUp(self):
        self.adb_manager = AdbManager(adb_path="adb", timeout=30)

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_shell_command(self, mock_execute):
        """测试执行shell命令"""
        mock_result = AdbResult(success=True, output="test output")
        mock_execute.return_value = mock_result

        result = self.adb_manager.shell("ls /data")

        self.assertTrue(result.success)
        self.assertEqual(result.output, "test output")
        mock_execute.assert_called_with(["adb", "shell", "ls /data"])

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_shell_command_with_device(self, mock_execute):
        """测试指定设备执行shell命令"""
        mock_result = AdbResult(success=True, output="test output")
        mock_execute.return_value = mock_result

        result = self.adb_manager.shell("ls /data", device_id="emulator-5554")

        self.assertTrue(result.success)
        mock_execute.assert_called_with(["adb", "-s", "emulator-5554", "shell", "ls /data"])


class TestAdbManagerPushPull(unittest.TestCase):
    """
    AdbManager.push 和 pull 方法测试
    """

    def setUp(self):
        self.adb_manager = AdbManager(adb_path="adb", timeout=30)

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_pull_success(self, mock_execute):
        """测试拉取文件成功"""
        mock_result = AdbResult(success=True, output="")
        mock_execute.return_value = mock_result

        result = self.adb_manager.pull("/sdcard/test.txt", "/local/test.txt")

        self.assertTrue(result.success)
        mock_execute.assert_called_with(["adb", "pull", "/sdcard/test.txt", "/local/test.txt"])

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_pull_with_device(self, mock_execute):
        """测试指定设备拉取文件"""
        mock_result = AdbResult(success=True, output="")
        mock_execute.return_value = mock_result

        result = self.adb_manager.pull("/sdcard/test.txt", "/local/test.txt", device_id="emulator-5554")

        self.assertTrue(result.success)
        mock_execute.assert_called_with(["adb", "-s", "emulator-5554", "pull", "/sdcard/test.txt", "/local/test.txt"])

    @patch("utils.adb_manager.AdbManager._execute_command")
    def test_push_success(self, mock_execute):
        """测试推送文件成功"""
        mock_result = AdbResult(success=True, output="")
        mock_execute.return_value = mock_result

        with patch("utils.adb_manager.Path.exists", return_value=True):
            result = self.adb_manager.push("/local/test.txt", "/sdcard/test.txt")

        self.assertTrue(result.success)
        mock_execute.assert_called_with(["adb", "push", "/local/test.txt", "/sdcard/test.txt"])

    def test_push_file_not_exists(self):
        """测试推送不存在的文件"""
        with patch("utils.adb_manager.Path.exists", return_value=False):
            result = self.adb_manager.push("/nonexistent/test.txt", "/sdcard/test.txt")

        self.assertFalse(result.success)
        self.assertIn("不存在", result.error)
        self.assertEqual(result.return_code, -4)


class TestAdbManagerDeviceProperties(unittest.TestCase):
    """
    AdbManager 设备属性相关方法测试
    """

    def setUp(self):
        self.adb_manager = AdbManager(adb_path="adb", timeout=30)

    @patch("utils.adb_manager.AdbManager.shell")
    def test_get_device_property(self, mock_shell):
        """测试获取设备属性"""
        mock_result = AdbResult(success=True, output="Pixel 5")
        mock_shell.return_value = mock_result

        result = self.adb_manager.get_device_property("ro.product.model")

        self.assertEqual(result, "Pixel 5")
        mock_shell.assert_called_with("getprop ro.product.model", None)

    @patch("utils.adb_manager.AdbManager.shell")
    def test_get_device_property_failure(self, mock_shell):
        """测试获取设备属性失败"""
        mock_result = AdbResult(success=False, output="", error="failed")
        mock_shell.return_value = mock_result

        result = self.adb_manager.get_device_property("ro.product.model")

        self.assertIsNone(result)

    @patch("utils.adb_manager.AdbManager.get_device_property")
    def test_get_device_model(self, mock_get_prop):
        """测试获取设备型号"""
        mock_get_prop.return_value = "Pixel 5"

        result = self.adb_manager.get_device_model()

        self.assertEqual(result, "Pixel 5")
        mock_get_prop.assert_called_with("ro.product.model", None)

    @patch("utils.adb_manager.AdbManager.get_device_property")
    def test_get_android_version(self, mock_get_prop):
        """测试获取Android版本"""
        mock_get_prop.return_value = "13"

        result = self.adb_manager.get_android_version()

        self.assertEqual(result, "13")
        mock_get_prop.assert_called_with("ro.build.version.release", None)


class TestAdbManagerDeviceConnection(unittest.TestCase):
    """
    AdbManager.is_device_connected 方法测试
    """

    def setUp(self):
        self.adb_manager = AdbManager(adb_path="adb", timeout=30)

    @patch("utils.adb_manager.AdbManager.get_devices")
    def test_is_device_connected_with_device(self, mock_get_devices):
        """测试检查指定设备是否连接"""
        devices = [DeviceInfo(device_id="emulator-5554", status="device")]
        mock_get_devices.return_value = (devices, AdbResult(success=True, output=""))

        result = self.adb_manager.is_device_connected("emulator-5554")

        self.assertTrue(result)

    @patch("utils.adb_manager.AdbManager.get_devices")
    def test_is_device_connected_not_found(self, mock_get_devices):
        """测试设备未找到"""
        devices = [DeviceInfo(device_id="emulator-5554", status="device")]
        mock_get_devices.return_value = (devices, AdbResult(success=True, output=""))

        result = self.adb_manager.is_device_connected("abc123")

        self.assertFalse(result)

    @patch("utils.adb_manager.AdbManager.get_devices")
    def test_is_device_connected_any(self, mock_get_devices):
        """测试检查是否有任何设备连接"""
        devices = [DeviceInfo(device_id="emulator-5554", status="device")]
        mock_get_devices.return_value = (devices, AdbResult(success=True, output=""))

        result = self.adb_manager.is_device_connected()

        self.assertTrue(result)

    @patch("utils.adb_manager.AdbManager.get_devices")
    def test_is_device_connected_none(self, mock_get_devices):
        """测试没有设备连接"""
        devices = []
        mock_get_devices.return_value = (devices, AdbResult(success=True, output=""))

        result = self.adb_manager.is_device_connected()

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
