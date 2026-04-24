"""Task repository for CRUD operations."""

from __future__ import annotations

import json
from typing import Any

from dml_nexus.models.task import Task
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database

logger = get_logger(__name__)


class TaskRepository:
    """Repository for Task entity CRUD operations."""

    def __init__(self, db: Database) -> None:
        """Initialize task repository.

        Args:
            db: Database instance.
        """
        self.db = db
        self._init_table()

    def _init_table(self) -> None:
        """Initialize tasks table."""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                command TEXT NOT NULL,
                description TEXT DEFAULT '',
                cwd TEXT,
                env TEXT DEFAULT '{}',
                timeout INTEGER,
                retry INTEGER DEFAULT 3,
                parallel INTEGER DEFAULT 0,
                depends_on TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

    def add(self, task: Task) -> Task:
        """Add a new task.

        Args:
            task: Task to add.

        Returns:
            Added task with ID.

        Raises:
            IntegrityError: If task name already exists.
        """
        cursor = self.db.execute(
            """
            INSERT INTO tasks (
                name, command, description, cwd, env, timeout,
                retry, parallel, depends_on, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                task.name,
                task.command,
                task.description,
                task.cwd,
                json.dumps(task.env),
                task.timeout,
                task.retry,
                1 if task.parallel else 0,
                json.dumps(task.depends_on),
                task.created_at,
                task.updated_at,
            ),
        )
        task.id = cursor.lastrowid
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("task_added", task_id=task.id, name=task.name)
        return task

    def get(self, task_id: int) -> Task | None:
        """Get task by ID.

        Args:
            task_id: Task ID.

        Returns:
            Task or None if not found.
        """
        row = self.db.fetchone("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return self._row_to_task(row) if row else None

    def get_by_name(self, name: str) -> Task | None:
        """Get task by name.

        Args:
            name: Task name.

        Returns:
            Task or None if not found.
        """
        row = self.db.fetchone("SELECT * FROM tasks WHERE name = ?", (name,))
        return self._row_to_task(row) if row else None

    def get_all(
        self, limit: int = 100, offset: int = 0
    ) -> list[Task]:
        """Get all tasks with pagination.

        Args:
            limit: Maximum number of results.
            offset: Offset for pagination.

        Returns:
            List of tasks.
        """
        rows = self.db.fetchall(
            "SELECT * FROM tasks ORDER BY name LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [self._row_to_task(row) for row in rows]

    def update(self, task: Task) -> Task:
        """Update an existing task.

        Args:
            task: Task with updated values.

        Returns:
            Updated task.

        Raises:
            ValueError: If task not found.
        """
        if task.id is None:
            raise ValueError("Task ID is required for update")

        self.db.execute(
            """
            UPDATE tasks SET
                name = ?, command = ?, description = ?, cwd = ?,
                env = ?, timeout = ?, retry = ?, parallel = ?,
                depends_on = ?, updated_at = ?
            WHERE id = ?
        """,
            (
                task.name,
                task.command,
                task.description,
                task.cwd,
                json.dumps(task.env),
                task.timeout,
                task.retry,
                1 if task.parallel else 0,
                json.dumps(task.depends_on),
                task.updated_at,
                task.id,
            ),
        )
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("task_updated", task_id=task.id, name=task.name)
        return task

    def delete(self, task_id: int) -> bool:
        """Delete a task by ID.

        Args:
            task_id: Task ID.

        Returns:
            True if deleted, False if not found.
        """
        cursor = self.db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("task_deleted", task_id=task_id)
        return deleted

    def delete_by_name(self, name: str) -> bool:
        """Delete a task by name.

        Args:
            name: Task name.

        Returns:
            True if deleted, False if not found.
        """
        cursor = self.db.execute("DELETE FROM tasks WHERE name = ?", (name,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("task_deleted", name=name)
        return deleted

    def search(self, query: str) -> list[Task]:
        """Search tasks by name or description.

        Args:
            query: Search query.

        Returns:
            List of matching tasks.
        """
        rows = self.db.fetchall(
            "SELECT * FROM tasks WHERE name LIKE ? OR description LIKE ?",
            (f"%{query}%", f"%{query}%"),
        )
        return [self._row_to_task(row) for row in rows]

    def count(self) -> int:
        """Get total number of tasks.

        Returns:
            Task count.
        """
        row = self.db.fetchone("SELECT COUNT(*) FROM tasks")
        return row[0] if row else 0

    def exists(self, name: str) -> bool:
        """Check if a task exists by name.

        Args:
            name: Task name.

        Returns:
            True if exists, False otherwise.
        """
        row = self.db.fetchone("SELECT 1 FROM tasks WHERE name = ? LIMIT 1", (name,))
        return row is not None

    def _row_to_task(self, row: tuple) -> Task:
        """Convert database row to Task.

        Args:
            row: Database row tuple.

        Returns:
            Task instance.
        """
        return Task(
            id=row[0],
            name=row[1],
            command=row[2],
            description=row[3] or "",
            cwd=row[4],
            env=json.loads(row[5] or "{}"),
            timeout=row[6],
            retry=row[7] or 3,
            parallel=bool(row[8] or 0),
            depends_on=json.loads(row[9] or "[]"),
            created_at=row[10],
            updated_at=row[11],
        )


__all__ = ["TaskRepository"]
