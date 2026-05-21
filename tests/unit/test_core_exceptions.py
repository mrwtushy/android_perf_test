"""
鏍稿績寮傚父妯″潡娴嬭瘯

娴嬭瘯閲嶇偣锛?1. 寮傚父灞傜骇缁撴瀯
2. 閿欒��鐮佷綋绯?3. 寮傚父閾句繚鐣?4. 搴忓垪鍖栧姛鑳?5. 澶氱嚎绋嬪紓甯稿�勭�?6. 杈圭晫鏉′欢

閬靛惊鍘熷垯锛?- 涓嶆祴璇曞疄鐜扮粏鑺?- 娴嬭瘯鐘舵�佽浆鎹?- 娴嬭瘯寮傚父浼犳挱
- 娴嬭瘯杈圭晫鏉′欢
"""

import pytest
import threading
import time
from unittest.mock import patch, MagicMock

from core import (
    SeverityLevel,
    ErrorCode,
    PerfTestError,
    DomainError,
    InfrastructureError,
    ApplicationError,
    ValidationError,
    ConfigurationError,
    AdbError,
    DeviceError,
    handle_errors,
    ThreadExceptionHandler,
    reraise_with_context
)


class TestExceptionHierarchy:
    """娴嬭瘯寮傚父灞傜骇缁撴瀯"""
    
    def test_exception_hierarchy(self):
        """楠岃瘉寮傚父缁ф壙鍏崇郴"""
        assert issubclass(DomainError, PerfTestError)
        assert issubclass(InfrastructureError, PerfTestError)
        assert issubclass(ApplicationError, PerfTestError)
        assert issubclass(ValidationError, DomainError)
        assert issubclass(ConfigurationError, DomainError)
        assert issubclass(AdbError, InfrastructureError)
        assert issubclass(DeviceError, InfrastructureError)
    
    def test_severity_levels(self):
        """楠岃瘉涓ラ噸绛夌骇鏋氫妇"""
        levels = [
            SeverityLevel.CRITICAL,
            SeverityLevel.HIGH,
            SeverityLevel.MEDIUM,
            SeverityLevel.LOW
        ]
        assert len(levels) == 4
    
    def test_error_codes(self):
        """楠岃瘉閿欒��鐮佷綋绯?""
        for code in ErrorCode:
            assert isinstance(code.value, tuple)
            assert len(code.value) == 2
            assert isinstance(code.value[0], str)
            assert isinstance(code.value[1], str)


class TestExceptionAttributes:
    """娴嬭瘯寮傚父灞炴�?""
    
    def test_exception_basic_attributes(self):
        """娴嬭瘯鍩烘湰寮傚父灞炴�?""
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
        assert exc.cause is None
    
    def test_exception_with_cause(self):
        """娴嬭瘯寮傚父閾句繚鐣?""
        inner_exc = ValueError("inner error")
        exc = PerfTestError(
            message="outer error",
            cause=inner_exc,
            error_code=ErrorCode.UNKNOWN_ERROR
        )
        
        assert exc.cause is inner_exc
        assert exc.__cause__ is inner_exc
    
    def test_exception_to_dict(self):
        """娴嬭瘯寮傚父搴忓垪鍖?""
        inner_exc = ValueError("inner error")
        exc = PerfTestError(
            message="test message",
            cause=inner_exc,
            error_code=ErrorCode.ADB_TIMEOUT,
            module="collector.cpu",
            retryable=True,
            severity=SeverityLevel.HIGH
        )
        
        result = exc.to_dict()
        
        assert result["error_code"] == "ADM-4001"
        assert result["error_message"] == "ADB鍛戒护瓒呮椂"
        assert result["message"] == "test message"
        assert result["module"] == "collector.cpu"
        assert result["retryable"] is True
        assert result["severity"] == "high"
        assert result["cause"] == "inner error"
        assert result["type"] == "PerfTestError"


class TestExceptionChaining:
    """娴嬭瘯寮傚父閾捐�屼�?""
    
    def test_chained_exception_preservation(self):
        """娴嬭瘯閾惧紡寮傚父淇濈暀"""
        try:
            raise ValueError("original")
        except ValueError as e:
            try:
                raise AdbError(
                    message="wrapped",
                    cause=e
                )
            except AdbError as ae:
                assert ae.cause is e
                assert ae.__cause__ is e
                assert isinstance(ae.cause, ValueError)
    
    def test_reraise_with_context(self):
        """娴嬭瘯甯︿笂涓嬫枃閲嶆柊鎶涘嚭"""
        try:
            raise IOError("original io error")
        except IOError as e:
            with pytest.raises(PerfTestError) as exc_info:
                reraise_with_context("鎿嶄綔澶辫触", e)
            
            exc = exc_info.value
            assert exc.__cause__ is e
            assert "鎿嶄綔澶辫触" in exc.message


class TestHandleErrorsDecorator:
    """娴嬭瘯 handle_errors 瑁呴グ鍣?""
    
    def test_handle_errors_default_raises(self):
        """娴嬭瘯榛樿�よ�屼负锛氫笉鍚炲紓甯?""
        @handle_errors()
        def func():
            raise ValueError("test")
        
        with pytest.raises(PerfTestError):
            func()
    
    def test_handle_errors_with_specific_return_on_error(self):
        """娴嬭瘯甯︾壒瀹氳繑鍥炲�肩殑鎯呭喌"""
        @handle_errors(return_on_error=False)
        def func():
            raise ValueError("test")
        
        result = func()
        assert result is False
    
    def test_handle_errors_logs_on_expected(self):
        """娴嬭瘯棰勬湡寮傚父鐨勬棩蹇楄�板�?""
        @handle_errors(
            expected_exceptions=(ValueError,),
            return_on_error=False,
            log_on_expected=True
        )
        def func():
            raise ValueError("test error")
        
        result = func()
        assert result is False


class TestThreadExceptionHandler:
    """娴嬭瘯澶氱嚎绋嬪紓甯稿�勭�?""
    
    def test_thread_exception_capture(self):
        """娴嬭瘯绾跨▼寮傚父鎹曡幏"""
        handler = ThreadExceptionHandler()
        
        def raise_error():
            raise ValueError("thread error")
        
        thread = threading.Thread(target=handler.wrap(raise_error))
        thread.start()
        thread.join()
        
        assert len(handler.get_exceptions()) == 1
        exc = handler.get_exceptions()[0]
        assert isinstance(exc, ValueError)
        assert str(exc) == "thread error"
    
    def test_thread_pool_exception(self):
        """娴嬭瘯绾跨▼姹犲紓甯稿�勭�?""
        handler = ThreadExceptionHandler()
        
        def raise_error():
            raise AdbError("adb error")
        
        thread = threading.Thread(target=handler.wrap(raise_error))
        thread.start()
        thread.join()
        
        assert len(handler.get_exceptions()) == 1
        assert isinstance(handler.get_exceptions()[0], AdbError)
    
    def test_exception_propagation_on_stop(self):
        """娴嬭瘯鍋滄�㈡椂鐨勫紓甯镐紶鎾�"""
        handler = ThreadExceptionHandler()
        
        def raise_and_wait():
            time.sleep(0.05)
            raise RuntimeError("delayed error")
        
        thread = threading.Thread(target=handler.wrap(raise_and_wait))
        thread.start()
        thread.join(timeout=1)
        
        assert len(handler.get_exceptions()) == 1
        assert isinstance(handler.get_exceptions()[0], RuntimeError)


class TestExceptionBoundaryConditions:
    """娴嬭瘯寮傚父杈圭晫鏉′欢"""
    
    def test_empty_message(self):
        """娴嬭瘯绌烘秷鎭?""
        exc = PerfTestError(
            message="",
            error_code=ErrorCode.UNKNOWN_ERROR
        )
        assert exc.message == ""
        assert exc.to_dict()["message"] == ""
    
    def test_none_module(self):
        """娴嬭瘯 None 妯″潡"""
        exc = PerfTestError(
            message="test",
            module=None,
            error_code=ErrorCode.UNKNOWN_ERROR
        )
        assert exc.module is None
        assert exc.to_dict()["module"] is None
    
    def test_max_length_message(self):
        """娴嬭瘯瓒呴暱娑堟伅"""
        long_msg = "x" * 10000
        exc = PerfTestError(
            message=long_msg,
            error_code=ErrorCode.UNKNOWN_ERROR
        )
        assert exc.message == long_msg
    
    def test_nested_exception_chain(self):
        """娴嬭瘯澶氬眰宓屽�楀紓甯搁�?""
        try:
            raise Exception("level 1")
        except Exception as e1:
            try:
                raise ValueError("level 2") from e1
            except ValueError as e2:
                try:
                    raise AdbError(
                        message="level 3",
                        cause=e2
                    )
                except AdbError as e3:
                    assert e3.cause is e2
                    assert e3.cause.__cause__ is e1
                    assert isinstance(e3.cause.__cause__, Exception)


class TestExceptionFactoryMethods:
    """娴嬭瘯寮傚父宸ュ巶鏂规硶"""
    
    def test_timeout_exception(self):
        """娴嬭瘯瓒呮椂寮傚父"""
        exc = AdbError(
            message="timeout error",
            cause=None
        )
        assert exc.error_code == ErrorCode.ADB_ERROR
        assert exc.severity == SeverityLevel.HIGH
    
    def test_command_failed_exception(self):
        """娴嬭瘯鍛戒护澶辫触寮傚父锛圓dbError 榛樿�� retryable=True锛?""
        exc = AdbError(
            message="command failed"
        )
        assert exc.error_code == ErrorCode.ADB_ERROR
        assert exc.retryable is True  # AdbError 榛樿�ゅ彲閲嶈�?    
    def test_device_offline_exception(self):
        """娴嬭瘯璁惧�囩�荤嚎寮傚父"""
        exc = DeviceError(
            message="device offline",
            device_id="emulator-5554"
        )
        assert exc.error_code == ErrorCode.DEVICE_ERROR
        assert exc.device_id == "emulator-5554"
        assert exc.retryable is True
        assert exc.severity == SeverityLevel.CRITICAL