"""Plugin repository for CRUD operations."""

from __future__ import annotations

import json
from typing import Any

from dml_nexus.models.plugin import Plugin
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database

logger = get_logger(__name__)


class PluginRepository:
    """Repository for Plugin entity CRUD operations."""

    def __init__(self, db: Database) -> None:
        """Initialize plugin repository."""
        self.db = db
        self._init_table()

    def _init_table(self) -> None:
        """Initialize plugins table."""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS plugins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                version TEXT NOT NULL,
                description TEXT DEFAULT '',
                author TEXT DEFAULT '',
                path TEXT NOT NULL,
                enabled INTEGER DEFAULT 1,
                metadata TEXT DEFAULT '{}',
                installed_at TEXT NOT NULL
            )
        """)

    def add(self, plugin: Plugin) -> Plugin:
        """Add a new plugin."""
        cursor = self.db.execute(
            """
            INSERT INTO plugins (
                name, version, description, author, path,
                enabled, metadata, installed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                plugin.name,
                plugin.version,
                plugin.description,
                plugin.author,
                plugin.path,
                1 if plugin.enabled else 0,
                json.dumps(plugin.metadata),
                plugin.installed_at,
            ),
        )
        plugin.id = cursor.lastrowid
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("plugin_installed", plugin_id=plugin.id, name=plugin.name)
        return plugin

    def get(self, plugin_id: int) -> Plugin | None:
        """Get plugin by ID."""
        row = self.db.fetchone("SELECT * FROM plugins WHERE id = ?", (plugin_id,))
        return self._row_to_plugin(row) if row else None

    def get_by_name(self, name: str) -> Plugin | None:
        """Get plugin by name."""
        row = self.db.fetchone("SELECT * FROM plugins WHERE name = ?", (name,))
        return self._row_to_plugin(row) if row else None

    def get_all(self, limit: int = 100, offset: int = 0) -> list[Plugin]:
        """Get all plugins with pagination."""
        rows = self.db.fetchall(
            "SELECT * FROM plugins ORDER BY name LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [self._row_to_plugin(row) for row in rows]

    def get_enabled(self) -> list[Plugin]:
        """Get all enabled plugins."""
        rows = self.db.fetchall("SELECT * FROM plugins WHERE enabled = 1")
        return [self._row_to_plugin(row) for row in rows]

    def update(self, plugin: Plugin) -> Plugin:
        """Update an existing plugin."""
        if plugin.id is None:
            raise ValueError("Plugin ID is required for update")

        self.db.execute(
            """
            UPDATE plugins SET
                name = ?, version = ?, description = ?, author = ?,
                path = ?, enabled = ?, metadata = ?
            WHERE id = ?
        """,
            (
                plugin.name,
                plugin.version,
                plugin.description,
                plugin.author,
                plugin.path,
                1 if plugin.enabled else 0,
                json.dumps(plugin.metadata),
                plugin.id,
            ),
        )
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("plugin_updated", plugin_id=plugin.id)
        return plugin

    def delete(self, plugin_id: int) -> bool:
        """Delete a plugin by ID."""
        cursor = self.db.execute("DELETE FROM plugins WHERE id = ?", (plugin_id,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("plugin_deleted", plugin_id=plugin_id)
        return deleted

    def delete_by_name(self, name: str) -> bool:
        """Delete a plugin by name."""
        cursor = self.db.execute("DELETE FROM plugins WHERE name = ?", (name,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("plugin_deleted", name=name)
        return deleted

    def set_enabled(self, name: str, enabled: bool) -> bool:
        """Enable or disable a plugin."""
        cursor = self.db.execute(
            "UPDATE plugins SET enabled = ? WHERE name = ?",
            (1 if enabled else 0, name),
        )
        return cursor.rowcount > 0

    def exists(self, name: str) -> bool:
        """Check if a plugin exists."""
        row = self.db.fetchone("SELECT 1 FROM plugins WHERE name = ? LIMIT 1", (name,))
        return row is not None

    def _row_to_plugin(self, row: tuple) -> Plugin:
        """Convert database row to Plugin."""
        return Plugin(
            id=row[0],
            name=row[1],
            version=row[2],
            description=row[3] or "",
            author=row[4] or "",
            path=row[5],
            enabled=bool(row[6] or 1),
            metadata=json.loads(row[7] or "{}"),
            installed_at=row[8],
        )


__all__ = ["PluginRepository"]
