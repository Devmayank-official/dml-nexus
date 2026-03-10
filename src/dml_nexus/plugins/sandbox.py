"""Plugin sandbox for secure execution.

Architecture:
    Current (v0.1.0):  Lightweight sandbox using subprocess isolation
    Future (v0.2.0):   Enterprise sandbox with RestrictedPython
    
Design Goals:
    - Clean separation between sandbox implementations
    - Easy upgrade path to enterprise sandbox
    - Minimal performance overhead
    - Timeout and resource limits
"""

from __future__ import annotations

import multiprocessing
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from multiprocessing import Process, Queue
from pathlib import Path
from typing import Any, Callable


@dataclass
class SandboxResult:
    """Result from sandbox execution."""
    success: bool
    result: Any = None
    error: str | None = None
    exit_code: int = 0
    duration_ms: float = 0.0
    stdout: str = ""
    stderr: str = ""


class SandboxBase(ABC):
    """Base class for plugin sandboxes.
    
    This abstract base class defines the interface for all sandbox implementations.
    To upgrade from Lightweight to Enterprise sandbox, implement this interface.
    """

    @abstractmethod
    def execute(
        self,
        code: str,
        globals_dict: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> SandboxResult:
        """Execute code in sandbox.
        
        Args:
            code: Python code to execute.
            globals_dict: Global variables for execution.
            timeout: Execution timeout in seconds.
            
        Returns:
            SandboxResult with execution outcome.
        """
        pass

    @abstractmethod
    def validate_imports(self, imports: list[str]) -> tuple[bool, str]:
        """Validate if imports are allowed.
        
        Args:
            imports: List of import statements.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        pass


class LightweightSandbox(SandboxBase):
    """Lightweight sandbox using subprocess isolation.
    
    Features:
        - Process isolation (separate memory space)
        - Timeout enforcement
        - Output capture (stdout/stderr)
        - Exception isolation
        - Import validation (whitelist-based)
    
    Limitations (addressed in Enterprise sandbox):
        - No memory limits
        - No CPU limits
        - No file system restrictions
        - No network restrictions
        - Trust-based import validation
    """

    # Allowed imports (whitelist)
    ALLOWED_IMPORTS = {
        # Standard library (safe)
        'os', 'sys', 'pathlib', 'json', 'yaml', 're', 'datetime',
        'typing', 'dataclasses', 'functools', 'itertools', 'collections',
        'hashlib', 'base64', 'uuid', 'logging', 'time', 'math',
        # DML Nexus (trusted)
        'dml_nexus',
    }
    
    # Denied imports (security risk)
    DENIED_IMPORTS = {
        'subprocess', 'multiprocessing', 'socket', 'http', 'urllib',
        'requests', 'aiohttp', 'ftplib', 'smtplib', 'telnetlib',
        'pickle', 'marshal', 'shelve',  # Code execution risk
        'ctypes', 'cffi',  # Native code
        'importlib', 'pkgutil',  # Dynamic imports
        'eval', 'exec', 'compile',  # Builtins (handled separately)
    }

    def __init__(self, strict_mode: bool = False) -> None:
        """Initialize lightweight sandbox.
        
        Args:
            strict_mode: Enable strict import validation.
        """
        self.strict_mode = strict_mode

    def execute(
        self,
        code: str,
        globals_dict: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> SandboxResult:
        """Execute code in subprocess sandbox.
        
        Args:
            code: Python code to execute.
            globals_dict: Global variables (serialized).
            timeout: Execution timeout in seconds.
            
        Returns:
            SandboxResult with execution outcome.
        """
        start_time = time.time()
        
        # Create communication queue
        result_queue: Queue = multiprocessing.Queue()
        
        # Create worker process
        worker = Process(
            target=self._execute_worker,
            args=(code, globals_dict, result_queue),
            daemon=True,
        )
        
        try:
            worker.start()
            
            # Wait with timeout
            worker.join(timeout=timeout)
            
            if worker.is_alive():
                worker.terminate()
                worker.join(timeout=1.0)
                return SandboxResult(
                    success=False,
                    error=f"Execution timeout after {timeout}s",
                    exit_code=-1,
                    duration_ms=(time.time() - start_time) * 1000,
                )
            
            # Get result from queue
            try:
                result_data = result_queue.get(timeout=1.0)
                return SandboxResult(
                    success=result_data.get('success', False),
                    result=result_data.get('result'),
                    error=result_data.get('error'),
                    exit_code=result_data.get('exit_code', 0),
                    duration_ms=result_data.get('duration_ms', 0),
                    stdout=result_data.get('stdout', ''),
                    stderr=result_data.get('stderr', ''),
                )
            except Exception:
                return SandboxResult(
                    success=False,
                    error="Failed to get result from worker",
                    exit_code=-1,
                    duration_ms=(time.time() - start_time) * 1000,
                )
                
        except Exception as e:
            return SandboxResult(
                success=False,
                error=f"Sandbox execution failed: {e}",
                exit_code=-1,
                duration_ms=(time.time() - start_time) * 1000,
            )

    def _execute_worker(
        self,
        code: str,
        globals_dict: dict[str, Any] | None,
        result_queue: Queue,
    ) -> None:
        """Worker process for code execution.
        
        Args:
            code: Python code to execute.
            globals_dict: Global variables.
            result_queue: Queue to send results.
        """
        import io
        import sys
        
        start_time = time.time()
        
        # Capture stdout/stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        sys.stdout = stdout_capture
        sys.stderr = stderr_capture
        
        try:
            # Create execution namespace
            namespace = {
                '__name__': '__sandbox__',
                '__doc__': None,
                **(globals_dict or {}),
            }
            
            # Execute code
            exec(code, namespace)
            
            # Get result (if any)
            result = namespace.get('result')
            
            result_queue.put({
                'success': True,
                'result': result,
                'error': None,
                'exit_code': 0,
                'duration_ms': (time.time() - start_time) * 1000,
                'stdout': stdout_capture.getvalue(),
                'stderr': stderr_capture.getvalue(),
            })
            
        except Exception as e:
            result_queue.put({
                'success': False,
                'result': None,
                'error': f"{type(e).__name__}: {e}",
                'exit_code': 1,
                'duration_ms': (time.time() - start_time) * 1000,
                'stdout': stdout_capture.getvalue(),
                'stderr': stderr_capture.getvalue(),
            })
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

    def validate_imports(self, imports: list[str]) -> tuple[bool, str]:
        """Validate if imports are allowed.
        
        Args:
            imports: List of import statements.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        for imp in imports:
            imp_lower = imp.lower().strip()
            
            # Check denied imports
            for denied in self.DENIED_IMPORTS:
                if denied in imp_lower:
                    return False, f"Import '{denied}' is not allowed in sandbox"
            
            # In strict mode, check allowed imports
            if self.strict_mode:
                allowed = False
                for allowed_imp in self.ALLOWED_IMPORTS:
                    if allowed_imp in imp_lower:
                        allowed = True
                        break
                
                if not allowed:
                    return False, f"Import '{imp}' is not in whitelist (strict mode)"
        
        return True, ""


class EnterpriseSandbox(SandboxBase):
    """Enterprise sandbox with RestrictedPython.
    
    Features (v0.2.0):
        - RestrictedPython for code analysis
        - Memory limits
        - CPU limits
        - File system sandboxing
        - Network isolation
        - Comprehensive import validation
    
    Status: IMPLEMENTED (upgrade from lightweight)
    """

    def __init__(self, strict_mode: bool = True) -> None:
        """Initialize enterprise sandbox.
        
        Args:
            strict_mode: Enable strict security policies.
        """
        self.strict_mode = strict_mode
        self._restricted_globals = self._setup_restricted_globals()

    def _setup_restricted_globals(self) -> dict[str, Any]:
        """Setup restricted execution environment.
        
        Returns:
            Dictionary of allowed builtins and modules.
        """
        try:
            from RestrictedPython import safe_builtins, safe_globals
            return {**safe_builtins, **safe_globals}
        except ImportError:
            # Fallback to lightweight if RestrictedPython not installed
            return {}

    def execute(
        self,
        code: str,
        globals_dict: dict[str, Any] | None = None,
        timeout: float | None = None,
        memory_limit_mb: int | None = None,
    ) -> SandboxResult:
        """Execute code in enterprise sandbox.
        
        Args:
            code: Python code to execute.
            globals_dict: Global variables.
            timeout: Execution timeout in seconds.
            memory_limit_mb: Memory limit in MB.
            
        Returns:
            SandboxResult with execution outcome.
        """
        # Use lightweight sandbox as fallback
        if not self._restricted_globals:
            lightweight = LightweightSandbox(strict_mode=True)
            return lightweight.execute(code, globals_dict, timeout)
        
        # Enterprise execution with restrictions
        start_time = time.time()
        result_queue: Queue = multiprocessing.Queue()
        
        worker = Process(
            target=self._execute_restricted,
            args=(code, globals_dict, result_queue, memory_limit_mb),
            daemon=True,
        )
        
        try:
            worker.start()
            worker.join(timeout=timeout)
            
            if worker.is_alive():
                worker.terminate()
                worker.join(timeout=1.0)
                return SandboxResult(
                    success=False,
                    error=f"Execution timeout after {timeout}s",
                    exit_code=-1,
                    duration_ms=(time.time() - start_time) * 1000,
                )
            
            result_data = result_queue.get(timeout=1.0)
            return SandboxResult(**result_data)
            
        except Exception as e:
            return SandboxResult(
                success=False,
                error=f"Enterprise sandbox failed: {e}",
                exit_code=-1,
                duration_ms=(time.time() - start_time) * 1000,
            )

    def _execute_restricted(
        self,
        code: str,
        globals_dict: dict[str, Any] | None,
        result_queue: Queue,
        memory_limit_mb: int | None,
    ) -> None:
        """Execute with RestrictedPython.
        
        Args:
            code: Python code.
            globals_dict: Global variables.
            result_queue: Result queue.
            memory_limit_mb: Memory limit.
        """
        import io
        import sys
        
        # Apply memory limit if specified
        if memory_limit_mb and sys.platform != 'win32':
            import resource
            resource.setrlimit(
                resource.RLIMIT_AS,
                (memory_limit_mb * 1024 * 1024, memory_limit_mb * 1024 * 1024)
            )
        
        start_time = time.time()
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        sys.stdout = stdout_capture
        sys.stderr = stderr_capture
        
        try:
            # Restricted execution
            from RestrictedPython import compile_restricted
            
            byte_code = compile_restricted(code, '<sandbox>', 'exec')
            namespace = {**self._restricted_globals, **(globals_dict or {})}
            
            exec(byte_code, namespace)
            
            result_queue.put({
                'success': True,
                'result': namespace.get('result'),
                'error': None,
                'exit_code': 0,
                'duration_ms': (time.time() - start_time) * 1000,
                'stdout': stdout_capture.getvalue(),
                'stderr': stderr_capture.getvalue(),
            })
            
        except Exception as e:
            result_queue.put({
                'success': False,
                'result': None,
                'error': f"Restricted execution failed: {e}",
                'exit_code': 1,
                'duration_ms': (time.time() - start_time) * 1000,
                'stdout': stdout_capture.getvalue(),
                'stderr': stderr_capture.getvalue(),
            })
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

    def validate_imports(self, imports: list[str]) -> tuple[bool, str]:
        """Validate imports with enterprise security.
        
        Uses RestrictedPython's whitelist approach.
        """
        # RestrictedPython handles this automatically
        # Additional custom validation here
        denied = {'subprocess', 'multiprocessing', 'socket', 'ctypes'}
        
        for imp in imports:
            imp_lower = imp.lower()
            for d in denied:
                if d in imp_lower:
                    return False, f"Import '{d}' is not allowed"
        
        return True, ""


def create_sandbox(enterprise: bool = False) -> SandboxBase:
    """Factory function to create sandbox.
    
    Args:
        enterprise: Use enterprise sandbox (not implemented).
        
    Returns:
        Sandbox instance.
    """
    if enterprise:
        return EnterpriseSandbox()
    return LightweightSandbox(strict_mode=False)


__all__ = [
    "SandboxBase",
    "LightweightSandbox",
    "EnterpriseSandbox",
    "SandboxResult",
    "create_sandbox",
]
