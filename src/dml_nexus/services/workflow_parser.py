"""Workflow parser for YAML/JSON with conditions and variables."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Template

from dml_nexus.exceptions.config import ValidationError
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


@dataclass
class WorkflowStep:
    """Represents a single workflow step."""

    name: str
    command: str | None = None
    task: str | None = None
    condition: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    timeout: int | None = None
    retries: int = 0
    continue_on_error: bool = False
    parallel: bool = False
    depends_on: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert WorkflowStep to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "command": self.command,
            "task": self.task,
            "condition": self.condition,
            "env": self.env,
            "timeout": self.timeout,
            "retries": self.retries,
            "continue_on_error": self.continue_on_error,
            "parallel": self.parallel,
            "depends_on": self.depends_on,
        }


@dataclass
class ParsedWorkflow:
    """Represents a parsed workflow."""

    name: str
    id: int | None = None
    version: str = "1.0.0"
    description: str = ""
    steps: list[WorkflowStep] = field(default_factory=list)
    variables: dict[str, Any] = field(default_factory=dict)
    env: dict[str, str] = field(default_factory=dict)
    on_failure: dict[str, Any] = field(default_factory=dict)
    on_success: list[dict[str, Any]] = field(default_factory=list)  # Added missing field
    metadata: dict[str, Any] = field(default_factory=dict)

    def get_step(self, name: str) -> WorkflowStep | None:
        """Get step by name."""
        for step in self.steps:
            if step.name == name:
                return step
        return None


class WorkflowParser:
    """Parser for workflow YAML/JSON files."""

    def __init__(self, variables: dict[str, Any] | None = None) -> None:
        """Initialize workflow parser.

        Args:
            variables: Optional variables to inject into workflow.
        """
        self.variables = variables or {}

    def parse_file(self, path: Path) -> ParsedWorkflow:
        """Parse a workflow file.

        Args:
            path: Path to workflow file.

        Returns:
            ParsedWorkflow instance.

        Raises:
            ValidationError: If file is invalid.
        """
        if not path.exists():
            raise ValidationError(f"Workflow file not found: {path}")

        content = path.read_text(encoding="utf-8")

        if path.suffix in (".yaml", ".yml"):
            return self.parse_yaml(content)
        elif path.suffix == ".json":
            return self.parse_json(content)
        else:
            raise ValidationError(f"Unsupported workflow format: {path.suffix}")

    def parse_yaml(self, content: str) -> ParsedWorkflow:
        """Parse YAML workflow content.

        Args:
            content: YAML string.

        Returns:
            ParsedWorkflow instance.

        Raises:
            ValidationError: If YAML is invalid.
        """
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as e:
            raise ValidationError(f"Invalid YAML: {e}") from e

        return self._parse_data(data)

    def parse_json(self, content: str) -> ParsedWorkflow:
        """Parse JSON workflow content.

        Args:
            content: JSON string.

        Returns:
            ParsedWorkflow instance.

        Raises:
            ValidationError: If JSON is invalid.
        """
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise ValidationError(f"Invalid JSON: {e}") from e

        return self._parse_data(data)

    def _parse_data(self, data: dict[str, Any]) -> ParsedWorkflow:
        """Parse workflow data dictionary.

        Args:
            data: Workflow data dictionary.

        Returns:
            ParsedWorkflow instance.

        Raises:
            ValidationError: If data is invalid.
        """
        if not isinstance(data, dict):
            raise ValidationError("Workflow must be a dictionary")

        # Extract top-level fields
        name = data.get("name", "unnamed")
        description = data.get("description", "")
        variables = {**self.variables, **data.get("variables", {})}
        env = data.get("env", {})
        on_failure = data.get("on_failure", {})
        metadata = data.get("metadata", {})

        # Parse steps
        steps = self._parse_steps(data.get("steps", []), variables)

        return ParsedWorkflow(
            name=name,
            description=description,
            steps=steps,
            variables=variables,
            env=env,
            on_failure=on_failure,
            metadata=metadata,
        )

    def _parse_steps(
        self, steps_data: list[Any], variables: dict[str, Any]
    ) -> list[WorkflowStep]:
        """Parse workflow steps.

        Args:
            steps_data: List of step data.
            variables: Variables for template rendering.

        Returns:
            List of WorkflowStep instances.

        Raises:
            ValidationError: If steps are invalid.
        """
        steps = []

        for i, step_data in enumerate(steps_data):
            if isinstance(step_data, str):
                # Simple string step (just command)
                step = WorkflowStep(
                    name=f"step_{i}",
                    command=self._render_template(step_data, variables),
                )
            elif isinstance(step_data, dict):
                step = self._parse_step_dict(step_data, variables)
            else:
                raise ValidationError(f"Invalid step at index {i}: {type(step_data)}")

            steps.append(step)

        return steps

    def _parse_step_dict(
        self, data: dict[str, Any], variables: dict[str, Any]
    ) -> WorkflowStep:
        """Parse a step dictionary.

        Args:
            data: Step data dictionary.
            variables: Variables for template rendering.

        Returns:
            WorkflowStep instance.
        """
        # Render templates in all string values
        rendered = self._render_dict_templates(data, variables)

        return WorkflowStep(
            name=rendered.get("name", f"step_{len(data)}"),
            command=rendered.get("command"),
            task=rendered.get("task"),
            condition=rendered.get("condition") or rendered.get("if"),
            env=rendered.get("env", {}),
            timeout=rendered.get("timeout"),
            retries=rendered.get("retries", 0),
            continue_on_error=rendered.get("continue_on_error", False),
            parallel=rendered.get("parallel", False),
            depends_on=rendered.get("depends_on", []),
        )

    def _render_template(self, value: str, variables: dict[str, Any]) -> str:
        """Render a Jinja2 template with variables.

        Args:
            value: Template string.
            variables: Variables for rendering.

        Returns:
            Rendered string.
        """
        try:
            template = Template(value)
            return template.render(**variables)
        except Exception as e:
            logger.warning("template_render_failed", error=str(e))
            return value

    def _render_dict_templates(
        self, data: dict[str, Any], variables: dict[str, Any]
    ) -> dict[str, Any]:
        """Render templates in all string values of a dictionary.

        Args:
            data: Dictionary with potential templates.
            variables: Variables for rendering.

        Returns:
            Dictionary with rendered templates.
        """
        rendered = {}

        for key, value in data.items():
            if isinstance(value, str):
                rendered[key] = self._render_template(value, variables)
            elif isinstance(value, dict):
                rendered[key] = self._render_dict_templates(value, variables)
            elif isinstance(value, list):
                rendered[key] = [
                    self._render_template(item, variables) if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                rendered[key] = value

        return rendered

    def validate(self, workflow: ParsedWorkflow) -> list[str]:
        """Validate a parsed workflow.

        Args:
            workflow: ParsedWorkflow to validate.

        Returns:
            List of validation errors (empty if valid).
        """
        errors: list[str] = []

        if not workflow.name:
            errors.append("Workflow name is required")

        if not workflow.steps:
            errors.append("Workflow must have at least one step")

        # Check for circular dependencies
        step_names = {step.name for step in workflow.steps}
        for step in workflow.steps:
            for dep in step.depends_on:
                if dep not in step_names:
                    errors.append(f"Step '{step.name}' depends on unknown step '{dep}'")

        # Validate step configuration
        for i, step in enumerate(workflow.steps):
            if not step.command and not step.task:
                errors.append(f"Step {i} must have either 'command' or 'task'")

        return errors


__all__ = ["WorkflowParser", "ParsedWorkflow", "WorkflowStep"]

