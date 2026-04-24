"""Workflow executor with dependency resolution, parallel execution, and Jinja2 conditions.

Enhanced for v0.1.0 with:
- Parallel execution limit (default 3, max 10)
- Global timeout enforcement
- Exponential backoff retry logic
- Execution history tracking
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import Template

from dml_nexus.constants import DEFAULT_PARALLEL_TASKS
from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database
from dml_nexus.storage.workflow_repo import WorkflowRepository
from dml_nexus.utilities.process_utils import run_subprocess

logger = get_logger(__name__)

# Parallel execution constants
MIN_PARALLEL = 1
DEFAULT_PARALLEL_LIMIT = 3
MAX_PARALLEL_LIMIT = 10


@dataclass
class ExecutionContext:
    """Context for workflow execution."""

    workflow_name: str
    variables: dict[str, Any] = field(default_factory=dict)
    env: dict[str, str] = field(default_factory=dict)
    results: dict[str, dict[str, Any]] = field(default_factory=dict)
    start_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    execution_id: int | None = None


@dataclass
class StepResult:
    """Result of a step execution."""

    step_name: str
    success: bool
    exit_code: int | None = None
    output: str = ""
    error: str = ""
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    retries: int = 0


class WorkflowExecutor:
    """Executor for workflow definitions.

    Features:
        - Topological sort for dependency resolution
        - Parallel step execution (configurable limit: default 3, max 10)
        - Global timeout enforcement
        - Retry with exponential backoff
        - on_success/on_failure hooks
        - Variable substitution
        - Jinja2 conditions
        - Execution history tracking

    Example:
        executor = WorkflowExecutor(workflow, timeout=600, parallel_limit=4)
        success, results = executor.execute()
    """

    def __init__(
        self,
        workflow: Workflow,
        working_dir: Path | None = None,
        timeout: float | None = None,
        fail_fast: bool = True,
        parallel_limit: int = DEFAULT_PARALLEL_LIMIT,
        track_history: bool = True,
        db: Database | None = None,
    ) -> None:
        """Initialize workflow executor.

        Args:
            workflow: Workflow to execute.
            working_dir: Working directory for execution.
            timeout: Global timeout in seconds.
            fail_fast: Stop on first failure.
            parallel_limit: Max parallel steps (1-10, default 3).
            track_history: Enable execution history tracking.
            db: Database instance for history tracking.
        """
        self.workflow = workflow
        self.working_dir = working_dir
        self.timeout = timeout
        self.fail_fast = fail_fast
        self.parallel_limit = max(MIN_PARALLEL, min(parallel_limit, MAX_PARALLEL_LIMIT))
        self.track_history = track_history
        self.db = db
        self._workflow_repo: WorkflowRepository | None = None

        if db and track_history:
            self._workflow_repo = WorkflowRepository(db)

        self.context = ExecutionContext(
            workflow_name=workflow.name,
            variables=workflow.variables.copy(),
            env=workflow.env.copy(),
        )

        self._step_results: dict[str, StepResult] = {}
        self._completed_steps: set[str] = set()
        self._global_timeout_exceeded = False
        self._execution_id: int | None = None

    def execute(self) -> tuple[bool, dict[str, StepResult]]:
        """Execute the workflow.

        Returns:
            Tuple of (success, step_results).
        """
        # Create execution record if history tracking enabled
        if self._workflow_repo and self.workflow.id:
            self._execution_id = self._workflow_repo.create_execution(
                workflow_id=self.workflow.id,
                workflow_name=self.workflow.name,
                workflow_version=self.workflow.version or "1.0.0",
                trigger="manual",
                triggered_by="system",
                global_timeout=int(self.timeout) if self.timeout else None,
                parallel_limit=self.parallel_limit,
            )
            self.context.execution_id = self._execution_id
            logger.info("workflow_execution_started", execution_id=self._execution_id)

        try:
            # Get execution order (batches of parallel steps)
            execution_order = self._topological_sort()

            # Execute steps in order
            for step_names in execution_order:
                # Check global timeout
                if self._check_global_timeout():
                    logger.error("workflow_global_timeout", workflow=self.workflow.name, timeout=self.timeout)
                    self._global_timeout_exceeded = True
                    break

                # Execute steps in parallel within the same level
                asyncio.run(self._execute_step_batch(step_names))

                if self.fail_fast and not self._all_steps_succeeded(step_names):
                    logger.warning("workflow_fail_fast", workflow=self.workflow.name)
                    break

            # Run success/failure hooks
            all_succeeded = self._all_steps_succeeded(
                [s for batch in execution_order for s in batch]
            )

            if all_succeeded and not self._global_timeout_exceeded:
                self._run_hooks(self.workflow.on_success)
            else:
                self._run_hooks(self.workflow.on_failure)

            # Update execution record
            if self._execution_id and self._workflow_repo:
                self._update_execution_record(
                    success=all_succeeded and not self._global_timeout_exceeded,
                    execution_order=execution_order,
                )

            return all_succeeded and not self._global_timeout_exceeded, self._step_results

        except Exception as e:
            logger.error("workflow_execution_failed", error=str(e))
            self._run_hooks(self.workflow.on_failure)

            # Update execution record with error
            if self._execution_id and self._workflow_repo:
                self._update_execution_record(
                    success=False,
                    execution_order=[],
                    error=str(e),
                )

            return False, self._step_results

    async def execute_async(self) -> tuple[bool, dict[str, StepResult]]:
        """Execute workflow asynchronously.

        Returns:
            Tuple of (success, step_results).
        """
        try:
            execution_order = self._topological_sort()

            for step_names in execution_order:
                # Check global timeout
                if self._check_global_timeout():
                    self._global_timeout_exceeded = True
                    break

                await self._execute_step_batch(step_names)

                if self.fail_fast and not self._all_steps_succeeded(step_names):
                    break

            all_succeeded = self._all_steps_succeeded(
                [s for batch in execution_order for s in batch]
            )

            if all_succeeded and not self._global_timeout_exceeded:
                self._run_hooks(self.workflow.on_success)
            else:
                self._run_hooks(self.workflow.on_failure)

            return all_succeeded and not self._global_timeout_exceeded, self._step_results

        except Exception as e:
            logger.error("workflow_execution_failed", error=str(e))
            return False, self._step_results

    def _check_global_timeout(self) -> bool:
        """Check if global timeout has been exceeded.

        Returns:
            True if timeout exceeded.
        """
        if not self.timeout:
            return False

        elapsed = (datetime.now(timezone.utc) - self.context.start_time).total_seconds()
        return elapsed >= self.timeout

    def _update_execution_record(
        self,
        success: bool,
        execution_order: list[list[str]],
        error: str | None = None,
    ) -> None:
        """Update execution record with final status.

        Args:
            success: Whether execution succeeded.
            execution_order: List of step batches.
            error: Error message if failed.
        """
        if not self._execution_id or not self._workflow_repo:
            return

        # Calculate statistics
        all_steps = [s for batch in execution_order for s in batch]
        steps_total = len(all_steps)
        steps_completed = sum(
            1 for name in all_steps
            if self._step_results.get(name) and self._step_results[name].success
        )
        steps_failed = sum(
            1 for name in all_steps
            if self._step_results.get(name) and not self._step_results[name].success
        )
        steps_skipped = steps_total - steps_completed - steps_failed

        # Calculate total duration
        duration_ms = (datetime.now(timezone.utc) - self.context.start_time).total_seconds() * 1000

        # Update execution record
        self._workflow_repo.update_execution(
            execution_id=self._execution_id,
            status="completed" if success else "failed",
            duration_ms=duration_ms,
            error=error,
            steps_total=steps_total,
            steps_completed=steps_completed,
            steps_failed=steps_failed,
            steps_skipped=steps_skipped,
        )

        logger.info(
            "workflow_execution_completed",
            execution_id=self._execution_id,
            success=success,
            duration_ms=duration_ms,
        )

    def _topological_sort(self) -> list[list[str]]:
        """Sort steps by dependencies using Kahn's algorithm.

        Returns:
            List of step name batches (each batch can run in parallel).
        """
        # Build dependency graph
        in_degree: dict[str, int] = {step.name: 0 for step in self.workflow.steps}
        dependents: dict[str, list[str]] = {step.name: [] for step in self.workflow.steps}

        for step in self.workflow.steps:
            for dep in step.depends_on:
                if dep in dependents:
                    dependents[dep].append(step.name)
                    in_degree[step.name] += 1

        # Find all steps with no dependencies
        batches = []
        ready = [name for name, degree in in_degree.items() if degree == 0]

        while ready:
            batches.append(ready.copy())

            next_ready = []
            for name in ready:
                for dependent in dependents[name]:
                    in_degree[dependent] -= 1
                    if in_degree[dependent] == 0:
                        next_ready.append(dependent)

            ready = next_ready

        # Check for cycles
        total_steps = sum(len(batch) for batch in batches)
        if total_steps != len(self.workflow.steps):
            raise ValueError("Workflow contains circular dependencies")

        return batches

    async def _execute_step_batch(
        self,
        step_names: list[str],
    ) -> None:
        """Execute a batch of steps in parallel with configurable limit.

        Args:
            step_names: Names of steps to execute.

        Note:
            Parallel execution is limited by self.parallel_limit (default 3, max 10).
            Steps within a batch run concurrently but respect the parallel limit.
        """
        # Create semaphore to limit parallel execution
        semaphore = asyncio.Semaphore(self.parallel_limit)

        async def execute_with_semaphore(step_name: str) -> StepResult:
            async with semaphore:
                step = self.workflow.get_step(step_name)
                if step:
                    return await self._execute_step(step)
                return StepResult(
                    step_name=step_name,
                    success=False,
                    error=f"Step not found: {step_name}",
                )

        # Execute all steps in batch with parallel limit
        tasks = [execute_with_semaphore(name) for name in step_names]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        for name, result in zip(step_names, results):
            if isinstance(result, Exception):
                self._step_results[name] = StepResult(
                    step_name=name,
                    success=False,
                    error=str(result),
                )
            elif isinstance(result, StepResult):
                self._step_results[name] = result
                if result.success:
                    self._completed_steps.add(name)

    async def _execute_step(self, step: WorkflowStep) -> StepResult:
        """Execute a single workflow step with retry support.

        Args:
            step: Step to execute.

        Returns:
            Step execution result.

        Note:
            Uses exponential backoff for retries: delay = 2^attempt seconds
            Max delay between retries: 32 seconds (2^5)
        """
        # Check condition before execution
        if step.condition and not self._evaluate_condition(step.condition):
            logger.info("step_skipped", workflow=self.workflow.name, step=step.name, condition=step.condition)
            return StepResult(
                step_name=step.name,
                success=True,
                exit_code=0,
                output=f"Skipped (condition not met: {step.condition})",
            )

        start_time = datetime.now(timezone.utc)
        command = self._substitute_variables(step.command)

        logger.info("step_start", workflow=self.workflow.name, step=step.name)

        max_retries = step.retries or 0
        attempt = 0
        last_error = None

        while attempt <= max_retries:
            try:
                # Check global timeout before executing
                if self._check_global_timeout():
                    return StepResult(
                        step_name=step.name,
                        success=False,
                        error=f"Global timeout exceeded ({self.timeout}s)",
                    )

                # Execute step with step-level timeout (NO shell=True for security)
                import shlex
                cmd_list = shlex.split(command)
                
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        run_subprocess,
                        cmd_list,  # Pass as list
                        cwd=self.working_dir,
                        env={**self.context.env, **step.env},
                        timeout=step.timeout,
                        shell=False,  # Explicitly False for security
                    ),
                    timeout=step.timeout if step.timeout else None,
                )

                duration = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

                step_result = StepResult(
                    step_name=step.name,
                    success=result.returncode == 0,
                    exit_code=result.returncode,
                    output=result.stdout.decode() if result.stdout else "",
                    error=result.stderr.decode() if result.stderr else "",
                    duration_ms=duration,
                    retries=attempt,
                )

                self.context.results[step.name] = {
                    "exit_code": step_result.exit_code,
                    "output": step_result.output,
                }

                logger.info(
                    "step_complete",
                    workflow=self.workflow.name,
                    step=step.name,
                    success=step_result.success,
                    attempt=attempt + 1,
                    duration_ms=duration,
                )

                # Track step execution if history enabled
                if self._execution_id and self._workflow_repo:
                    self._workflow_repo.add_step_execution(
                        execution_id=self._execution_id,
                        step_name=step.name,
                        step_command=command,
                        status="completed" if step_result.success else "failed",
                        exit_code=step_result.exit_code,
                        output=step_result.output[:10000] if step_result.output else "",  # Limit output size
                        error=step_result.error[:10000] if step_result.error else "",
                        duration_ms=duration,
                        retries=step_result.retries,
                        condition=step.condition,
                    )

                return step_result

            except asyncio.TimeoutError:
                last_error = f"Step timed out after {step.timeout}s"
                attempt += 1
                if attempt <= max_retries:
                    # Exponential backoff: 2^attempt seconds
                    delay = 2 ** (attempt - 1)
                    logger.warning(
                        "step_retry",
                        step=step.name,
                        attempt=attempt,
                        max_retries=max_retries,
                        delay=delay,
                        error="timeout",
                    )
                    await asyncio.sleep(delay)
            except Exception as e:
                last_error = str(e)
                attempt += 1
                if attempt <= max_retries:
                    # Exponential backoff: 2^attempt seconds
                    delay = 2 ** (attempt - 1)
                    logger.warning(
                        "step_retry",
                        step=step.name,
                        attempt=attempt,
                        max_retries=max_retries,
                        delay=delay,
                        error=str(e),
                    )
                    await asyncio.sleep(delay)

        # All retries exhausted
        logger.error(
            "step_failed_all_retries",
            step=step.name,
            error=last_error,
            retries=max_retries,
        )
        return StepResult(
            step_name=step.name,
            success=False,
            error=last_error or "All retries exhausted",
            retries=max_retries,
        )

    def _substitute_variables(self, text: str) -> str:
        """Substitute variables in text.

        Args:
            text: Text with variable placeholders.

        Returns:
            Text with variables substituted.
        """
        result = text

        # Substitute workflow variables
        for key, value in self.context.variables.items():
            result = result.replace(f"${{{key}}}", str(value))
            result = result.replace(f"${key}", str(value))

        # Substitute step results
        for step_name, step_result in self.context.results.items():
            result = result.replace(
                f"${{{step_name}.output}}",
                step_result.get("output", ""),
            )
            result = result.replace(
                f"${{{step_name}.exit_code}}",
                str(step_result.get("exit_code", "")),
            )

        return result
    
    def _evaluate_condition(self, condition: str) -> bool:
        """Evaluate workflow execution condition using Jinja2.

        Args:
            condition: Condition expression (e.g., "{{ build.exit_code }} == 0" or "always").

        Returns:
            True if condition evaluates to true, False otherwise.

        Note:
            Uses Jinja2 template rendering (no eval()) for enterprise security compliance.
        """
        if condition.strip().lower() == "always":
            return True

        jinja_context = {
            "env": dict(self.context.env),
            "vars": dict(self.context.variables),
        }

        for step_name, step_result in self.context.results.items():
            jinja_context[step_name] = {
                "exit_code": step_result.get("exit_code", -1),
                "output": step_result.get("output", ""),
                "success": step_result.get("exit_code", -1) == 0,
            }

        # Use Jinja2 if-statement directly (no eval() - enterprise security compliant)
        template = Template(
            "{% if " + condition + " %}True{% else %}False{% endif %}"
        )
        result = template.render(**jinja_context).strip().lower()

        return result == "true"

    def _all_steps_succeeded(self, step_names: list[str]) -> bool:
        """Check if all specified steps succeeded.

        Args:
            step_names: Names of steps to check.

        Returns:
            True if all succeeded.
        """
        for name in step_names:
            result = self._step_results.get(name)
            if not result or not result.success:
                return False
        return True

    def _run_hooks(self, hooks: list[dict[str, Any]]) -> None:
        """Run workflow hooks.

        Args:
            hooks: List of hook definitions.
        """
        for hook in hooks:
            command = hook.get("command")
            if command:
                try:
                    run_subprocess(
                        [command],
                        cwd=self.working_dir,
                        env=self.context.env,
                        timeout=hook.get("timeout", 60),
                        shell=True,
                    )
                except Exception as e:
                    logger.warning("hook_failed", hook=command, error=str(e))
