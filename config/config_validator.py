"""
配置验证器

提供配置参数的验证和默认值管理。
"""

from typing import Any, Dict, Optional
import logging


class ConfigValidator:
    """
    配置验证器类

    负责验证配置参数的合法性，提供默认值和错误提示。
    """

    def __init__(self) -> None:
        self.logger: logging.Logger = logging.getLogger('perf_test')

    def validate_monkey_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证Monkey配置
        
        Args:
            config: Monkey配置字典
            
        Returns:
            验证后的配置字典
            
        Raises:
            ValueError: 配置参数不合法时抛出
        """
        defaults: Dict[str, Any] = {
            'package': '',
            'count': 10000,
            'throttle': 100,
            'seed': None,
            'pct_touch': 50,
            'pct_motion': 30,
            'pct_trackball': 10,
            'pct_nav': 5,
            'pct_syskeys': 5,
            'ignore_crashes': True,
            'ignore_timeouts': True,
            'ignore_security_exceptions': True,
            'monitor_native_crashes': True
        }
        
        monkey_config: Dict[str, Any] = config.get('monkey', {})
        validated: Dict[str, Any] = {}
        
        # 必需参数
        package: str = monkey_config.get('package', '')
        if not package:
            raise ValueError('Monkey配置: package是必需参数')
        validated['package'] = package
        
        # 事件数量
        count: int = monkey_config.get('count', defaults['count'])
        if not isinstance(count, int) or count <= 0:
            raise ValueError(f'Monkey配置: count必须是正整数，当前值: {count}')
        validated['count'] = count
        
        # 事件间隔
        throttle: int = monkey_config.get('throttle', defaults['throttle'])
        if not isinstance(throttle, int) or throttle < 0:
            raise ValueError(f'Monkey配置: throttle必须是非负整数，当前值: {throttle}')
        validated['throttle'] = throttle
        
        # 随机种子
        seed: Optional[int] = monkey_config.get('seed', defaults['seed'])
        if seed is not None and (not isinstance(seed, int) or seed < 0):
            raise ValueError(f'Monkey配置: seed必须是非负整数，当前值: {seed}')
        validated['seed'] = seed
        
        # 事件百分比验证（总和应接近100）
        pct_total: int = 0
        for pct_key in ['pct_touch', 'pct_motion', 'pct_trackball', 'pct_nav', 'pct_syskeys']:
            value: int = monkey_config.get(pct_key, defaults[pct_key])
            if not isinstance(value, int) or value < 0 or value > 100:
                raise ValueError(f'Monkey配置: {pct_key}必须是0-100的整数，当前值: {value}')
            validated[pct_key] = value
            pct_total += value
        
        if pct_total != 100:
            self.logger.warning(f'Monkey配置: 事件百分比总和为{pct_total}，建议调整为100')
        
        # 布尔参数
        for bool_key in ['ignore_crashes', 'ignore_timeouts', 'ignore_security_exceptions', 'monitor_native_crashes']:
            value: bool = monkey_config.get(bool_key, defaults[bool_key])
            validated[bool_key] = bool(value)
        
        return validated

    def validate_device_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证设备配置
        
        Args:
            config: 设备配置字典
            
        Returns:
            验证后的配置字典
        """
        device_config: Dict[str, Any] = config.get('device', {})
        validated: Dict[str, Any] = {}
        
        # 设备ID（可选）
        device_id: Optional[str] = device_config.get('device_id')
        if device_id is not None and not isinstance(device_id, str):
            raise ValueError(f'设备配置: device_id必须是字符串，当前值: {device_id}')
        validated['device_id'] = device_id
        
        # ADB路径
        adb_path: str = device_config.get('adb_path', 'adb')
        if not isinstance(adb_path, str):
            raise ValueError(f'设备配置: adb_path必须是字符串，当前值: {adb_path}')
        validated['adb_path'] = adb_path
        
        return validated

    def validate_collector_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证采集器配置
        
        Args:
            config: 采集器配置字典
            
        Returns:
            验证后的配置字典
        """
        collectors_config: Dict[str, Any] = config.get('collectors', {})
        validated: Dict[str, Any] = {}
        
        collector_names: list = ['cpu', 'memory', 'fps', 'logcat']
        
        for name in collector_names:
            collector: Dict[str, Any] = collectors_config.get(name, {})
            enabled: bool = collector.get('enabled', False)
            interval: int = collector.get('interval', 1000)
            
            if not isinstance(enabled, bool):
                enabled = bool(enabled)
            
            if not isinstance(interval, int) or interval < 100:
                self.logger.warning(f'{name}采集器: interval值{interval}过小，使用默认值1000ms')
                interval = 1000
            
            validated[name] = {
                'enabled': enabled,
                'interval': interval
            }
        
        return validated

    def validate_global_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证全局配置
        
        Args:
            config: 全局配置字典
            
        Returns:
            验证后的配置字典
        """
        global_config: Dict[str, Any] = config.get('global', {})
        validated: Dict[str, Any] = {}
        
        # 输出目录
        output_dir: str = global_config.get('output_dir', 'output')
        if not isinstance(output_dir, str):
            raise ValueError(f'全局配置: output_dir必须是字符串，当前值: {output_dir}')
        validated['output_dir'] = output_dir
        
        # 日志级别
        log_level: str = global_config.get('log_level', 'INFO').upper()
        valid_levels: list = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if log_level not in valid_levels:
            self.logger.warning(f'全局配置: log_level值{log_level}无效，使用默认值INFO')
            log_level = 'INFO'
        validated['log_level'] = log_level
        
        return validated

    def validate(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证完整配置
        
        Args:
            config: 完整配置字典
            
        Returns:
            验证后的配置字典
            
        Raises:
            ValueError: 配置不合法时抛出
        """
        self.logger.debug('开始验证配置')
        
        validated: Dict[str, Any] = {}
        
        # 验证各部分配置
        validated['monkey'] = self.validate_monkey_config(config)
        validated['device'] = self.validate_device_config(config)
        validated['collectors'] = self.validate_collector_config(config)
        validated['global'] = self.validate_global_config(config)
        
        self.logger.debug('配置验证完成')
        
        return validated
