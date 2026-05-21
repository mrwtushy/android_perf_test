"""
核心功能验证测试脚本
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_imports():
    """测试模块导入"""
    print("=== 测试模块导入 ===")
    
    # 测试核心异常模块
    from core.exceptions import (
        SeverityLevel,
        ErrorCode,
        PerfTestError,
        DomainError,
        ValidationError,
        ConfigurationError,
        InfrastructureError,
        AdbError,
        DeviceError,
        ApplicationError,
        CollectorError,
        MonkeyError,
        ReportError,
        ServiceError,
        handle_errors,
        ThreadExceptionHandler,
        reraise_with_context
    )
    print("✓ core.exceptions 导入成功")
    
    # 测试配置模块
    from config.config_loader import ConfigLoader
    from config.config_validator import ConfigValidator
    print("✓ config 模块导入成功")
    
    # 测试采集器模块
    from collector.base_collector import BaseCollector
    print("✓ collector.base_collector 导入成功")
    
    # 测试服务模块
    from service.collector_service import CollectorService
    print("✓ service.collector_service 导入成功")
    
    # 测试控制器模块
    from controller.test_controller import TestController
    print("✓ controller.test_controller 导入成功")
    
    print("\n=== 所有模块导入测试通过 ===")


def test_exception_hierarchy():
    """测试异常层级结构"""
    print("\n=== 测试异常层级 ===")
    
    from core.exceptions import (
        SeverityLevel,
        ErrorCode,
        PerfTestError,
        DomainError,
        ValidationError,
        ConfigurationError,
        InfrastructureError,
        AdbError,
        DeviceError,
        ApplicationError,
        CollectorError,
        MonkeyError,
        ReportError,
        ServiceError
    )
    
    # 测试继承关系
    assert issubclass(DomainError, PerfTestError)
    assert issubclass(InfrastructureError, PerfTestError)
    assert issubclass(ApplicationError, PerfTestError)
    assert issubclass(ValidationError, DomainError)
    assert issubclass(ConfigurationError, DomainError)
    assert issubclass(AdbError, InfrastructureError)
    assert issubclass(DeviceError, InfrastructureError)
    assert issubclass(CollectorError, ApplicationError)
    assert issubclass(MonkeyError, ApplicationError)
    assert issubclass(ReportError, ApplicationError)
    assert issubclass(ServiceError, ApplicationError)
    print("✓ 异常继承关系正确")
    
    # 测试枚举值
    assert len(list(SeverityLevel)) == 4
    assert len(list(ErrorCode)) > 0
    print("✓ 枚举值正常")
    
    print("=== 异常层级测试通过 ===")


def test_exception_behavior():
    """测试异常行为"""
    print("\n=== 测试异常行为 ===")
    
    from core.exceptions import (
        SeverityLevel,
        ErrorCode,
        PerfTestError,
        AdbError,
        DeviceError
    )
    
    # 测试基本异常属性
    exc = PerfTestError(
        message="test message",
        error_code=ErrorCode.UNKNOWN_ERROR,
        module="test_module",
        retryable=True,
        severity=SeverityLevel.HIGH
    )
    
    assert exc.message == "test message"
    assert exc.error_code == ErrorCode.UNKNOWN_ERROR
    assert exc.module == "test_module"
    assert exc.retryable is True
    assert exc.severity == SeverityLevel.HIGH
    print("✓ 基本异常属性正常")
    
    # 测试异常序列化
    result = exc.to_dict()
    assert result["error_code"] == "UNK-0001"
    assert result["message"] == "test message"
    assert result["module"] == "test_module"
    assert result["retryable"] is True
    assert result["severity"] == "high"
    print("✓ 异常序列化正常")
    
    # 测试异常链
    inner_exc = ValueError("inner error")
    exc = AdbError(message="outer error", cause=inner_exc)
    assert exc.cause is inner_exc
    assert exc.__cause__ is inner_exc
    print("✓ 异常链保留正常")
    
    # 测试设备异常
    device_exc = DeviceError(message="device offline", device_id="emulator-5554")
    assert device_exc.device_id == "emulator-5554"
    assert "emulator-5554" in str(device_exc)
    print("✓ 设备异常正常")
    
    print("=== 异常行为测试通过 ===")


def test_config_validator():
    """测试配置验证器"""
    print("\n=== 测试配置验证器 ===")
    
    from config.config_validator import ConfigValidator
    
    validator = ConfigValidator()
    
    # 测试正常配置
    config = {
        'monkey': {
            'package': 'com.example.app',
            'count': 10000,
            'throttle': 100
        },
        'device': {},
        'collectors': {},
        'global': {}
    }
    
    validated = validator.validate(config)
    assert validated['monkey']['package'] == 'com.example.app'
    assert validated['monkey']['count'] == 10000
    print("✓ 配置验证正常")
    
    # 测试缺少必需参数
    try:
        validator.validate_monkey_config({'count': 1000})
        assert False, "应该抛出异常"
    except ValueError as e:
        assert 'package' in str(e)
        print("✓ 缺少必需参数检测正常")
    
    print("=== 配置验证器测试通过 ===")


def test_collector_service():
    """测试采集服务"""
    print("\n=== 测试采集服务 ===")
    
    from service.collector_service import CollectorService
    
    # 测试导入正常
    print("✓ CollectorService 导入成功")
    
    # 测试方法存在
    assert hasattr(CollectorService, 'start_collection')
    assert hasattr(CollectorService, 'stop_collection')
    assert hasattr(CollectorService, 'check_health')
    assert hasattr(CollectorService, 'get_running_collectors')
    assert hasattr(CollectorService, 'get_uptime')
    print("✓ CollectorService 方法存在")
    
    print("=== 采集服务测试通过 ===")


def main():
    """主测试函数"""
    print("=" * 60)
    print("       核心功能验证测试")
    print("=" * 60)
    
    try:
        test_imports()
        test_exception_hierarchy()
        test_exception_behavior()
        test_config_validator()
        test_collector_service()
        
        print("\n" + "=" * 60)
        print("        所有测试通过 ✓")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
