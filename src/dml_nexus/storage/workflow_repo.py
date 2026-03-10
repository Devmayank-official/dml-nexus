"""Workflow repository for CRUD operations with versioning and execution history.

Enhanced for v0.1.0 with:
- Workflow versioning
- Execution history tracking
- Step execution details
- Import/Export (YAML/JSON)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from dml_nexus.models.workflow import Workflow, WorkflowStatus
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database

logger = get_logger(__name__)


class WorkflowRepository:
    """Repository for Workflow entity CRUD operations."""

    def __init__(self, db: Database) -> None:
        """Initialize workflow repository."""
        self.db = db
        self._init_table()

    def _init_table(self) -> None:
        """Initialize workflows table."""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                path TEXT NOT NULL,
                content TEXT DEFAULT '{}',
                variables TEXT DEFAULT '{}',
                env TEXT DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

    def add(self, workflow: Workflow) -> Workflow:
        """Add a new workflow."""
        cursor = self.db.execute(
            """
            INSERT INTO workflows (
                name, description, path, content, variables, env,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                workflow.name,
                workflow.description,
                workflow.path,
                json.dumps(workflow.content),
                json.dumps(workflow.variables),
                json.dumps(workflow.env),
                workflow.status.value,
                workflow.created_at,
                workflow.updated_at,
            ),
        )
        workflow.id = cursor.lastrowid
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("workflow_added", workflow_id=workflow.id, name=workflow.name)
        return workflow

    def get(self, workflow_id: int) -> Workflow | None:
        """Get workflow by ID."""
        row = self.db.fetchone("SELECT * FROM workflows WHERE id = ?", (workflow_id,))
        return self._row_to_workflow(row) if row else None

    def get_by_name(self, name: str) -> Workflow | None:
        """Get workflow by name."""
        row = self.db.fetchone("SELECT * FROM workflows WHERE name = ?", (name,))
        return self._row_to_workflow(row) if row else None

    def get_all(self, limit: int = 100, offset: int = 0) -> list[Workflow]:
        """Get all workflows with pagination."""
        rows = self.db.fetchall(
            "SELECT * FROM workflows ORDER BY name LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [self._row_to_workflow(row) for row in rows]

    def update(self, workflow: Workflow) -> Workflow:
        """Update an existing workflow."""
        if workflow.id is None:
            raise ValueError("Workflow ID is required for update")

        self.db.execute(
            """
            UPDATE workflows SET
                name = ?, description = ?, path = ?, content = ?,
                variables = ?, env = ?, status = ?, updated_at = ?
            WHERE id = ?
        """,
            (
                workflow.name,
                workflow.description,
                workflow.path,
                json.dumps(workflow.content),
                json.dumps(workflow.variables),
                json.dumps(workflow.env),
                workflow.status.value,
                workflow.updated_at,
                workflow.id,
            ),
        )
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("workflow_updated", workflow_id=workflow.id)
        return workflow

    def delete(self, workflow_id: int) -> bool:
        """Delete a workflow by ID."""
        cursor = self.db.execute("DELETE FROM workflows WHERE id = ?", (workflow_id,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("workflow_deleted", workflow_id=workflow_id)
        return deleted

    def delete_by_name(self, name: str) -> bool:
        """Delete a workflow by name."""
        cursor = self.db.execute("DELETE FROM workflows WHERE name = ?", (name,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("workflow_deleted", name=name)
        return deleted

    def update_status(self, workflow_id: int, status: WorkflowStatus) -> bool:
        """Update workflow status."""
        cursor = self.db.execute(
            "UPDATE workflows SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (status.value, workflow_id),
        )
        return cursor.rowcount > 0

    def _row_to_workflow(self, row: tuple) -> Workflow:
        """Convert database row to Workflow."""
        return Workflow(
            id=row[0],
            name=row[1],
            description=row[2] or "",
            path=row[3],
            content=json.loads(row[4] or "{}"),
            variables=json.loads(row[5] or "{}"),
            env=json.loads(row[6] or "{}"),
            status=WorkflowStatus(row[7]),
            created_at=row[8],
            updated_at=row[9],
        )

    # =============================================================================
    # WORKFLOW VERSIONING
    # =============================================================================

    def create_version(
        self,
        workflow_id: int,
        version: str,
        description: str = "",
        content: dict[str, Any] | None = None,
        variables: dict[str, Any] | None = None,
        env: dict[str, str] | None = None,
        created_by: str = "system",
    ) -> int:
        """Create a new workflow version.

        Args:
            workflow_id: Workflow ID.
            version: Version string (e.g., "1.0.0").
            description: Version description.
            content: Workflow content.
            variables: Workflow variables.
            env: Environment variables.
            created_by: User who created the version.

        Returns:
            New version ID.
        """
        workflow = self.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        cursor = self.db.execute(
            """
            INSERT INTO workflow_versions (
                workflow_id, version, description, content, variables, env,
                created_at, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                workflow_id,
                version,
                description,
                json.dumps(content or workflow.content),
                json.dumps(variables or workflow.variables),
                json.dumps(env or workflow.env),
                datetime.now(timezone.utc).isoformat(),
                created_by,
            ),
        )

        # Update workflow version
        workflow.version = version
        workflow.updated_at = datetime.now(timezone.utc).isoformat()
        self.update(workflow)

        version_id = cursor.lastrowid
        logger.info(
            "workflow_version_created",
            workflow_id=workflow_id,
            version_id=version_id,
            version=version,
        )
        return version_id

    def get_versions(self, workflow_id: int) -> list[dict[str, Any]]:
        """Get all versions of a workflow.

        Args:
            workflow_id: Workflow ID.

        Returns:
            List of version dictionaries.
        """
        rows = self.db.fetchall(
            """
            SELECT id, version, description, created_at, created_by
            FROM workflow_versions
            WHERE workflow_id = ?
            ORDER BY created_at DESC
        """,
            (workflow_id,),
        )

        return [
            {
                "id": row[0],
                "version": row[1],
                "description": row[2],
                "created_at": row[3],
                "created_by": row[4],
            }
            for row in rows
        ]

    def get_version(self, version_id: int) -> dict[str, Any] | None:
        """Get a specific workflow version.

        Args:
            version_id: Version ID.

        Returns:
            Version dictionary or None.
        """
        row = self.db.fetchone(
            "SELECT * FROM workflow_versions WHERE id = ?",
            (version_id,),
        )

        if not row:
            return None

        return {
            "id": row[0],
            "workflow_id": row[1],
            "version": row[2],
            "description": row[3],
            "content": json.loads(row[4] or "{}"),
            "variables": json.loads(row[5] or "{}"),
            "env": json.loads(row[6] or "{}"),
            "created_at": row[7],
            "created_by": row[8],
        }

    # =============================================================================
    # EXECUTION HISTORY
    # =============================================================================

    def create_execution(
        self,
        workflow_id: int,
        workflow_name: str,
        workflow_version: str = "1.0.0",
        trigger: str = "manual",
        triggered_by: str = "system",
        global_timeout: int | None = None,
        parallel_limit: int = 3,
    ) -> int:
        """Create a new workflow execution record.

        Args:
            workflow_id: Workflow ID.
            workflow_name: Workflow name.
            workflow_version: Workflow version.
            trigger: Trigger type (manual, scheduled, api).
            triggered_by: User or system that triggered.
            global_timeout: Global timeout in seconds.
            parallel_limit: Parallel execution limit.

        Returns:
            Execution ID.
        """
        cursor = self.db.execute(
            """
            INSERT INTO workflow_executions_enhanced (
                workflow_id, workflow_name, workflow_version, status, trigger,
                triggered_by, started_at, global_timeout, parallel_limit
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                workflow_id,
                workflow_name,
                workflow_version,
                "running",
                trigger,
                triggered_by,
                datetime.now(timezone.utc).isoformat(),
                global_timeout,
                parallel_limit,
            ),
        )

        execution_id = cursor.lastrowid

        # Update workflow last execution
        self.db.execute(
            """
            UPDATE workflows SET
                last_execution_id = ?,
                total_executions = total_executions + 1,
                updated_at = ?
            WHERE id = ?
        """,
            (execution_id, datetime.now(timezone.utc).isoformat(), workflow_id),
        )

        logger.info(
            "workflow_execution_created",
            execution_id=execution_id,
            workflow_name=workflow_name,
        )
        return execution_id

    def update_execution(
        self,
        execution_id: int,
        status: str,
        duration_ms: float = 0.0,
        error: str | None = None,
        steps_total: int = 0,
        steps_completed: int = 0,
        steps_failed: int = 0,
        steps_skipped: int = 0,
    ) -> bool:
        """Update workflow execution record.

        Args:
            execution_id: Execution ID.
            status: Execution status.
            duration_ms: Duration in milliseconds.
            error: Error message if failed.
            steps_total: Total steps.
            steps_completed: Completed steps.
            steps_failed: Failed steps.
            steps_skipped: Skipped steps.

        Returns:
            True if updated successfully.
        """
        cursor = self.db.execute(
            """
            UPDATE workflow_executions_enhanced SET
                status = ?,
                completed_at = ?,
                duration_ms = ?,
                error = ?,
                steps_total = ?,
                steps_completed = ?,
                steps_failed = ?,
                steps_skipped = ?
            WHERE id = ?
        """,
            (
                status,
                datetime.now(timezone.utc).isoformat(),
                duration_ms,
                error,
                steps_total,
                steps_completed,
                steps_failed,
                steps_skipped,
                execution_id,
            ),
        )

        # Update workflow execution statistics
        workflow_id_row = self.db.fetchone(
            "SELECT workflow_id FROM workflow_executions_enhanced WHERE id = ?",
            (execution_id,),
        )

        if workflow_id_row:
            workflow_id = workflow_id_row[0]
            if status == "completed":
                self.db.execute(
                    """
                    UPDATE workflows SET
                        successful_executions = successful_executions + 1,
                        last_run = ?
                    WHERE id = ?
                """,
                    (datetime.now(timezone.utc).isoformat(), workflow_id),
                )
            elif status == "failed":
                self.db.execute(
                    """
                    UPDATE workflows SET
                        failed_executions = failed_executions + 1
                    WHERE id = ?
                """,
                    (workflow_id,),
                )

        return cursor.rowcount > 0

    def add_step_execution(
        self,
        execution_id: int,
        step_name: str,
        step_command: str,
        status: str,
        exit_code: int | None = None,
        output: str = "",
        error: str = "",
        duration_ms: float = 0.0,
        retries: int = 0,
        condition: str | None = None,
        skipped_reason: str | None = None,
    ) -> int:
        """Add a step execution record.

        Args:
            execution_id: Execution ID.
            step_name: Step name.
            step_command: Step command.
            status: Step status.
            exit_code: Exit code.
            output: Step output.
            error: Error message.
            duration_ms: Duration in milliseconds.
            retries: Number of retries.
            condition: Step condition.
            skipped_reason: Reason if skipped.

        Returns:
            Step execution ID.
        """
        cursor = self.db.execute(
            """
            INSERT INTO workflow_step_executions (
                execution_id, step_name, step_command, status, exit_code,
                output, error, started_at, completed_at, duration_ms, retries,
                condition, skipped_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                execution_id,
                step_name,
                step_command,
                status,
                exit_code,
                output,
                error,
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat(),
                duration_ms,
                retries,
                condition,
                skipped_reason,
            ),
        )

        return cursor.lastrowid

    def get_execution_history(
        self,
        workflow_id: int,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Get execution history for a workflow.

        Args:
            workflow_id: Workflow ID.
            limit: Maximum number of executions to return.

        Returns:
            List of execution dictionaries.
        """
        rows = self.db.fetchall(
            """
            SELECT id, workflow_name, workflow_version, status, trigger,
                   triggered_by, started_at, completed_at, duration_ms, error,
                   steps_total, steps_completed, steps_failed, steps_skipped
            FROM workflow_executions_enhanced
            WHERE workflow_id = ?
            ORDER BY started_at DESC
            LIMIT ?
        """,
            (workflow_id, limit),
        )

        return [
            {
                "id": row[0],
                "workflow_name": row[1],
                "workflow_version": row[2],
                "status": row[3],
                "trigger": row[4],
                "triggered_by": row[5],
                "started_at": row[6],
                "completed_at": row[7],
                "duration_ms": row[8],
                "error": row[9],
                "steps_total": row[10],
                "steps_completed": row[11],
                "steps_failed": row[12],
                "steps_skipped": row[13],
            }
            for row in rows
        ]

    def get_execution_details(self, execution_id: int) -> dict[str, Any] | None:
        """Get detailed execution information including step executions.

        Args:
            execution_id: Execution ID.

        Returns:
            Execution details dictionary or None.
        """
        # Get execution record
        row = self.db.fetchone(
            """
            SELECT * FROM workflow_executions_enhanced
            WHERE id = ?
        """,
            (execution_id,),
        )

        if not row:
            return None

        # Get step executions
        step_rows = self.db.fetchall(
            """
            SELECT step_name, status, exit_code, duration_ms, retries, error
            FROM workflow_step_executions
            WHERE execution_id = ?
            ORDER BY started_at
        """,
            (execution_id,),
        )

        steps = [
            {
                "step_name": row[0],
                "status": row[1],
                "exit_code": row[2],
                "duration_ms": row[3],
                "retries": row[4],
                "error": row[5],
            }
            for row in step_rows
        ]

        return {
            "id": row[0],
            "workflow_id": row[1],
            "workflow_name": row[2],
            "workflow_version": row[3],
            "status": row[4],
            "trigger": row[5],
            "triggered_by": row[6],
            "started_at": row[7],
            "completed_at": row[8],
            "duration_ms": row[9],
            "error": row[10],
            "steps_total": row[11],
            "steps_completed": row[12],
            "steps_failed": row[13],
            "steps_skipped": row[14],
            "global_timeout": row[15],
            "parallel_limit": row[16],
            "metadata": json.loads(row[17] or "{}"),
            "steps": steps,
        }

    # =============================================================================
    # IMPORT / EXPORT
    # =============================================================================

    def export_workflow(
        self,
        workflow_id: int,
        format: str = "yaml",
        include_history: bool = False,
    ) -> str:
        """Export workflow to YAML or JSON format.

        Args:
            workflow_id: Workflow ID.
            format: Export format ("yaml" or "json").
            include_history: Include execution history (default False).

        Returns:
            Exported workflow as YAML/JSON string.

        Raises:
            ValueError: If workflow not found or invalid format.
        """
        workflow = self.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        if format.lower() not in ("yaml", "json"):
            raise ValueError(f"Invalid format: {format}. Use 'yaml' or 'json'.")

        # Build export data
        export_data: dict[str, Any] = {
            "name": workflow.name,
            "description": workflow.description,
            "version": workflow.version or "1.0.0",
            "variables": workflow.variables,
            "env": workflow.env,
            "steps": [],
        }

        # Add steps
        for step in workflow.steps:
            step_data: dict[str, Any] = {
                "name": step.name,
                "command": step.command,
            }
            if step.description:
                step_data["description"] = step.description
            if step.depends_on:
                step_data["depends_on"] = step.depends_on
            if step.timeout:
                step_data["timeout"] = step.timeout
            if step.retries:
                step_data["retries"] = step.retries
            if step.condition:
                step_data["condition"] = step.condition
            if step.env:
                step_data["env"] = step.env

            export_data["steps"].append(step_data)

        # Add hooks
        if workflow.on_success:
            export_data["on_success"] = workflow.on_success
        if workflow.on_failure:
            export_data["on_failure"] = workflow.on_failure

        # Add execution history if requested
        if include_history:
            export_data["history"] = self.get_execution_history(workflow_id, limit=10)

        # Export to requested format
        if format.lower() == "json":
            return json.dumps(export_data, indent=2, ensure_ascii=False)
        else:  # yaml
            return yaml.safe_dump(export_data, default_flow_style=False, allow_unicode=True, sort_keys=False)

    def export_workflow_to_file(
        self,
        workflow_id: int,
        path: Path | str,
        format: str = "yaml",
        include_history: bool = False,
    ) -> Path:
        """Export workflow to file.

        Args:
            workflow_id: Workflow ID.
            path: Output file path.
            format: Export format ("yaml" or "json").
            include_history: Include execution history.

        Returns:
            Path to exported file.
        """
        content = self.export_workflow(workflow_id, format, include_history)
        output_path = Path(path)
        output_path.write_text(content, encoding="utf-8")
        logger.info("workflow_exported", workflow_id=workflow_id, path=str(output_path))
        return output_path

    def import_workflow(
        self,
        content: str,
        format: str = "yaml",
        name: str | None = None,
        update_existing: bool = False,
    ) -> Workflow:
        """Import workflow from YAML or JSON content.

        Args:
            content: YAML or JSON content string.
            format: Content format ("yaml" or "json").
            name: Optional workflow name (overrides content).
            update_existing: Update existing workflow if name matches.

        Returns:
            Imported Workflow object.

        Raises:
            ValueError: If content is invalid or workflow already exists.
        """
        # Parse content
        try:
            if format.lower() == "json":
                data = json.loads(content)
            else:  # yaml
                data = yaml.safe_load(content)
        except (json.JSONDecodeError, yaml.YAMLError) as e:
            raise ValueError(f"Invalid {format} content: {e}") from e

        # Validate required fields
        if "name" not in data:
            raise ValueError("Workflow 'name' is required")

        if "steps" not in data or not data["steps"]:
            raise ValueError("Workflow must have at least one 'step'")

        # Create workflow from data
        workflow = Workflow(
            id=None,
            name=name or data.get("name", "imported"),
            description=data.get("description", ""),
            version=data.get("version", "1.0.0"),
            variables=data.get("variables", {}),
            env=data.get("env", {}),
            steps=[],
            on_success=data.get("on_success", []),
            on_failure=data.get("on_failure", []),
            status=WorkflowStatus.PENDING,
            created_at=datetime.now(timezone.utc).isoformat(),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )

        # Parse steps
        for step_data in data.get("steps", []):
            from dml_nexus.models.workflow import WorkflowStep

            step = WorkflowStep(
                name=step_data.get("name", f"step_{len(workflow.steps)}"),
                command=step_data.get("command", ""),
                description=step_data.get("description", ""),
                depends_on=step_data.get("depends_on", []),
                timeout=step_data.get("timeout", 300),
                retries=step_data.get("retries", 0),
                condition=step_data.get("condition"),
                env=step_data.get("env", {}),
            )
            workflow.steps.append(step)

        # Check if workflow exists
        existing = self.get_by_name(workflow.name)
        if existing:
            if update_existing:
                workflow.id = existing.id
                self.update(workflow)
                logger.info("workflow_imported_updated", name=workflow.name)
            else:
                raise ValueError(
                    f"Workflow '{workflow.name}' already exists. Use update_existing=True to update."
                )
        else:
            self.add(workflow)
            logger.info("workflow_imported", name=workflow.name)

        return workflow

    def import_workflow_from_file(
        self,
        path: Path | str,
        name: str | None = None,
        update_existing: bool = False,
    ) -> Workflow:
        """Import workflow from file.

        Args:
            path: Path to workflow file (YAML or JSON).
            name: Optional workflow name (overrides file content).
            update_existing: Update existing workflow if name matches.

        Returns:
            Imported Workflow object.
        """
        file_path = Path(path)
        if not file_path.exists():
            raise ValueError(f"File not found: {file_path}")

        content = file_path.read_text(encoding="utf-8")
        format = "json" if file_path.suffix == ".json" else "yaml"

        return self.import_workflow(content, format, name, update_existing)


__all__ = ["WorkflowRepository"]
