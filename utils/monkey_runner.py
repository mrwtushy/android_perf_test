"""
Monkey运行器

封装Android Monkey测试工具，提供启动、停止和状态管理功能。
"""

import logging
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class MonkeyConfig:
    """
    Monkey配置参数
    
    Attributes:
        package: 目标应用包名
        count: 事件总数，默认10000
        throttle: 事件间隔（毫秒），默认100
        seed: 随机种子，None表示随机
        pct_touch: 触摸事件百分比，默认50
        pct_motion: 滑动事件百分比，默认30
        pct_trackball: 轨迹球事件百分比，默认10
        pct_nav: 导航事件百分比，默认5
        pct_syskeys: 系统按键事件百分比，默认5
        ignore_crashes: 是否忽略崩溃，默认True
        ignore_timeouts: 是否忽略超时，默认True
        ignore_security_exceptions: 是否忽略安全异常，默认True
        monitor_native_crashes: 是否监控Native崩溃，默认True
        additional_args: 额外参数列表
    """
    package: str
    count: int = 10000
    throttle: int = 100
    seed: Optional[int] = None
    pct_touch: int = 50
    pct_motion: int = 30
    pct_trackball: int = 10
    pct_nav: int = 5
    pct_syskeys: int = 5
    ignore_crashes: bool = True
    ignore_timeouts: bool = True
    ignore_security_exceptions: bool = True
    monitor_native_crashes: bool = True
    additional_args: List[str] = None

    def __post_init__(self):
        if self.additional_args is None:
            self.additional_args = []


@dataclass
class MonkeyResult:
    """
    Monkey执行结果
    
    Attributes:
        success: 是否成功完成
        output: Monkey输出日志
        error: 错误信息
        crash_count: 崩溃次数
        exception_count: 异常次数
        killed: 是否被强制终止
    """
    success: bool = False
    output: str = ''
    error: Optional[str] = None
    crash_count: int = 0
    exception_count: int = 0
    killed: bool = False


class MonkeyRunner:
    """
    Monkey运行器类
    
    封装Monkey测试的启动、停止和状态管理。
    """

    def __init__(self, adb_path: str = 'adb', device_id: Optional[str] = None):
        """
        初始化Monkey运行器
        
        Args:
            adb_path: ADB工具路径，默认为系统PATH中的'adb'
            device_id: 目标设备ID，None表示使用默认设备
        """
        self.adb_path = adb_path
        self.device_id = device_id
        self.process: Optional[subprocess.Popen] = None
        self._running = False
        self._output_buffer = []
        self._error_buffer = []
        self._output_lock = threading.Lock()
        self.logger = logging.getLogger('perf_test')

    def build_command(self, config: MonkeyConfig) -> List[str]:
        """
        构建Monkey命令
        
        Args:
            config: Monkey配置对象
            
        Returns:
            命令列表
        """
        cmd = [self.adb_path]
        
        if self.device_id:
            cmd.extend(['-s', self.device_id])
        
        cmd.extend(['shell', 'monkey'])
        
        # 包名
        if config.package:
            cmd.extend(['-p', config.package])
        
        # 事件间隔
        cmd.extend(['--throttle', str(config.throttle)])
        
        # 随机种子
        if config.seed is not None:
            cmd.extend(['-s', str(config.seed)])
        
        # 事件百分比
        cmd.extend(['--pct-touch', str(config.pct_touch)])
        cmd.extend(['--pct-motion', str(config.pct_motion)])
        cmd.extend(['--pct-trackball', str(config.pct_trackball)])
        cmd.extend(['--pct-nav', str(config.pct_nav)])
        cmd.extend(['--pct-syskeys', str(config.pct_syskeys)])
        
        # 忽略选项
        if config.ignore_crashes:
            cmd.append('--ignore-crashes')
        if config.ignore_timeouts:
            cmd.append('--ignore-timeouts')
        if config.ignore_security_exceptions:
            cmd.append('--ignore-security-exceptions')
        if config.monitor_native_crashes:
            cmd.append('--monitor-native-crashes')
        
        # 额外参数
        if config.additional_args:
            cmd.extend(config.additional_args)
        
        # 事件数 - 必须放在最后！（Monkey命令规范要求）
        cmd.append(str(config.count))
        
        return cmd

    def start(self, config: MonkeyConfig) -> bool:
        """
        启动Monkey测试
        
        Args:
            config: Monkey配置对象
            
        Returns:
            True表示启动成功，False表示失败
        """
        if self._running:
            self.logger.warning('Monkey已经在运行中')
            return False
        
        cmd = self.build_command(config)
        self.logger.info(f'启动Monkey测试: {" ".join(cmd)}')
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self._running = True
            self._output_buffer = []
            self._error_buffer = []
            
            # 启动输出读取线程
            threading.Thread(
                target=self._read_stdout,
                daemon=True
            ).start()
            
            threading.Thread(
                target=self._read_stderr,
                daemon=True
            ).start()
            
            self.logger.info('Monkey测试已启动')
            return True
            
        except Exception as e:
            self.logger.error(f'启动Monkey失败: {str(e)}')
            self._running = False
            return False

    def stop(self) -> bool:
        """
        停止Monkey测试
        
        Returns:
            True表示停止成功，False表示失败
        """
        if not self._running or not self.process:
            self.logger.warning('Monkey未在运行')
            return False
        
        try:
            self.process.terminate()
            self.process.wait(timeout=5)
            self._running = False
            self.logger.info('Monkey测试已停止')
            return True
        except subprocess.TimeoutExpired:
            self.process.kill()
            self._running = False
            self.logger.warning('Monkey强制终止')
            return True
        except Exception as e:
            self.logger.error(f'停止Monkey失败: {str(e)}')
            return False

    def is_running(self) -> bool:
        """
        检查Monkey是否正在运行
        
        Returns:
            True表示正在运行，False表示已停止
        """
        if not self._running:
            return False
        
        if self.process:
            returncode = self.process.poll()
            if returncode is None:
                return True
            else:
                self._running = False
        
        return False

    def get_output(self) -> str:
        """
        获取Monkey输出日志
        
        Returns:
            输出日志字符串
        """
        with self._output_lock:
            return '\n'.join(self._output_buffer)

    def wait_for_completion(self, timeout: Optional[int] = None) -> MonkeyResult:
        """
        等待Monkey测试完成
        
        Args:
            timeout: 超时时间（秒），None表示无限等待
            
        Returns:
            MonkeyResult对象
        """
        result = MonkeyResult()
        
        if not self._running or not self.process:
            result.error = 'Monkey未在运行'
            return result
        
        try:
            self.process.wait(timeout=timeout)
            self._running = False
            
            # 等待读取线程完成
            time.sleep(0.5)
            
            result.output = self.get_output()
            result.success = self._parse_result(result.output)
            
            if not result.success:
                result.error = 'Monkey测试未正常完成'
                
        except subprocess.TimeoutExpired:
            self.stop()
            result.killed = True
            result.error = 'Monkey测试超时'
            result.output = self.get_output()
        except Exception as e:
            result.error = f'等待Monkey完成时发生错误: {str(e)}'
        
        return result

    def _read_stdout(self):
        """读取标准输出（内部方法）"""
        if not self.process:
            return
        
        try:
            while self._running:
                line = self.process.stdout.readline()
                if not line:
                    break
                with self._output_lock:
                    self._output_buffer.append(line.strip())
                self.logger.debug(f'Monkey输出: {line.strip()}')
        except Exception as e:
            self.logger.error(f'读取Monkey输出失败: {e}')

    def _read_stderr(self):
        """读取错误输出（内部方法）"""
        if not self.process:
            return
        
        try:
            while self._running:
                line = self.process.stderr.readline()
                if not line:
                    break
                with self._output_lock:
                    self._error_buffer.append(line.strip())
                self.logger.error(f'Monkey错误: {line.strip()}')
        except Exception as e:
            self.logger.error(f'读取Monkey错误输出失败: {e}')

    def _parse_result(self, output: str) -> bool:
        """
        解析Monkey输出结果（内部方法）
        
        Args:
            output: Monkey输出日志
            
        Returns:
            True表示测试成功完成，False表示失败
        """
        # 检查是否包含成功标志
        if 'Monkey finished' in output:
            self.logger.info('Monkey测试正常完成')
            return True
        
        # 检查崩溃和异常
        crash_count = output.count('CRASH')
        exception_count = output.count('Exception')
        
        if crash_count > 0:
            self.logger.warning(f'Monkey测试中发生 {crash_count} 次崩溃')
        
        if exception_count > 0:
            self.logger.warning(f'Monkey测试中发生 {exception_count} 次异常')
        
        return False


def main():
    """
    Monkey运行器演示示例
    """
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print('=' * 60)
    print('        Monkey运行器演示')
    print('=' * 60)
    
    # 创建Monkey运行器
    runner = MonkeyRunner()
    
    # 创建配置
    config = MonkeyConfig(
        package='com.example.app',
        count=1000,
        throttle=100,
        seed=12345,
        pct_touch=60,
        pct_motion=25,
        additional_args=['--verbose']
    )
    
    print('\n[配置信息]')
    print(f'  目标包名: {config.package}')
    print(f'  事件数量: {config.count}')
    print(f'  事件间隔: {config.throttle}ms')
    print(f'  随机种子: {config.seed}')
    print(f'  触摸事件: {config.pct_touch}%')
    print(f'  滑动事件: {config.pct_motion}%')
    
    # 构建命令演示
    cmd = runner.build_command(config)
    print(f'\n[生成命令]')
    print(f'  {" ".join(cmd)}')
    
    print('\n[运行测试]')
    print('  注意: 请确保已连接Android设备并配置正确的包名')
    print('  按 Ctrl+C 可提前终止测试')
    
    try:
        # 启动Monkey
        if runner.start(config):
            print('  ✓ Monkey测试已启动')
            
            # 等待完成（带超时）
            print('  等待测试完成...')
            result = runner.wait_for_completion(timeout=60)
            
            print(f'\n[测试结果]')
            print(f'  成功: {"是" if result.success else "否"}')
            print(f'  被终止: {"是" if result.killed else "否"}')
            print(f'  输出行数: {len(result.output.splitlines())}')
            
            if result.error:
                print(f'  错误: {result.error}')
            
            # 显示最后几行输出
            if result.output:
                lines = result.output.splitlines()[-5:]
                print(f'\n[最后5行输出]')
                for line in lines:
                    print(f'  {line}')
        else:
            print('  ✗ 启动失败')
            
    except KeyboardInterrupt:
        print('\n  用户中断，停止Monkey...')
        runner.stop()
    except Exception as e:
        print(f'\n  发生错误: {e}')
        runner.stop()
    
    print('\n' + '=' * 60)
    print('演示完成')
    print('=' * 60)


if __name__ == '__main__':
    main()
