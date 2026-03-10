"""Task manager."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dml_nexus.models.task import Task, TaskStatus


class TaskManager:
    """Manager for task operations.

    Handles task CRUD operations and persistence.
    """

    def __init__(self, tasks_file: Path) -> None:
        """Initialize task manager.

        Args:
            tasks_file: Path to tasks JSON file.
        """
        self.tasks_file = tasks_file
        self._tasks: dict[str, Task] = {}
        self._load()

    def _load(self) -> None:
        """Load tasks from file."""
        if self.tasks_file.exists():
            with open(self.tasks_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for name, task_data in data.items():
                    self._tasks[name] = Task.from_dict(task_data)

    def _save(self) -> None:
        """Save tasks to file."""
        self.tasks_file.parent.mkdir(parents=True, exist_ok=True)
        data = {name: task.to_dict() for name, task in self._tasks.items()}
        with open(self.tasks_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def add(self, task: Task) -> Task:
        """Add a task.

        Args:
            task: Task to add.

        Returns:
            Added task.
        """
        self._tasks[task.name] = task
        self._save()
        return task

    def get(self, name: str) -> Task | None:
        """Get task by name.

        Args:
            name: Task name.

        Returns:
            Task or None if not found.
        """
        return self._tasks.get(name)

    def list(self) -> list[Task]:
        """List all tasks.

        Returns:
            List of tasks.
        """
        return list(self._tasks.values())

    def remove(self, name: str) -> bool:
        """Remove task.

        Args:
            name: Task name.

        Returns:
            True if removed, False if not found.
        """
        if name in self._tasks:
            del self._tasks[name]
            self._save()
            return True
        return False

    def clear(self) -> None:
        """Clear all tasks."""
        self._tasks.clear()
        self._save()

    def update_status(self, name: str, status: TaskStatus) -> None:
        """Update task status.

        Args:
            name: Task name.
            status: New status.
        """
        task = self.get(name)
        if task:
            task.status = status
            self._save()
