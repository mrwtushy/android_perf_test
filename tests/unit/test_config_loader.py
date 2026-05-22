"""
配置加载器测试

测试重点：
1. 配置文件加载
2. 配置验证
3. 配置值获取
4. 异常处理
5. 边界条件
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import yaml

from config.config_loader import ConfigLoader
from config.config_validator import ConfigValidator


class TestConfigLoaderBasic:
    """测试配置加载器基本功能"""

    def test_config_loader_initialization(self):
        """测试配置加载器初始化"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            loader = ConfigLoader(str(config_path))

            assert loader.config_path == config_path
            assert loader.config == {}
            assert isinstance(loader.validator, ConfigValidator)

    def test_load_config_file(self):
        """测试加载配置文件"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            config_content = {
                "monkey": {
                    "package": "com.example.app",
                    "count": 10000,
                    "throttle": 100
                },
                "device": {},
                "collectors": {},
                "global": {}
            }

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config_content, f)

            loader = ConfigLoader(str(config_path))
            config = loader.load()

            assert "monkey" in config
            assert config["monkey"]["package"] == "com.example.app"
            assert config["monkey"]["count"] == 10000

    def test_load_nonexistent_file(self):
        """测试加载不存在的配置文件"""
        loader = ConfigLoader("nonexistent.yaml")

        with pytest.raises(FileNotFoundError):
            loader.load()

    def test_load_invalid_yaml(self):
        """测试加载无效的YAML文件"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"

            with open(config_path, "w", encoding="utf-8") as f:
                f.write("invalid: [yaml: file")

            loader = ConfigLoader(str(config_path))

            with pytest.raises(yaml.YAMLError):
                loader.load()


class TestConfigLoaderGet:
    """测试配置获取功能"""

    def test_get_simple_key(self):
        """测试获取简单配置键"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            config_content = {
                "monkey": {
                    "package": "com.example.app",
                    "count": 10000
                }
            }

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config_content, f)

            loader = ConfigLoader(str(config_path))
            loader.load()

            value = loader.get("monkey.package")
            assert value == "com.example.app"

    def test_get_nested_key(self):
        """测试获取嵌套配置键（采集器配置）"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            config_content = {
                "monkey": {
                    "package": "com.example.app",
                    "count": 10000
                },
                "device": {
                    "device_id": "emulator-5554"
                },
                "collectors": {
                    "cpu": {
                        "enabled": True,
                        "interval": 500
                    }
                },
                "global": {}
            }

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config_content, f)

            loader = ConfigLoader(str(config_path))
            loader.load()

            value = loader.get("collectors.cpu.interval")
            assert value == 500

    def test_get_with_default(self):
        """测试获取不存在的键时使用默认值"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            config_content = {
                "monkey": {
                    "package": "com.example.app",
                    "count": 10000
                },
                "device": {},
                "collectors": {},
                "global": {}
            }

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config_content, f)

            loader = ConfigLoader(str(config_path))
            loader.load()

            value = loader.get("monkey.nonexistent", "default_value")
            assert value == "default_value"


class TestConfigLoaderValidation:
    """测试配置验证"""

    def test_config_validation(self):
        """测试配置验证功能"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            config_content = {
                "monkey": {
                    "package": "com.example.app",
                    "count": 10000
                },
                "device": {},
                "collectors": {},
                "global": {}
            }

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config_content, f)

            loader = ConfigLoader(str(config_path))
            config = loader.load()

            # 验证默认值被添加
            assert "throttle" in config["monkey"]
            assert config["monkey"]["throttle"] == 100


class TestConfigLoaderEdgeCases:
    """测试边界条件"""

    def test_empty_config(self):
        """测试空配置文件"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"

            with open(config_path, "w", encoding="utf-8") as f:
                f.write("")

            loader = ConfigLoader(str(config_path))

            with pytest.raises(AttributeError):
                loader.load()

    def test_missing_required_fields(self):
        """测试缺少必需字段"""
        with TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "config.yaml"
            config_content = {
                "monkey": {
                    "count": 10000
                },
                "device": {},
                "collectors": {},
                "global": {}
            }

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config_content, f)

            loader = ConfigLoader(str(config_path))

            with pytest.raises(ValueError):
                loader.load()
