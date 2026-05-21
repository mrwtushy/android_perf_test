"""
采集器测试

测试各采集器的功能。
"""

import unittest
from unittest.mock import Mock, patch

from collector.cpu_collector import CpuCollector
from collector.mem_collector import MemCollector
from collector.fps_collector import FpsCollector
from collector.logcat_collector import LogcatCollector
from utils.adb_manager import AdbResult


class TestCpuCollector(unittest.TestCase):
    """
    CPU采集器测试类
    """

    def test_collect(self):
        """
        测试CPU采集
        """
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'monkey': {'package': 'com.example.app'}
        }
        
        collector = CpuCollector(config)
        
        with patch.object(collector.adb_manager, 'shell') as mock_shell:
            mock_shell.return_value = AdbResult(success=True, output='CPU: 45% us, 20% sy, 35% id')
            result = collector.collect()
            
            self.assertEqual(result.metric_type, 'CPU')
            self.assertEqual(result.unit, '%')
            self.assertIsInstance(result.value, float)


class TestMemCollector(unittest.TestCase):
    """
    内存采集器测试类
    """

    def test_collect(self):
        """
        测试内存采集
        """
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'monkey': {'package': 'com.example.app'}
        }
        
        collector = MemCollector(config)
        
        with patch.object(collector.adb_manager, 'shell') as mock_shell:
            mock_shell.return_value = AdbResult(success=True, output='TOTAL: 512')
            result = collector.collect()
            
            self.assertEqual(result.metric_type, 'Memory')
            self.assertEqual(result.unit, 'MB')
            self.assertIsInstance(result.value, float)


class TestFpsCollector(unittest.TestCase):
    """
    FPS采集器测试类
    """

    def test_collect(self):
        """
        测试FPS采集
        """
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'monkey': {'package': 'com.example.app'}
        }
        
        collector = FpsCollector(config)
        
        with patch.object(collector.adb_manager, 'shell') as mock_shell:
            mock_shell.return_value = AdbResult(success=True, output='Frame rate: 58.5 fps')
            result = collector.collect()
            
            self.assertEqual(result.metric_type, 'FPS')
            self.assertEqual(result.unit, 'fps')
            self.assertIsInstance(result.value, float)


class TestLogcatCollector(unittest.TestCase):
    """
    Logcat采集器测试类
    """

    def test_collect(self):
        """
        测试Logcat采集
        """
        config = {
            'adb': {'adb_path': 'adb', 'timeout': 30},
            'collectors': {'logcat': {'filter': '*:W'}}
        }
        
        collector = LogcatCollector(config)
        
        with patch.object(collector.adb_manager, 'shell') as mock_shell:
            mock_shell.return_value = AdbResult(success=True, output='\n'.join(['Line 1', 'Line 2', 'Line 3']))
            result = collector.collect()
            
            self.assertEqual(result.metric_type, 'Logcat')
            self.assertEqual(result.unit, '次')
            self.assertEqual(result.value, 0.0)


if __name__ == '__main__':
    unittest.main()
