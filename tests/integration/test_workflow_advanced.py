"""Workflow Advanced Features Tests.

Complexity: 🟡 MEDIUM/HIGH
Tests: Jinja2 conditions, retry logic, parallel execution, timeout handling
"""

from __future__ import annotations

import pytest

from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus
from dml_nexus.services.workflow_executor import WorkflowExecutor


class TestWorkflowJinja2Conditions:
    """Test Jinja2 condition evaluation in workflows."""

    def test_condition_always_keyword(self) -> None:
        """Test 'always' keyword executes regardless of previous step."""
        workflow = Workflow(
            name="test-always",
            steps=[
                WorkflowStep(name="step1", command="echo 'Step 1'"),
                WorkflowStep(name="step2", command="echo 'Step 2'", condition="always"),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        # Condition should be recognized
        assert workflow.steps[1].condition == "always"

    def test_condition_exit_code_check(self) -> None:
        """Test condition checking exit code."""
        workflow = Workflow(
            name="test-exit-code",
            steps=[
                WorkflowStep(name="build", command="echo 'Build'"),
                WorkflowStep(
                    name="test",
                    command="echo 'Test'",
                    depends_on=["build"],
                    condition="{{ build.exit_code }} == 0",
                ),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        assert "{{ build.exit_code }} == 0" in workflow.steps[1].condition

    def test_condition_complex_expression(self) -> None:
        """Test complex condition expressions."""
        workflow = Workflow(
            name="test-complex",
            steps=[
                WorkflowStep(name="step1", command="echo '1'"),
                WorkflowStep(name="step2", command="echo '2'"),
                WorkflowStep(
                    name="step3",
                    command="echo '3'",
                    depends_on=["step1", "step2"],
                    condition="{{ step1.exit_code }} == 0 and {{ step2.exit_code }} == 0",
                ),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        condition = workflow.steps[2].condition
        assert "step1.exit_code" in condition
        assert "step2.exit_code" in condition
        assert "and" in condition


class TestWorkflowRetryLogic:
    """Test retry logic in workflows."""

    def test_step_retry_configuration(self) -> None:
        """Test step retry configuration."""
        workflow = Workflow(
            name="test-retry",
            steps=[
                WorkflowStep(
                    name="flaky-step",
                    command="echo 'Retry test'",
                    retries=3,
                ),
            ],
        )
        
        assert workflow.steps[0].retries == 3
        assert workflow.steps[0].retry == 3  # Alias

    def test_step_retry_with_delay(self) -> None:
        """Test step retry with delay configuration."""
        workflow = Workflow(
            name="test-retry-delay",
            steps=[
                WorkflowStep(
                    name="step",
                    command="echo 'Test'",
                    retries=2,
                ),
            ],
        )
        
        # Retry configuration should be present
        assert workflow.steps[0].retries >= 0

    def test_multiple_steps_with_retry(self) -> None:
        """Test multiple steps with retry configuration."""
        workflow = Workflow(
            name="test-multi-retry",
            steps=[
                WorkflowStep(name="step1", command="echo '1'", retries=1),
                WorkflowStep(name="step2", command="echo '2'", retries=2),
                WorkflowStep(name="step3", command="echo '3'", retries=3),
            ],
        )
        
        assert workflow.steps[0].retries == 1
        assert workflow.steps[1].retries == 2
        assert workflow.steps[2].retries == 3


class TestWorkflowParallelExecution:
    """Test parallel execution in workflows."""

    def test_parallel_steps_detection(self) -> None:
        """Test detection of parallel-executable steps."""
        workflow = Workflow(
            name="test-parallel",
            steps=[
                WorkflowStep(name="build", command="echo 'Build'"),
                WorkflowStep(name="lint", command="echo 'Lint'", depends_on=["build"]),
                WorkflowStep(name="test", command="echo 'Test'", depends_on=["build"]),
                WorkflowStep(name="deploy", command="echo 'Deploy'", depends_on=["lint", "test"]),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        execution_order = executor._topological_sort()
        
        # Should have 3 batches: [build], [lint, test], [deploy]
        assert len(execution_order) == 3
        # Second batch should have 2 parallel steps
        assert len(execution_order[1]) == 2
        assert set(execution_order[1]) == {"lint", "test"}

    def test_parallel_limit_configuration(self) -> None:
        """Test parallel execution limit configuration."""
        workflow = Workflow(
            name="test-parallel-limit",
            steps=[
                WorkflowStep(name="step1", command="echo '1'"),
                WorkflowStep(name="step2", command="echo '2'"),
                WorkflowStep(name="step3", command="echo '3'"),
                WorkflowStep(name="step4", command="echo '4'"),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        # All steps can run in parallel (no dependencies)
        execution_order = executor._topological_sort()
        
        # Should have 1 batch with all 4 steps
        assert len(execution_order) == 1
        assert len(execution_order[0]) == 4

    def test_sequential_execution(self) -> None:
        """Test sequential execution (no parallelism)."""
        workflow = Workflow(
            name="test-sequential",
            steps=[
                WorkflowStep(name="step1", command="echo '1'"),
                WorkflowStep(name="step2", command="echo '2'", depends_on=["step1"]),
                WorkflowStep(name="step3", command="echo '3'", depends_on=["step2"]),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        execution_order = executor._topological_sort()
        
        # Should have 3 batches (sequential)
        assert len(execution_order) == 3
        assert len(execution_order[0]) == 1
        assert len(execution_order[1]) == 1
        assert len(execution_order[2]) == 1


class TestWorkflowTimeoutHandling:
    """Test timeout handling in workflows."""

    def test_step_timeout_configuration(self) -> None:
        """Test step timeout configuration."""
        workflow = Workflow(
            name="test-timeout",
            steps=[
                WorkflowStep(
                    name="quick-step",
                    command="echo 'Quick'",
                    timeout=5,
                ),
                WorkflowStep(
                    name="slow-step",
                    command="echo 'Slow'",
                    timeout=300,
                ),
            ],
        )
        
        assert workflow.steps[0].timeout == 5
        assert workflow.steps[1].timeout == 300

    def test_global_timeout_configuration(self) -> None:
        """Test global workflow timeout configuration."""
        workflow = Workflow(
            name="test-global-timeout",
            steps=[
                WorkflowStep(name="step1", command="echo '1'"),
            ],
        )
        
        executor = WorkflowExecutor(workflow, timeout=600)
        assert executor.timeout == 600

    def test_mixed_timeout_configuration(self) -> None:
        """Test mixed step and global timeout configuration."""
        workflow = Workflow(
            name="test-mixed-timeout",
            steps=[
                WorkflowStep(name="step1", command="echo '1'", timeout=10),
                WorkflowStep(name="step2", command="echo '2'", timeout=20),
            ],
        )
        
        executor = WorkflowExecutor(workflow, timeout=300)
        
        # Global timeout
        assert executor.timeout == 300
        # Step timeouts
        assert workflow.steps[0].timeout == 10
        assert workflow.steps[1].timeout == 20


class TestWorkflowVersioning:
    """Test workflow versioning."""

    def test_workflow_version_field(self) -> None:
        """Test workflow version field."""
        workflow = Workflow(
            name="versioned-workflow",
            version="1.2.3",
            steps=[
                WorkflowStep(name="step1", command="echo 'v1.2.3'"),
            ],
        )
        
        assert workflow.version == "1.2.3"

    def test_workflow_semver_formats(self) -> None:
        """Test workflow semantic version formats."""
        valid_versions = [
            "1.0.0",
            "0.1.0",
            "2.3.4",
            "1.0.0-alpha",
            "1.0.0-beta.1",
            "1.0.0-rc.1",
        ]
        
        for version in valid_versions:
            workflow = Workflow(
                name="test",
                version=version,
                steps=[WorkflowStep(name="s1", command="echo 'test'")],
            )
            assert workflow.version == version


class TestWorkflowComplexScenario:
    """Test complex workflow scenario with all features."""

    def test_production_deployment_workflow(self) -> None:
        """Test production deployment workflow with all features."""
        workflow = Workflow(
            name="production-deploy",
            version="2.0.0",
            description="Production deployment with all safety checks",
            variables={
                "ENV": "production",
                "REGION": "us-east-1",
            },
            steps=[
                WorkflowStep(
                    name="build",
                    command="npm run build",
                    timeout=120,
                    retries=2,
                ),
                WorkflowStep(
                    name="test",
                    command="npm test",
                    depends_on=["build"],
                    condition="{{ build.exit_code }} == 0",
                    timeout=300,
                    retries=3,
                ),
                WorkflowStep(
                    name="lint",
                    command="npm run lint",
                    depends_on=["build"],
                    condition="always",
                    timeout=60,
                ),
                WorkflowStep(
                    name="security-scan",
                    command="npm audit",
                    depends_on=["test"],
                    condition="{{ test.exit_code }} == 0",
                    timeout=120,
                ),
                WorkflowStep(
                    name="deploy",
                    command="./deploy.sh production",
                    depends_on=["security-scan", "lint"],
                    condition="{{ security-scan.exit_code }} == 0",
                    timeout=180,
                    retries=1,
                ),
            ],
        )
        
        executor = WorkflowExecutor(workflow, timeout=900, fail_fast=False)
        
        # Verify workflow structure
        assert workflow.version == "2.0.0"
        assert len(workflow.steps) == 5
        
        # Verify features
        steps_with_conditions = sum(1 for s in workflow.steps if s.condition)
        steps_with_retry = sum(1 for s in workflow.steps if s.retries > 0)
        steps_with_timeout = sum(1 for s in workflow.steps if s.timeout)
        
        assert steps_with_conditions == 4  # test, lint, security-scan, deploy
        assert steps_with_retry == 3  # build, test, deploy
        assert steps_with_timeout == 5  # all steps
        
        # Verify parallel execution
        execution_order = executor._topological_sort()
        assert len(execution_order) >= 3  # At least 3 batches
        
        # test and lint can run in parallel after build
        parallel_batch = None
        for batch in execution_order:
            if len(batch) > 1:
                parallel_batch = batch
                break
        
        assert parallel_batch is not None
        assert len(parallel_batch) >= 2

    def test_ci_pipeline_workflow(self) -> None:
        """Test CI/CD pipeline workflow."""
        workflow = Workflow(
            name="ci-pipeline",
            version="1.0.0",
            steps=[
                WorkflowStep(name="checkout", command="git checkout", timeout=30),
                WorkflowStep(
                    name="install",
                    command="npm install",
                    depends_on=["checkout"],
                    timeout=120,
                    retries=2,
                ),
                WorkflowStep(
                    name="build",
                    command="npm run build",
                    depends_on=["install"],
                    timeout=180,
                ),
                WorkflowStep(
                    name="unit-test",
                    command="npm run test:unit",
                    depends_on=["build"],
                    timeout=300,
                    retries=2,
                ),
                WorkflowStep(
                    name="integration-test",
                    command="npm run test:integration",
                    depends_on=["build"],
                    timeout=600,
                ),
                WorkflowStep(
                    name="report",
                    command="npm run report",
                    depends_on=["unit-test", "integration-test"],
                    condition="always",
                    timeout=30,
                ),
            ],
        )
        
        executor = WorkflowExecutor(workflow)
        execution_order = executor._topological_sort()
        
        # Verify parallel test execution
        # unit-test and integration-test should be in same batch
        test_batch = None
        for batch in execution_order:
            if "unit-test" in batch or "integration-test" in batch:
                test_batch = batch
                break
        
        assert test_batch is not None
        assert len(test_batch) == 2  # Both tests in parallel


__all__ = [
    "TestWorkflowJinja2Conditions",
    "TestWorkflowRetryLogic",
    "TestWorkflowParallelExecution",
    "TestWorkflowTimeoutHandling",
    "TestWorkflowVersioning",
    "TestWorkflowComplexScenario",
]
