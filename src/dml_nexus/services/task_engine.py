"""Task execution engine with retry, timeout, and parallel support."""

from __future__ import annotations

import asyncio
import os
import signal
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from dml_nexus.constants import DEFAULT_PARALLEL_TASKS, DEFAULT_RETRIES, DEFAULT_TIMEOUT
from dml_nexus.exceptions.process import (
    ParallelExecutionError,
    SubprocessError,
    TaskExecutionError,
    TimeoutExecutionError,
)
from dml_nexus.models.task import Task, TaskExecution, TaskStatus
from dml_nexus.observability.logging import get_logger
from dml_nexus.observability.timing import timed_operation

logger = get_logger(__name__)


@dataclass
class TaskResult:
    """Result of a task execution."""

    success: bool
    exit_code: int
    output: str
    error: str
    duration_ms: float
    execution: TaskExecution


@dataclass
class TaskExecutionContext:
    """Context for task execution."""

    task: Task
    env: dict[str, str] = field(default_factory=dict)
    cwd: Path | None = None
    timeout: int | None = None
    retries: int = 0
    on_start: Callable[[TaskExecution], None] | None = None
    on_complete: Callable[[TaskExecution], None] | None = None
    on_error: Callable[[TaskExecution, Exception], None] | None = None


class TaskEngine:
    """Engine for executing tasks with retry, timeout, and parallel support."""

    def __init__(self, max_parallel: int = DEFAULT_PARALLEL_TASKS) -> None:
        """Initialize task engine.

        Args:
            max_parallel: Maximum number of parallel tasks.
        """
        self.max_parallel = max_parallel
        self._running_tasks: dict[int, subprocess.Popen] = {}
        self._interrupted = False

        # Setup signal handlers for graceful shutdown
        if sys.platform != "win32":
            signal.signal(signal.SIGINT, self._handle_interrupt)
            signal.signal(signal.SIGTERM, self._handle_interrupt)

    def _handle_interrupt(
        self, signum: int, frame: Any
    ) -> None:
        """Handle interrupt signals gracefully."""
        logger.warning("interrupt_received", signal=signum)
        self._interrupted = True
        self._cleanup_running_tasks()

    def _cleanup_running_tasks(self) -> None:
        """Cleanup all running tasks."""
        for pid, process in list(self._running_tasks.items()):
            try:
                process.terminate()
                logger.info("task_terminated", pid=pid)
            except Exception as e:
                logger.error("task_cleanup_failed", pid=pid, error=str(e))
        self._running_tasks.clear()

    @timed_operation("task_execute")
    def execute(self, task: Task, context: TaskExecutionContext | None = None) -> TaskResult:
        """Execute a single task.

        Args:
            task: Task to execute.
            context: Optional execution context.

        Returns:
            TaskResult with execution details.

        Raises:
            TaskExecutionError: If task execution fails.
            TimeoutExecutionError: If task times out.
        """
        if context is None:
            context = TaskExecutionContext(task=task)

        execution = TaskExecution(
            task_id=None,  # Task model doesn't have id field, use None
            task_name=task.name,
            status=TaskStatus.PENDING,
        )

        try:
            if context.on_start:
                context.on_start(execution)

            execution.status = TaskStatus.RUNNING
            execution.started_at = datetime.now(timezone.utc).isoformat()

            # Prepare environment
            env = self._prepare_environment(task, context)

            # Execute with retry logic
            result = self._execute_with_retry(task, context, env, execution)

            execution.completed_at = datetime.now(timezone.utc).isoformat()

            if context.on_complete:
                context.on_complete(execution)

            return result

        except (TaskExecutionError, TimeoutExecutionError) as e:
            execution.status = TaskStatus.FAILED
            execution.error = str(e)
            execution.completed_at = datetime.now(timezone.utc).isoformat()

            if context.on_error:
                context.on_error(execution, e)

            logger.error("task_failed", task=task.name, error=str(e))
            raise

    def _prepare_environment(
        self, task: Task, context: TaskExecutionContext
    ) -> dict[str, str]:
        """Prepare environment variables for task execution.

        Args:
            task: Task definition.
            context: Execution context.

        Returns:
            Merged environment dictionary.
        """
        env = os.environ.copy()
        env.update(context.env)
        env.update(task.env)
        return env

    @retry(
        retry=retry_if_exception_type((SubprocessError, TimeoutExecutionError)),
        stop=stop_after_attempt(DEFAULT_RETRIES + 1),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def _execute_with_retry(
        self,
        task: Task,
        context: TaskExecutionContext,
        env: dict[str, str],
        execution: TaskExecution,
    ) -> TaskResult:
        """Execute task with retry logic.

        Args:
            task: Task to execute.
            context: Execution context.
            env: Environment variables.
            execution: Execution record.

        Returns:
            TaskResult with execution details.

        Raises:
            SubprocessError: If subprocess fails.
            TimeoutExecutionError: If timeout exceeded.
        """
        if self._interrupted:
            raise TaskExecutionError("Execution interrupted by user")

        timeout = context.timeout or task.timeout or DEFAULT_TIMEOUT
        cwd = str(context.cwd or task.cwd or Path.cwd())

        try:
            # Use shell=True for cross-platform compatibility
            # On Windows, use timeout /t for sleep, on Unix use sleep
            process = subprocess.Popen(
                task.command,
                shell=True,
                env=env,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                # Use job object for proper cleanup on Windows
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
            )

            self._running_tasks[id(process)] = process

            try:
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                raise TimeoutExecutionError(
                    f"Task '{task.name}' timed out after {timeout}s",
                    details={"timeout": timeout, "task": task.name},
                )

            del self._running_tasks[id(process)]

            exit_code = process.returncode or 0
            execution.exit_code = exit_code
            execution.output = stdout
            execution.error = stderr

            if exit_code != 0:
                raise SubprocessError(
                    f"Task '{task.name}' failed with exit code {exit_code}",
                    details={
                        "exit_code": exit_code,
                        "stderr": stderr,
                        "task": task.name,
                    },
                )

            return TaskResult(
                success=True,
                exit_code=exit_code,
                output=stdout,
                error=stderr,
                duration_ms=execution.duration_ms,
                execution=execution,
            )

        except Exception as e:
            if isinstance(e, (SubprocessError, TimeoutExecutionError)):
                raise
            raise SubprocessError(f"Task execution failed: {e}") from e

    async def execute_parallel(
        self,
        tasks: list[Task],
        contexts: list[TaskExecutionContext] | None = None,
    ) -> list[TaskResult]:
        """Execute multiple tasks in parallel.

        Args:
            tasks: List of tasks to execute.
            contexts: Optional list of execution contexts.

        Returns:
            List of TaskResults.

        Raises:
            ParallelExecutionError: If parallel execution fails.
        """
        if contexts is None:
            contexts = [TaskExecutionContext(task=task) for task in tasks]

        semaphore = asyncio.Semaphore(self.max_parallel)
        results: list[TaskResult] = []

        async def run_task(task: Task, context: TaskExecutionContext) -> TaskResult:
            async with semaphore:
                try:
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(
                        None, self.execute, task, context
                    )
                    return result
                except Exception as e:
                    logger.error("parallel_task_failed", task=task.name, error=str(e))
                    raise

        try:
            coroutines = [run_task(task, ctx) for task, ctx in zip(tasks, contexts)]
            results = await asyncio.gather(*coroutines, return_exceptions=True)

            # Convert exceptions to failed results
            final_results: list[TaskResult] = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    execution = TaskExecution(
                        task_id=None,  # Task model doesn't have id field
                        task_name=tasks[i].name,
                        status=TaskStatus.FAILED,
                        error=str(result),
                    )
                    final_results.append(
                        TaskResult(
                            success=False,
                            exit_code=1,
                            output="",
                            error=str(result),
                            duration_ms=0,
                            execution=execution,
                        )
                    )
                else:
                    final_results.append(result)

            return final_results

        except Exception as e:
            raise ParallelExecutionError(
                f"Parallel execution failed: {e}",
                details={"tasks": [t.name for t in tasks]},
            ) from e

    def execute_with_dependencies(
        self,
        task: Task,
        all_tasks: dict[str, Task],
        results: dict[str, TaskResult] | None = None,
    ) -> TaskResult:
        """Execute a task after its dependencies.

        Args:
            task: Task to execute.
            all_tasks: Dictionary of all available tasks.
            results: Dictionary of already computed results.

        Returns:
            TaskResult.

        Raises:
            TaskExecutionError: If dependencies fail.
        """
        if results is None:
            results = {}

        # Execute dependencies first
        for dep_name in task.depends_on:
            if dep_name not in results:
                if dep_name not in all_tasks:
                    raise TaskExecutionError(
                        f"Dependency '{dep_name}' not found",
                        details={"dependency": dep_name, "task": task.name},
                    )

                dep_task = all_tasks[dep_name]
                result = self.execute(dep_task)
                results[dep_name] = result

                if not result.success:
                    raise TaskExecutionError(
                        f"Dependency '{dep_name}' failed",
                        details={"dependency": dep_name, "task": task.name},
                    )

        # Execute the task itself
        return self.execute(task)


__all__ = ["TaskEngine", "TaskResult", "TaskExecutionContext"]
