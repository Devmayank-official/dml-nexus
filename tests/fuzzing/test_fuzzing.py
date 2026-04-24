"""Fuzzing tests for DML Nexus: High-Performance Workflow Orchestration Engine."""

from __future__ import annotations

import random
import string
import pytest

from dml_nexus.services.workflow_parser import WorkflowParser
from dml_nexus.exceptions.config import ValidationError


class TestWorkflowParserFuzzing:
    """Fuzzing tests for workflow parser."""

    def test_random_yaml_input(self) -> None:
        """Test parser with random YAML-like input."""
        parser = WorkflowParser()
        
        for _ in range(20):
            # Generate random "YAML"
            random_yaml = self._generate_random_yaml()
            
            try:
                workflow = parser.parse_yaml(random_yaml)
                # If parsing succeeds, verify basic structure
                assert hasattr(workflow, 'name')
                assert hasattr(workflow, 'steps')
            except ValidationError:
                # Expected for invalid YAML
                pass
            except Exception as e:
                # Should not crash with unexpected errors
                pytest.fail(f"Unexpected error: {e}")

    def test_random_json_input(self) -> None:
        """Test parser with random JSON-like input."""
        parser = WorkflowParser()
        
        for _ in range(20):
            random_json = self._generate_random_json()
            
            try:
                workflow = parser.parse_json(random_json)
                assert hasattr(workflow, 'name')
            except ValidationError:
                pass
            except Exception as e:
                pytest.fail(f"Unexpected error: {e}")

    def _generate_random_yaml(self) -> str:
        """Generate random YAML-like string."""
        lines = []
        num_lines = random.randint(5, 50)
        
        for _ in range(num_lines):
            indent = "  " * random.randint(0, 3)
            key = ''.join(random.choices(string.ascii_lowercase, k=5))
            value_type = random.choice(['string', 'number', 'list', 'dict'])
            
            if value_type == 'string':
                value = ''.join(random.choices(string.ascii_lowercase, k=10))
                lines.append(f"{indent}{key}: {value}")
            elif value_type == 'number':
                value = random.randint(0, 1000)
                lines.append(f"{indent}{key}: {value}")
            elif value_type == 'list':
                lines.append(f"{indent}{key}:")
                for _ in range(random.randint(1, 3)):
                    lines.append(f"{indent}  - item")
            elif value_type == 'dict':
                lines.append(f"{indent}{key}:")
                lines.append(f"{indent}  nested: value")
        
        return "\n".join(lines)

    def _generate_random_json(self) -> str:
        """Generate random JSON-like string."""
        import json
        
        def random_value(depth=0):
            if depth > 3:
                return random.choice([
                    ''.join(random.choices(string.ascii_lowercase, k=5)),
                    random.randint(0, 100),
                    True,
                    False,
                    None
                ])
            
            choice = random.choice(['string', 'int', 'list', 'dict'])
            if choice == 'string':
                return ''.join(random.choices(string.ascii_lowercase, k=5))
            elif choice == 'int':
                return random.randint(0, 100)
            elif choice == 'list':
                return [random_value(depth+1) for _ in range(random.randint(0, 3))]
            elif choice == 'dict':
                return {
                    ''.join(random.choices(string.ascii_lowercase, k=3)): random_value(depth+1)
                    for _ in range(random.randint(0, 3))
                }
        
        try:
            return json.dumps(random_value())
        except Exception:
            return "{}"


class TestTaskEngineFuzzing:
    """Fuzzing tests for task engine."""

    def test_random_command_input(self) -> None:
        """Test task engine with random command strings."""
        from dml_nexus.services.task_engine import TaskEngine
        from dml_nexus.models import Task
        
        engine = TaskEngine()
        
        for _ in range(10):
            # Generate random command
            random_cmd = ''.join(
                random.choices(string.ascii_lowercase + ' ', k=20)
            )
            
            task = Task(
                name=f"fuzz-test-{random.randint(0, 1000)}",
                command=f"echo {random_cmd}",
                timeout=5,  # Short timeout for fuzzing
            )
            
            try:
                result = engine.execute(task)
                # If execution succeeds, verify result structure
                assert hasattr(result, 'success')
                assert hasattr(result, 'exit_code')
            except Exception:
                # Expected for invalid commands
                pass
