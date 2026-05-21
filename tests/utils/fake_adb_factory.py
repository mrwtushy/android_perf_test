"""
ADB Mock 响应工厂

提供统一的 ADB 命令响应模拟，支持各种场景的测试。

设计原则：
1. 协议化：所有 ADB 返回结构统一
2. 可扩展：支持添加新的命令响应
3. 可控：支持超时、异常输出、部分输出等场景
4. 可追踪：记录所有调用历史

支持场景：
- 正常响应
- 超时
- 格式异常输出
- 部分输出
- 慢速响应
- 命令失败
"""

from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
from enum import Enum
import time


class AdbResponseStatus(Enum):
    """ADB 响应状态"""
    SUCCESS = "success"
    FAILURE = "failure"
    TIMEOUT = "timeout"
    ERROR = "error"


@dataclass
class AdbResponse:
    """
    ADB 命令响应数据结构
    
    统一所有 ADB 命令的返回格式。
    """
    success: bool
    output: str
    error: str
    return_code: int
    duration_ms: int = 0
    
    @classmethod
    def success_response(cls, output: str, duration_ms: int = 0) -> 'AdbResponse':
        """创建成功响应"""
        return cls(
            success=True,
            output=output,
            error="",
            return_code=0,
            duration_ms=duration_ms
        )
    
    @classmethod
    def failure_response(cls, error: str, return_code: int = 1) -> 'AdbResponse':
        """创建失败响应"""
        return cls(
            success=False,
            output="",
            error=error,
            return_code=return_code
        )
    
    @classmethod
    def timeout_response(cls) -> 'AdbResponse':
        """创建超时响应"""
        return cls(
            success=False,
            output="",
            error="Command timeout",
            return_code=-1
        )
    
    @classmethod
    def slow_response(cls, output: str, delay_ms: int) -> 'AdbResponse':
        """创建慢速响应（模拟网络延迟）"""
        time.sleep(delay_ms / 1000.0)
        return cls.success_response(output, delay_ms)


class AdbCommandType(Enum):
    """ADB 命令类型"""
    SHELL = "shell"
    DEVICES = "devices"
    PULL = "pull"
    PUSH = "push"
    INSTALL = "install"
    UNINSTALL = "uninstall"


class FakeAdbResponseFactory:
    """
    ADB Mock 响应工厂
    
    提供各种 ADB 命令的模拟响应，支持测试各种场景。
    """
    
    def __init__(self):
        self._command_handlers: Dict[str, Callable] = {}
        self._call_history: list = []
        self._slow_mode: bool = False
        self._slow_delay_ms: int = 100
        
        # 注册默认命令处理器
        self._register_default_handlers()
    
    def _register_default_handlers(self) -> None:
        """注册默认的命令处理器"""
        # devices 命令
        self.register_handler("devices", self._handle_devices)
        
        # shell top 命令
        self.register_handler("top -m 1 -n 1", self._handle_top)
        
        # shell dumpsys meminfo 命令
        self.register_handler("dumpsys meminfo", self._handle_meminfo)
        
        # shell dumpsys gfxinfo 命令
        self.register_handler("dumpsys gfxinfo", self._handle_gfxinfo)
        
        # shell ps 命令
        self.register_handler("ps", self._handle_ps)
        
        # logcat 命令
        self.register_handler("logcat", self._handle_logcat)
    
    def register_handler(self, command_pattern: str, handler: Callable) -> None:
        """
        注册命令处理器
        
        Args:
            command_pattern: 命令模式（支持模糊匹配）
            handler: 处理函数，返回 AdbResponse
        """
        self._command_handlers[command_pattern] = handler
    
    def set_slow_mode(self, enabled: bool, delay_ms: int = 100) -> None:
        """
        设置慢速模式
        
        Args:
            enabled: 是否启用
            delay_ms: 延迟毫秒数
        """
        self._slow_mode = enabled
        self._slow_delay_ms = delay_ms
    
    def get_response(self, command: str, command_type: AdbCommandType = AdbCommandType.SHELL) -> AdbResponse:
        """
        获取命令响应
        
        Args:
            command: 命令字符串
            command_type: 命令类型
        
        Returns:
            AdbResponse 对象
        """
        # 记录调用历史
        self._call_history.append({
            'command': command,
            'command_type': command_type.value,
            'timestamp': time.time()
        })
        
        # 查找匹配的处理器
        for pattern, handler in self._command_handlers.items():
            if pattern in command:
                response = handler(command)
                # 如果启用慢速模式，添加延迟
                if self._slow_mode and response.success:
                    time.sleep(self._slow_delay_ms / 1000.0)
                    response.duration_ms += self._slow_delay_ms
                return response
        
        # 默认返回成功但无输出
        return AdbResponse.success_response("")
    
    def get_call_history(self) -> list:
        """获取调用历史"""
        return self._call_history
    
    def clear_history(self) -> None:
        """清空调用历史"""
        self._call_history = []
    
    # ==================== 默认命令处理器 ====================
    
    def _handle_devices(self, command: str) -> AdbResponse:
        """处理 devices 命令"""
        output = """List of devices attached
emulator-5554	device
emulator-5556	offline
"""
        return AdbResponse.success_response(output)
    
    def _handle_top(self, command: str) -> AdbResponse:
        """处理 top 命令"""
        output = """PID TID PR CPU% S VSZ RSS PCY UID Name
1234 5678 10 25.5 S 102400 51200 fg u0_a100 com.example.app
"""
        return AdbResponse.success_response(output)
    
    def _handle_meminfo(self, command: str) -> AdbResponse:
        """处理 dumpsys meminfo 命令"""
        output = """Applications Memory Usage (in Kilobytes):
Uptime: 1234567 Realtime: 1234567

** MEMINFO in pid 1234 [com.example.app] **
                   Pss  Private  Private  SwapPss     Heap     Heap     Heap
                 Total    Dirty    Clean    Dirty     Size    Alloc     Free
                ------   ------   ------   ------   ------   ------   ------
  Native Heap    12288     12280        8       64    24576    12288    12288
  Dalvik Heap     8192      8184        8       32    16384     8192     8192
        TOTAL    25600     24576      128      128    40960    20480    20480
"""
        return AdbResponse.success_response(output)
    
    def _handle_gfxinfo(self, command: str) -> AdbResponse:
        """处理 dumpsys gfxinfo 命令"""
        output = """Applications Graphics Acceleration Info:
Uptime: 1234567 Realtime: 1234567

** Graphics info for pid 1234 [com.example.app] **

Profile data in ms:
com.example.app/com.example.app.MainActivity/android.view.ViewRootImpl@12345678:
        Draw    Prepare  Process    Execute
        2.00    1.00     3.00       16.00
        2.50    1.50     2.50       15.00
        3.00    2.00     2.00       14.00
"""
        return AdbResponse.success_response(output)
    
    def _handle_ps(self, command: str) -> AdbResponse:
        """处理 ps 命令"""
        output = """USER     PID   PPID  VSIZE  RSS     WCHAN    PC         NAME
u0_a100  1234  1000  102400  51200  ffffffff 00000000 S com.example.app
"""
        return AdbResponse.success_response(output)
    
    def _handle_logcat(self, command: str) -> AdbResponse:
        """处理 logcat 命令（返回单行模拟数据）"""
        output = "01-01 12:00:00.000  1234  5678 I TestApp: Hello World\n"
        return AdbResponse.success_response(output)


# ==================== 异常场景工厂 ====================

class AdbErrorScenario:
    """
    ADB 异常场景工厂
    
    提供各种异常场景的响应生成器。
    """
    
    @staticmethod
    def create_timeout() -> AdbResponse:
        """创建超时响应"""
        return AdbResponse.timeout_response()
    
    @staticmethod
    def create_malformed_output() -> AdbResponse:
        """创建格式异常的输出（用于测试解析器健壮性）"""
        return AdbResponse.success_response(
            output="""PID TID PR CPU% S VSZ RSS
1234 5678 10 25.5 S 102400
51200 fg u0_a100
com.example.app
"""
        )
    
    @staticmethod
    def create_partial_output() -> AdbResponse:
        """创建不完整的输出（用于测试部分数据处理）"""
        return AdbResponse.success_response(
            output="PID TID PR CPU% S VSZ RSS PCY UID Name\n1234 5678 10"
        )
    
    @staticmethod
    def create_empty_output() -> AdbResponse:
        """创建空输出"""
        return AdbResponse.success_response(output="")
    
    @staticmethod
    def create_device_offline() -> AdbResponse:
        """创建设备离线响应"""
        return AdbResponse.failure_response(
            error="error: device offline",
            return_code=1
        )
    
    @staticmethod
    def create_permission_denied() -> AdbResponse:
        """创建权限不足响应"""
        return AdbResponse.failure_response(
            error="Permission denied",
            return_code=13
        )
    
    @staticmethod
    def create_command_not_found() -> AdbResponse:
        """创建命令不存在响应"""
        return AdbResponse.failure_response(
            error="/system/bin/sh: top: not found",
            return_code=127
        )


__all__ = [
    'AdbResponseStatus',
    'AdbResponse',
    'AdbCommandType',
    'FakeAdbResponseFactory',
    'AdbErrorScenario'
]