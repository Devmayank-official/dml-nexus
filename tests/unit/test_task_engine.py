"""Unit tests for task engine."""

from __future__ import annotations

import pytest
from pathlib import Path

from dml_nexus.services.task_engine import TaskEngine, TaskExecutionContext, TaskResult
from dml_nexus.models.task import Task, TaskStatus
from dml_nexus.exceptions.process import TaskExecutionError, TimeoutExecutionError, SubprocessError


class TestTaskEngine:
    """Test TaskEngine functionality."""

    @pytest.mark.unit
    def test_execute_simple_task(self, task_engine: TaskEngine) -> None:
        """Test executing a simple task."""
        task = Task(
            name="echo_test",
            command="echo 'Hello World'",
            timeout=10,
        )
        
        context = TaskExecutionContext(task=task)
        result = task_engine.execute(task, context)
        
        assert result.success is True
        assert result.exit_code == 0
        assert "Hello World" in result.output

    @pytest.mark.unit
    def test_execute_failing_task(self, task_engine: TaskEngine) -> None:
        """Test executing a task that fails."""
        task = Task(
            name="fail_test",
            command="exit 1",
            timeout=10,
        )

        context = TaskExecutionContext(task=task)

        with pytest.raises(SubprocessError):
            task_engine.execute(task, context)

    @pytest.mark.unit
    def test_execute_with_timeout(self, task_engine: TaskEngine) -> None:
        """Test task execution with timeout."""
        # Use Python to create a real timeout that works on Windows
        task = Task(
            name="timeout_test",
            command="python -c \"import time; time.sleep(5)\"",
            timeout=1,
        )

        context = TaskExecutionContext(task=task)

        with pytest.raises(TimeoutExecutionError):
            task_engine.execute(task, context)

    @pytest.mark.unit
    def test_execute_nonexistent_command(self, task_engine: TaskEngine) -> None:
        """Test executing a non-existent command."""
        task = Task(
            name="nonexistent_test",
            command="nonexistent_command_12345",
            timeout=10,
        )

        context = TaskExecutionContext(task=task)

        with pytest.raises(SubprocessError):
            task_engine.execute(task, context)

    @pytest.mark.unit
    def test_execute_with_retry(self, task_engine: TaskEngine) -> None:
        """Test task execution with retry logic."""
        # Task that fails and should raise exception after retries
        task = Task(
            name="retry_test",
            command="exit 1",
            retry=2,
            timeout=10,
        )

        context = TaskExecutionContext(task=task)

        with pytest.raises(SubprocessError):
            task_engine.execute(task, context)

    @pytest.mark.unit
    def test_execute_parallel_tasks(self, task_engine: TaskEngine) -> None:
        """Test executing multiple tasks in parallel."""
        import asyncio
        
        tasks = [
            Task(name=f"parallel_{i}", command=f"echo 'Task {i}'", timeout=10)
            for i in range(3)
        ]
        
        contexts = [TaskExecutionContext(task=task) for task in tasks]
        
        # Run parallel execution
        results = asyncio.run(task_engine.execute_parallel(tasks, contexts))
        
        assert len(results) == 3
        assert all(r.success for r in results)

    @pytest.mark.unit
    def test_task_result_structure(self) -> None:
        """Test TaskResult structure."""
        from dml_nexus.models.task import TaskExecution
        
        execution = TaskExecution(task_name="test", status=TaskStatus.SUCCESS)
        result = TaskResult(
            success=True,
            exit_code=0,
            output="Success",
            error="",
            duration_ms=100.0,
            execution=execution,
        )
        
        # Verify result structure
        assert result.success is True
        assert result.exit_code == 0
        assert result.duration_ms == 100.0
