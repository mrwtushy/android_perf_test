"""
配置加载器

负责加载和管理YAML配置文件，提供统一的配置访问接口。
"""

from typing import Any, Dict, Optional
import logging
from pathlib import Path

import yaml
from .config_validator import ConfigValidator


class ConfigLoader:
    """
    配置加载器类

    提供配置文件加载、验证和访问功能。
    """

    def __init__(self, config_path: str) -> None:
        """
        初始化配置加载器

        Args:
            config_path: 配置文件路径
        """
        self.config_path: Path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self.logger: logging.Logger = logging.getLogger('perf_test')
        self.validator: ConfigValidator = ConfigValidator()

    def load(self) -> Dict[str, Any]:
        """
        加载配置文件

        Returns:
            配置字典
        """
        if not self.config_path.exists():
            self.logger.error(f'配置文件不存在: {self.config_path}')
            raise FileNotFoundError(f'配置文件不存在: {self.config_path}')

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            self.logger.debug(f'配置文件加载成功: {self.config_path}')
            
            # 验证配置
            self.config = self.validator.validate(self.config)
            
            return self.config
        except yaml.YAMLError as e:
            self.logger.error(f'配置文件解析失败: {e}')
            raise
        except Exception as e:
            self.logger.error(f'配置文件加载失败: {e}')
            raise

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        """
        获取配置值，支持点路径

        Args:
            key: 配置键，支持点路径如 'monkey.count'
            default: 默认值

        Returns:
            配置值
        """
        keys: list = key.split('.')
        value: Any = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except KeyError:
            self.logger.warning(f'配置键不存在: {key}, 使用默认值: {default}')
            return default

    def validate(self) -> bool:
        """
        验证配置完整性

        Returns:
            验证是否通过
        """
        required_sections: list = ['global', 'adb', 'monkey', 'collectors', 'report', 'device']
        
        for section in required_sections:
            if section not in self.config:
                self.logger.error(f'配置缺少必要章节: {section}')
                raise ValueError(f'配置缺少必要章节: {section}')
        
        self.logger.debug('配置验证通过')
        return True

    def reload(self) -> None:
        """
        重新加载配置文件
        """
        self.config = {}
        self.load()
        self.logger.info('配置已重新加载')
