"""Performance tests for DML Nexus: High-Performance Workflow Orchestration Engine."""

from __future__ import annotations

import time
import pytest
from pathlib import Path
from click.testing import CliRunner

from dml_nexus.cli.app import cli


class TestTaskPerformance:
    """Test task execution performance."""

    def test_task_add_performance(self, cli_runner, temp_dir: Path) -> None:
        """Test performance of adding tasks."""
        import os
        os.chdir(temp_dir)
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        iterations = 100
        start = time.time()
        
        for i in range(iterations):
            cli_runner.invoke(
                cli,
                ["task", "add", f"task-{i}", "--cmd", f"echo task {i}"]
            )
        
        elapsed = time.time() - start
        avg_time = elapsed / iterations

        # Should add tasks in under 500ms on average (relaxed for CI/CD)
        assert avg_time < 0.5, f"Average task add time: {avg_time:.3f}s"

    def test_task_list_performance(self, cli_runner, temp_dir: Path) -> None:
        """Test performance of listing tasks."""
        import os
        os.chdir(temp_dir)
        cli_runner.invoke(cli, ["init", "--minimal"])
        
        # Add 100 tasks
        for i in range(100):
            cli_runner.invoke(
                cli,
                ["task", "add", f"task-{i}", "--cmd", f"echo {i}"]
            )
        
        # Time list operation
        start = time.time()
        for _ in range(10):
            cli_runner.invoke(cli, ["task", "list"])
        elapsed = time.time() - start

        avg_time = elapsed / 10
        # Should list tasks in under 1000ms on average (relaxed for CI/CD)
        assert avg_time < 1.0, f"Average list time: {avg_time:.3f}s"


class TestWorkflowPerformance:
    """Test workflow performance."""

    def test_workflow_parse_performance(self, temp_dir: Path) -> None:
        """Test workflow parsing performance."""
        from dml_nexus.services.workflow_parser import WorkflowParser
        
        # Create large workflow
        workflow_content = "name: perf-test\nsteps:\n"
        for i in range(50):
            workflow_content += f"  - name: step-{i}\n    command: echo {i}\n"
        
        workflow_file = temp_dir / "perf.yaml"
        workflow_file.write_text(workflow_content)
        
        parser = WorkflowParser()
        
        # Time parsing
        iterations = 20
        start = time.time()
        for _ in range(iterations):
            parser.parse_file(workflow_file)
        elapsed = time.time() - start
        
        avg_time = elapsed / iterations
        # Should parse in under 500ms (relaxed for CI/CD)
        assert avg_time < 0.5, f"Average parse time: {avg_time:.3f}s"


class TestDatabasePerformance:
    """Test database performance."""

    def test_database_query_performance(self, temp_dir: Path) -> None:
        """Test database query performance."""
        from dml_nexus.storage.database import init_database
        from dml_nexus.storage.task_repo import TaskRepository
        from dml_nexus.models import Task
        
        db = init_database(temp_dir / "test.db")
        repo = TaskRepository(db)
        
        # Add 1000 tasks
        for i in range(1000):
            task = Task(name=f"task-{i}", command=f"echo {i}")
            repo.add(task)
        
        # Time retrieval
        iterations = 10
        start = time.time()
        for _ in range(iterations):
            repo.get_all()
        elapsed = time.time() - start
        
        avg_time = elapsed / iterations
        # Should retrieve in under 200ms (relaxed for CI/CD)
        assert avg_time < 0.2, f"Average query time: {avg_time:.3f}s"
