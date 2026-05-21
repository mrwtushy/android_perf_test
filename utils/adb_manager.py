"""
ADB管理器

封装常用的ADB命令，提供统一的接口和结构化返回结果。
"""

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple, Union


@dataclass
class AdbResult:
    """
    ADB命令执行结果
    
    Attributes:
        success: 命令是否执行成功
        output: 命令输出内容
        error: 错误信息（如果失败）
        return_code: 命令返回码
    """
    success: bool
    output: str
    error: Optional[str] = None
    return_code: int = 0


@dataclass
class DeviceInfo:
    """
    设备信息
    
    Attributes:
        device_id: 设备序列号
        status: 设备状态 (offline/device/no permissions)
        is_emulator: 是否为模拟器
    """
    device_id: str
    status: str
    is_emulator: bool = False


class AdbManager:
    """
    ADB管理器类
    
    封装ADB命令，提供统一的接口、异常处理和结构化返回。
    """

    def __init__(self, adb_path: str = 'adb', timeout: int = 30):
        """
        初始化ADB管理器
        
        Args:
            adb_path: ADB工具路径，默认为系统PATH中的'adb'
            timeout: 命令超时时间（秒），默认30秒
        """
        self.adb_path = adb_path
        self.timeout = timeout
        self.logger = logging.getLogger('perf_test')

    def _execute_command(self, command: List[str]) -> AdbResult:
        """
        执行ADB命令（内部方法）
        
        Args:
            command: 命令列表
            
        Returns:
            AdbResult对象，包含执行结果
        """
        self.logger.debug(f'执行ADB命令: {" ".join(command)}')
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            if result.returncode == 0:
                return AdbResult(
                    success=True,
                    output=result.stdout.strip(),
                    return_code=result.returncode
                )
            else:
                error_msg = result.stderr.strip() or result.stdout.strip()
                self.logger.error(f'ADB命令执行失败: {error_msg}')
                return AdbResult(
                    success=False,
                    output=result.stdout.strip(),
                    error=error_msg,
                    return_code=result.returncode
                )
                
        except subprocess.TimeoutExpired:
            error_msg = f'ADB命令执行超时（{self.timeout}秒）'
            self.logger.error(error_msg)
            return AdbResult(
                success=False,
                output='',
                error=error_msg,
                return_code=-1
            )
        except FileNotFoundError:
            error_msg = f'ADB工具未找到，请检查ADB路径: {self.adb_path}'
            self.logger.error(error_msg)
            return AdbResult(
                success=False,
                output='',
                error=error_msg,
                return_code=-2
            )
        except Exception as e:
            error_msg = f'ADB命令执行异常: {str(e)}'
            self.logger.error(error_msg)
            return AdbResult(
                success=False,
                output='',
                error=error_msg,
                return_code=-3
            )

    def get_devices(self) -> Tuple[List[DeviceInfo], AdbResult]:
        """
        获取已连接的设备列表
        
        Returns:
            元组：(设备信息列表, AdbResult对象)
        """
        command = [self.adb_path, 'devices', '-l']
        result = self._execute_command(command)
        
        devices = []
        
        if result.success and result.output:
            lines = result.output.strip().split('\n')
            # 跳过标题行
            for line in lines[1:]:
                line = line.strip()
                if line:
                    parts = line.split()
                    if len(parts) >= 2:
                        device_id = parts[0]
                        status = parts[1]
                        is_emulator = device_id.startswith('emulator-') or \
                                    'product:sdk_gphone' in line or \
                                    'model:Android_SDK' in line
                        
                        devices.append(DeviceInfo(
                            device_id=device_id,
                            status=status,
                            is_emulator=is_emulator
                        ))
            
            self.logger.info(f'发现 {len(devices)} 台设备')
        
        return devices, result

    def shell(self, command: str, device_id: Optional[str] = None) -> AdbResult:
        """
        执行ADB Shell命令
        
        Args:
            command: 要执行的shell命令
            device_id: 目标设备ID，None表示使用默认设备
            
        Returns:
            AdbResult对象
        """
        cmd = [self.adb_path]
        
        if device_id:
            cmd.extend(['-s', device_id])
        
        cmd.extend(['shell', command])
        
        return self._execute_command(cmd)

    def pull(self, remote_path: str, local_path: str, 
             device_id: Optional[str] = None) -> AdbResult:
        """
        从设备拉取文件到本地
        
        Args:
            remote_path: 设备上的文件路径
            local_path: 本地目标路径
            device_id: 目标设备ID，None表示使用默认设备
            
        Returns:
            AdbResult对象
        """
        cmd = [self.adb_path]
        
        if device_id:
            cmd.extend(['-s', device_id])
        
        cmd.extend(['pull', remote_path, local_path])
        
        result = self._execute_command(cmd)
        
        if result.success:
            self.logger.info(f'文件拉取成功: {remote_path} -> {local_path}')
        
        return result

    def push(self, local_path: str, remote_path: str,
             device_id: Optional[str] = None) -> AdbResult:
        """
        推送本地文件到设备
        
        Args:
            local_path: 本地文件路径
            remote_path: 设备上的目标路径
            device_id: 目标设备ID，None表示使用默认设备
            
        Returns:
            AdbResult对象
        """
        # 检查本地文件是否存在
        if not Path(local_path).exists():
            error_msg = f'本地文件不存在: {local_path}'
            self.logger.error(error_msg)
            return AdbResult(
                success=False,
                output='',
                error=error_msg,
                return_code=-4
            )
        
        cmd = [self.adb_path]
        
        if device_id:
            cmd.extend(['-s', device_id])
        
        cmd.extend(['push', local_path, remote_path])
        
        result = self._execute_command(cmd)
        
        if result.success:
            self.logger.info(f'文件推送成功: {local_path} -> {remote_path}')
        
        return result

    def get_device_property(self, property_name: str, 
                           device_id: Optional[str] = None) -> Optional[str]:
        """
        获取设备属性
        
        Args:
            property_name: 属性名称（如 ro.product.model）
            device_id: 目标设备ID，None表示使用默认设备
            
        Returns:
            属性值，如果获取失败返回None
        """
        result = self.shell(f'getprop {property_name}', device_id)
        
        if result.success and result.output:
            return result.output.strip()
        
        return None

    def get_device_model(self, device_id: Optional[str] = None) -> Optional[str]:
        """
        获取设备型号
        
        Args:
            device_id: 目标设备ID，None表示使用默认设备
            
        Returns:
            设备型号，如果获取失败返回None
        """
        return self.get_device_property('ro.product.model', device_id)

    def get_android_version(self, device_id: Optional[str] = None) -> Optional[str]:
        """
        获取Android版本号
        
        Args:
            device_id: 目标设备ID，None表示使用默认设备
            
        Returns:
            Android版本号，如果获取失败返回None
        """
        return self.get_device_property('ro.build.version.release', device_id)

    def is_device_connected(self, device_id: Optional[str] = None) -> bool:
        """
        检查设备是否连接
        
        Args:
            device_id: 目标设备ID，None表示检查是否有任何设备连接
            
        Returns:
            True表示设备已连接，False表示未连接
        """
        devices, _ = self.get_devices()
        
        if device_id:
            return any(d.device_id == device_id and d.status == 'device' for d in devices)
        else:
            return any(d.status == 'device' for d in devices)


def main():
    """
    ADB管理器演示示例
    """
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 创建ADB管理器实例
    adb_manager = AdbManager()
    
    print('=' * 60)
    print('ADB管理器演示')
    print('=' * 60)
    
    # 1. 获取设备列表
    print('\n1. 获取设备列表:')
    devices, result = adb_manager.get_devices()
    
    if result.success:
        if devices:
            for i, device in enumerate(devices, 1):
                print(f'  {i}. 设备ID: {device.device_id}')
                print(f'     状态: {device.status}')
                print(f'     是否模拟器: {device.is_emulator}')
                
                # 获取设备详细信息
                model = adb_manager.get_device_model(device.device_id)
                android_version = adb_manager.get_android_version(device.device_id)
                print(f'     设备型号: {model}')
                print(f'     Android版本: {android_version}')
        else:
            print('  未发现任何设备')
    else:
        print(f'  获取设备列表失败: {result.error}')
    
    # 2. 执行shell命令示例
    if devices and any(d.status == 'device' for d in devices):
        device_id = devices[0].device_id
        print(f'\n2. 在设备 {device_id} 上执行shell命令:')
        
        # 获取CPU信息
        result = adb_manager.shell('cat /proc/cpuinfo | head -5', device_id)
        if result.success:
            print('   CPU信息:')
            for line in result.output.split('\n')[:3]:
                print(f'     {line}')
        else:
            print(f'   获取CPU信息失败: {result.error}')
        
        # 获取内存信息
        result = adb_manager.shell('free -m | grep Mem', device_id)
        if result.success:
            print('   内存信息:')
            print(f'     {result.output}')
        else:
            print(f'   获取内存信息失败: {result.error}')
    
    # 3. 检查设备连接状态
    print('\n3. 设备连接状态检查:')
    if devices:
        for device in devices:
            connected = adb_manager.is_device_connected(device.device_id)
            print(f'  设备 {device.device_id}: {"已连接" if connected else "未连接"}')
    else:
        print('  无可用设备')
    
    print('\n' + '=' * 60)
    print('演示完成')
    print('=' * 60)


if __name__ == '__main__':
    main()
