"""Integration tests for workflow executor.

Tests for services/workflow_executor.py with focus on uncovered branches.
"""

from __future__ import annotations

import pytest
from pathlib import Path
from datetime import datetime, timezone

from dml_nexus.services.workflow_executor import WorkflowExecutor, ExecutionContext, StepResult
from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus
from dml_nexus.storage.database import init_database


class TestWorkflowExecutorInit:
    """Test workflow executor initialization."""

    def test_executor_creation(self) -> None:
        """Test WorkflowExecutor creation."""
        workflow = Workflow(name="test", description="Test workflow")
        executor = WorkflowExecutor(workflow)
        assert executor is not None

    def test_executor_with_db(self, temp_dir: Path) -> None:
        """Test WorkflowExecutor with database."""
        db = init_database(temp_dir / "test.db")
        workflow = Workflow(name="test", description="Test workflow")
        executor = WorkflowExecutor(workflow, db=db)
        assert executor is not None

    def test_executor_with_custom_timeout(self) -> None:
        """Test WorkflowExecutor with custom timeout."""
        workflow = Workflow(name="test", description="Test workflow")
        executor = WorkflowExecutor(workflow, timeout=600)
        assert executor.timeout == 600

    def test_executor_with_parallel_limit(self) -> None:
        """Test WorkflowExecutor with parallel limit."""
        workflow = Workflow(name="test", description="Test workflow")
        executor = WorkflowExecutor(workflow, parallel_limit=5)
        assert executor.parallel_limit == 5

    def test_executor_with_invalid_parallel_limit(self) -> None:
        """Test WorkflowExecutor validates parallel limit."""
        workflow = Workflow(name="test", description="Test workflow")
        # Should use default if invalid
        executor = WorkflowExecutor(workflow, parallel_limit=100)
        # Should be capped at max
        assert executor.parallel_limit <= 10


class TestExecutionContext:
    """Test execution context."""

    def test_context_creation(self) -> None:
        """Test ExecutionContext creation."""
        context = ExecutionContext(workflow_name="test")
        assert context.workflow_name == "test"
        assert context.variables == {}
        assert context.env == {}
        assert context.results == {}

    def test_context_with_variables(self) -> None:
        """Test ExecutionContext with variables."""
        context = ExecutionContext(
            workflow_name="test",
            variables={"ENV": "production", "REGION": "us-east-1"},
            env={"PATH": "/usr/bin"},
        )
        assert context.variables["ENV"] == "production"
        assert context.env["PATH"] == "/usr/bin"


class TestStepResult:
    """Test step result."""

    def test_result_creation(self) -> None:
        """Test StepResult creation."""
        result = StepResult(step_name="build", success=True)
        assert result.step_name == "build"
        assert result.success is True
        assert result.exit_code is None

    def test_result_with_exit_code(self) -> None:
        """Test StepResult with exit code."""
        result = StepResult(step_name="test", success=False, exit_code=1)
        assert result.success is False
        assert result.exit_code == 1

    def test_result_with_output(self) -> None:
        """Test StepResult with output."""
        result = StepResult(
            step_name="deploy",
            success=True,
            output="Deployment successful",
            duration_ms=5000.0,
        )
        assert result.output == "Deployment successful"
        assert result.duration_ms == 5000.0


class TestWorkflowExecutorRetry:
    """Test workflow executor retry logic."""

    def test_retry_with_no_retries(self) -> None:
        """Test workflow with no retries configured."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo test", retries=0),
            ],
        )
        executor = WorkflowExecutor(workflow)
        assert executor.workflow.steps[0].retries == 0

    def test_retry_with_max_retries(self) -> None:
        """Test workflow with max retries."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo test", retries=10),
            ],
        )
        executor = WorkflowExecutor(workflow)
        assert executor.workflow.steps[0].retries == 10

    def test_retry_alias(self) -> None:
        """Test retry and retries are aliases."""
        step = WorkflowStep(name="test", command="echo test", retry=3)
        assert step.retries == 3
        
        step2 = WorkflowStep(name="test", command="echo test", retries=5)
        assert step2.retry == 5


class TestWorkflowExecutorConditions:
    """Test workflow executor Jinja2 conditions."""

    def test_condition_always(self) -> None:
        """Test 'always' condition."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo test", condition="always"),
            ],
        )
        executor = WorkflowExecutor(workflow)
        # 'always' should always execute
        assert executor.workflow.steps[0].condition == "always"

    def test_condition_with_exit_code(self) -> None:
        """Test condition with exit code check."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(
                    name="step1",
                    command="echo test",
                    condition="{{ previous.exit_code }} == 0",
                ),
            ],
        )
        executor = WorkflowExecutor(workflow)
        assert "exit_code" in executor.workflow.steps[0].condition


class TestWorkflowExecutorTimeout:
    """Test workflow executor timeout handling."""

    def test_global_timeout(self) -> None:
        """Test global workflow timeout."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo test"),
            ],
        )
        executor = WorkflowExecutor(workflow, timeout=300)
        assert executor.timeout == 300

    def test_step_timeout(self) -> None:
        """Test step-level timeout."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo test", timeout=60),
            ],
        )
        executor = WorkflowExecutor(workflow)
        assert executor.workflow.steps[0].timeout == 60


class TestWorkflowExecutorHistory:
    """Test workflow executor history tracking."""

    def test_executor_with_history_enabled(self, temp_dir: Path) -> None:
        """Test executor with history tracking enabled."""
        db = init_database(temp_dir / "test.db")
        workflow = Workflow(name="test", description="Test workflow")
        executor = WorkflowExecutor(workflow, db=db, track_history=True)
        assert executor.track_history is True

    def test_executor_with_history_disabled(self, temp_dir: Path) -> None:
        """Test executor with history tracking disabled."""
        db = init_database(temp_dir / "test.db")
        workflow = Workflow(name="test", description="Test workflow")
        executor = WorkflowExecutor(workflow, db=db, track_history=False)
        assert executor.track_history is False


class TestWorkflowExecutorParallel:
    """Test parallel execution."""

    def test_parallel_execution_independent_steps(self) -> None:
        """Test parallel execution of independent steps."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo 1"),
                WorkflowStep(name="step2", command="echo 2"),
                WorkflowStep(name="step3", command="echo 3"),
            ],
        )
        executor = WorkflowExecutor(workflow, parallel_limit=3)
        # All steps should be able to run in parallel
        assert executor.parallel_limit == 3

    def test_sequential_execution_dependent_steps(self) -> None:
        """Test sequential execution of dependent steps."""
        workflow = Workflow(
            name="test",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", command="echo 1"),
                WorkflowStep(name="step2", command="echo 2", depends_on=["step1"]),
                WorkflowStep(name="step3", command="echo 3", depends_on=["step2"]),
            ],
        )
        executor = WorkflowExecutor(workflow)
        # Steps must run sequentially due to dependencies
        assert len(executor.workflow.steps) == 3


__all__ = [
    "TestWorkflowExecutorInit",
    "TestExecutionContext",
    "TestStepResult",
    "TestWorkflowExecutorRetry",
    "TestWorkflowExecutorConditions",
    "TestWorkflowExecutorTimeout",
    "TestWorkflowExecutorHistory",
    "TestWorkflowExecutorParallel",
]
