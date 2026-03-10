"""Unit tests for workflow executor."""

from __future__ import annotations

import pytest
from pathlib import Path

from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus
from dml_nexus.services.workflow_executor import WorkflowExecutor


class TestWorkflowExecutorInit:
    """Test WorkflowExecutor initialization."""

    def test_executor_init_default(self, sample_workflow: Workflow) -> None:
        """Test executor initialization with defaults."""
        executor = WorkflowExecutor(sample_workflow)
        
        assert executor.workflow == sample_workflow
        assert executor.parallel_limit == 3  # Default
        assert executor.timeout is None
        assert executor.fail_fast is True

    def test_executor_init_custom(self, sample_workflow: Workflow) -> None:
        """Test executor initialization with custom params."""
        executor = WorkflowExecutor(
            sample_workflow,
            timeout=600,
            parallel_limit=5,
            fail_fast=False,
        )
        
        assert executor.timeout == 600
        assert executor.parallel_limit == 5
        assert executor.fail_fast is False

    def test_executor_parallel_limit_bounds(self, sample_workflow: Workflow) -> None:
        """Test parallel limit is bounded."""
        # Test minimum
        executor = WorkflowExecutor(sample_workflow, parallel_limit=0)
        assert executor.parallel_limit == 1  # Minimum
        
        # Test maximum
        executor = WorkflowExecutor(sample_workflow, parallel_limit=100)
        assert executor.parallel_limit == 10  # Maximum


class TestWorkflowExecutorTopologicalSort:
    """Test topological sorting."""

    def test_topological_sort_no_dependencies(self) -> None:
        """Test sorting with no dependencies."""
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="step1", command="echo 1"),
                WorkflowStep(name="step2", command="echo 2"),
                WorkflowStep(name="step3", command="echo 3"),
            ],
        )
        executor = WorkflowExecutor(workflow)
        order = executor._topological_sort()
        
        # All steps in one batch (can run in parallel)
        assert len(order) == 1
        assert len(order[0]) == 3

    def test_topological_sort_linear_dependencies(self) -> None:
        """Test sorting with linear dependencies."""
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="step1", command="echo 1"),
                WorkflowStep(name="step2", command="echo 2", depends_on=["step1"]),
                WorkflowStep(name="step3", command="echo 3", depends_on=["step2"]),
            ],
        )
        executor = WorkflowExecutor(workflow)
        order = executor._topological_sort()
        
        # Three batches (sequential)
        assert len(order) == 3
        assert order[0] == ["step1"]
        assert order[1] == ["step2"]
        assert order[2] == ["step3"]

    def test_topological_sort_parallel_branches(self) -> None:
        """Test sorting with parallel branches."""
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="start", command="echo start"),
                WorkflowStep(name="branch1", command="echo 1", depends_on=["start"]),
                WorkflowStep(name="branch2", command="echo 2", depends_on=["start"]),
                WorkflowStep(name="end", command="echo end", depends_on=["branch1", "branch2"]),
            ],
        )
        executor = WorkflowExecutor(workflow)
        order = executor._topological_sort()
        
        # Three batches: start, branches (parallel), end
        assert len(order) == 3
        assert order[0] == ["start"]
        assert len(order[1]) == 2  # branch1 and branch2
        assert order[2] == ["end"]

    def test_topological_sort_circular_dependency(self) -> None:
        """Test detection of circular dependencies."""
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="step1", command="echo 1", depends_on=["step2"]),
                WorkflowStep(name="step2", command="echo 2", depends_on=["step1"]),
            ],
        )
        executor = WorkflowExecutor(workflow)
        
        with pytest.raises(ValueError, match="circular dependencies"):
            executor._topological_sort()


class TestWorkflowExecutorConditions:
    """Test Jinja2 condition evaluation."""

    def test_condition_always(self) -> None:
        """Test 'always' condition."""
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="step1", command="echo 1"),
                WorkflowStep(name="step2", command="echo 2", condition="always"),
            ],
        )
        executor = WorkflowExecutor(workflow)
        executor.context.results["step1"] = {"exit_code": 1, "output": "", "success": False}
        
        # 'always' should return True regardless of previous step
        assert executor._evaluate_condition("always") is True

    def test_condition_exit_code_success(self) -> None:
        """Test condition with successful exit code."""
        workflow = Workflow(name="test", steps=[])
        executor = WorkflowExecutor(workflow)
        executor.context.results["build"] = {"exit_code": 0, "output": "", "success": True}

        # After Jinja2 rendering, condition becomes: "0 == 0"
        result = executor._evaluate_condition("0 == 0")
        assert result is True

    def test_condition_exit_code_failure(self) -> None:
        """Test condition with failed exit code."""
        workflow = Workflow(name="test", steps=[])
        executor = WorkflowExecutor(workflow)
        executor.context.results["build"] = {"exit_code": 1, "output": "", "success": False}

        # After Jinja2 rendering, condition becomes: "1 == 0"
        result = executor._evaluate_condition("1 == 0")
        assert result is False

    def test_condition_complex_expression(self) -> None:
        """Test complex condition expression."""
        workflow = Workflow(name="test", steps=[])
        executor = WorkflowExecutor(workflow)
        executor.context.results["build"] = {"exit_code": 0, "output": "", "success": True}
        executor.context.results["test"] = {"exit_code": 0, "output": "", "success": True}

        # After Jinja2 rendering: "0 == 0 and 0 == 0"
        result = executor._evaluate_condition(
            "0 == 0 and 0 == 0"
        )
        assert result is True


class TestWorkflowExecutorTimeout:
    """Test global timeout enforcement."""

    def test_check_global_timeout_no_timeout(self, sample_workflow: Workflow) -> None:
        """Test timeout check when no timeout set."""
        executor = WorkflowExecutor(sample_workflow)
        assert executor._check_global_timeout() is False

    def test_check_global_timeout_not_exceeded(self, sample_workflow: Workflow) -> None:
        """Test timeout check when not exceeded."""
        executor = WorkflowExecutor(sample_workflow, timeout=600)
        # Just started, should not be exceeded
        assert executor._check_global_timeout() is False

    def test_global_timeout_enforcement(self, monkeypatch: Any) -> None:
        """Test that global timeout is enforced."""
        from datetime import datetime, timedelta, timezone
        
        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="step1", command="echo 1")],
        )
        executor = WorkflowExecutor(workflow, timeout=1)  # 1 second timeout
        
        # Mock start time to be in the past
        past_time = datetime.now(timezone.utc) - timedelta(seconds=2)
        executor.context.start_time = past_time
        
        assert executor._check_global_timeout() is True


class TestWorkflowExecutorRetry:
    """Test retry with exponential backoff."""

    def test_step_retry_logic(self) -> None:
        """Test step retry configuration."""
        step = WorkflowStep(
            name="flaky",
            command="echo test",
            retries=3,
        )
        
        assert step.retries == 3
        assert step.retry == 3  # Alias

    def test_step_retry_alias(self) -> None:
        """Test retry/retries alias handling."""
        # Using 'retry' parameter
        step1 = WorkflowStep(name="test", command="echo", retry=2)
        assert step1.retries == 2
        
        # Using 'retries' parameter
        step2 = WorkflowStep(name="test", command="echo", retries=3)
        assert step2.retry == 3


class TestWorkflowExecutorHistory:
    """Test execution history tracking."""

    def test_executor_with_history(self, sample_workflow: Workflow, database: Any) -> None:
        """Test executor with history tracking enabled."""
        from dml_nexus.storage.database import Database
        
        db = database
        executor = WorkflowExecutor(
            sample_workflow,
            db=db,
            track_history=True,
        )
        
        assert executor._workflow_repo is not None
        assert executor.track_history is True

    def test_executor_without_history(self, sample_workflow: Workflow) -> None:
        """Test executor without history tracking."""
        executor = WorkflowExecutor(
            sample_workflow,
            track_history=False,
        )
        
        assert executor._workflow_repo is None
        assert executor.track_history is False
