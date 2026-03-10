"""Workflow manager."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dml_nexus.models.workflow import Workflow, WorkflowStatus


class WorkflowManager:
    """Manager for workflow operations."""

    def __init__(self, workflows_dir: Path) -> None:
        """Initialize workflow manager.

        Args:
            workflows_dir: Directory containing workflow files.
        """
        self.workflows_dir = workflows_dir
        self._workflows: dict[str, Workflow] = {}
        self._load()

    def _load(self) -> None:
        """Load workflows from directory."""
        if not self.workflows_dir.exists():
            return

        for workflow_file in self.workflows_dir.glob("*.yaml"):
            try:
                import yaml
                with open(workflow_file, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                    workflow = Workflow.from_dict(data)
                    self._workflows[workflow.name] = workflow
            except Exception:
                continue

        for workflow_file in self.workflows_dir.glob("*.json"):
            try:
                with open(workflow_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    workflow = Workflow.from_dict(data)
                    self._workflows[workflow.name] = workflow
            except Exception:
                continue

    def get(self, name: str) -> Workflow | None:
        """Get workflow by name."""
        return self._workflows.get(name)

    def list(self) -> list[Workflow]:
        """List all workflows."""
        return list(self._workflows.values())

    def save(self, workflow: Workflow) -> Workflow:
        """Save workflow."""
        self._workflows[workflow.name] = workflow
        workflow_file = self.workflows_dir / f"{workflow.name}.yaml"

        import yaml
        workflow_file.parent.mkdir(parents=True, exist_ok=True)
        with open(workflow_file, "w", encoding="utf-8") as f:
            yaml.safe_dump(workflow.to_dict(), f, default_flow_style=False)

        return workflow

    def remove(self, name: str) -> bool:
        """Remove workflow."""
        if name in self._workflows:
            del self._workflows[name]
            workflow_file = self.workflows_dir / f"{name}.yaml"
            if workflow_file.exists():
                workflow_file.unlink()
            return True
        return False
