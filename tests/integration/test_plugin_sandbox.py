"""Tests for plugin sandbox."""

from __future__ import annotations

import pytest
from dml_nexus.plugins.sandbox import (
    LightweightSandbox,
    SandboxResult,
    create_sandbox,
    EnterpriseSandbox,
)


class TestLightweightSandbox:
    """Test lightweight sandbox."""

    def test_sandbox_creation(self) -> None:
        """Test sandbox creation."""
        sandbox = LightweightSandbox()
        assert sandbox is not None
        assert sandbox.strict_mode is False

    def test_sandbox_strict_mode(self) -> None:
        """Test sandbox in strict mode."""
        sandbox = LightweightSandbox(strict_mode=True)
        assert sandbox.strict_mode is True

    def test_execute_simple_code(self) -> None:
        """Test executing simple code."""
        sandbox = LightweightSandbox()
        code = "result = 42"
        
        result = sandbox.execute(code)
        
        assert result.success is True
        assert result.result == 42
        assert result.error is None

    def test_execute_with_variables(self) -> None:
        """Test executing code with variables."""
        sandbox = LightweightSandbox()
        code = """
x = 10
y = 20
result = x + y
"""
        result = sandbox.execute(code)
        
        assert result.success is True
        assert result.result == 30

    def test_execute_with_globals(self) -> None:
        """Test executing code with global variables."""
        sandbox = LightweightSandbox()
        code = "result = input_value * 2"
        globals_dict = {"input_value": 21}
        
        result = sandbox.execute(code, globals_dict=globals_dict)
        
        assert result.success is True
        assert result.result == 42

    def test_execute_timeout(self) -> None:
        """Test execution timeout."""
        sandbox = LightweightSandbox()
        # Infinite loop
        code = "while True: pass"
        
        result = sandbox.execute(code, timeout=1.0)
        
        assert result.success is False
        assert "timeout" in result.error.lower()
        assert result.exit_code == -1

    def test_execute_exception(self) -> None:
        """Test exception handling."""
        sandbox = LightweightSandbox()
        code = "raise ValueError('test error')"
        
        result = sandbox.execute(code)
        
        assert result.success is False
        assert "ValueError" in result.error
        assert "test error" in result.error

    def test_execute_stdout_capture(self) -> None:
        """Test stdout capture."""
        sandbox = LightweightSandbox()
        code = "print('Hello from sandbox')"
        
        result = sandbox.execute(code)
        
        assert result.success is True
        assert "Hello from sandbox" in result.stdout

    def test_execute_stderr_capture(self) -> None:
        """Test stderr capture."""
        sandbox = LightweightSandbox()
        code = "import sys; print('Error message', file=sys.stderr)"
        
        result = sandbox.execute(code)
        
        assert result.success is True
        assert "Error message" in result.stderr

    def test_validate_imports_allowed(self) -> None:
        """Test validating allowed imports."""
        sandbox = LightweightSandbox()
        imports = ["import os", "import sys", "import json"]
        
        is_valid, error = sandbox.validate_imports(imports)
        
        assert is_valid is True
        assert error == ""

    def test_validate_imports_denied(self) -> None:
        """Test validating denied imports."""
        sandbox = LightweightSandbox()
        imports = ["import subprocess", "import socket"]
        
        is_valid, error = sandbox.validate_imports(imports)
        
        assert is_valid is False
        assert "not allowed" in error.lower()

    def test_validate_imports_strict_mode(self) -> None:
        """Test import validation in strict mode."""
        sandbox = LightweightSandbox(strict_mode=True)
        # os is allowed, but random_module is not in whitelist
        imports = ["import random_module"]
        
        is_valid, error = sandbox.validate_imports(imports)
        
        assert is_valid is False
        assert "whitelist" in error.lower()

    def test_create_sandbox_factory(self) -> None:
        """Test sandbox factory function."""
        # Default (lightweight)
        sandbox = create_sandbox(enterprise=False)
        assert isinstance(sandbox, LightweightSandbox)
        
        # Enterprise (falls back to lightweight if RestrictedPython not installed)
        enterprise_sandbox = create_sandbox(enterprise=True)
        # Should be either EnterpriseSandbox or LightweightSandbox (fallback)
        assert isinstance(enterprise_sandbox, (EnterpriseSandbox, LightweightSandbox))


class TestSandboxResult:
    """Test sandbox result dataclass."""

    def test_result_success(self) -> None:
        """Test successful result."""
        result = SandboxResult(
            success=True,
            result=42,
            error=None,
            exit_code=0,
        )
        
        assert result.success is True
        assert result.result == 42
        assert result.error is None
        assert result.exit_code == 0

    def test_result_failure(self) -> None:
        """Test failed result."""
        result = SandboxResult(
            success=False,
            result=None,
            error="Test error",
            exit_code=1,
        )
        
        assert result.success is False
        assert result.result is None
        assert result.error == "Test error"
        assert result.exit_code == 1

    def test_result_with_duration(self) -> None:
        """Test result with duration."""
        result = SandboxResult(
            success=True,
            result="test",
            duration_ms=150.5,
        )
        
        assert result.duration_ms == 150.5

    def test_result_with_output(self) -> None:
        """Test result with stdout/stderr."""
        result = SandboxResult(
            success=True,
            result=None,
            stdout="Output message",
            stderr="Error message",
        )
        
        assert result.stdout == "Output message"
        assert result.stderr == "Error message"


__all__ = ["TestLightweightSandbox", "TestSandboxResult"]
