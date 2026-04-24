"""Profile repository for CRUD operations."""

from __future__ import annotations

import json
from typing import Any

from dml_nexus.models.profile import Profile, ProfileType
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database

logger = get_logger(__name__)


class ProfileRepository:
    """Repository for Profile entity CRUD operations."""

    def __init__(self, db: Database) -> None:
        """Initialize profile repository."""
        self.db = db
        self._init_table()

    def _init_table(self) -> None:
        """Initialize profiles table."""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL DEFAULT 'custom',
                description TEXT DEFAULT '',
                env TEXT DEFAULT '{}',
                config TEXT DEFAULT '{}',
                is_active INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

    def add(self, profile: Profile) -> Profile:
        """Add a new profile."""
        cursor = self.db.execute(
            """
            INSERT INTO profiles (
                name, type, description, env, config, is_active,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                profile.name,
                profile.type.value,
                profile.description,
                json.dumps(profile.env),
                json.dumps(profile.config),
                1 if profile.is_active else 0,
                profile.created_at,
                profile.updated_at,
            ),
        )
        profile.id = cursor.lastrowid
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("profile_added", profile_id=profile.id, name=profile.name)
        return profile

    def get(self, profile_id: int) -> Profile | None:
        """Get profile by ID."""
        row = self.db.fetchone("SELECT * FROM profiles WHERE id = ?", (profile_id,))
        return self._row_to_profile(row) if row else None

    def get_by_name(self, name: str) -> Profile | None:
        """Get profile by name."""
        row = self.db.fetchone("SELECT * FROM profiles WHERE name = ?", (name,))
        return self._row_to_profile(row) if row else None

    def get_all(self, limit: int = 100, offset: int = 0) -> list[Profile]:
        """Get all profiles with pagination."""
        rows = self.db.fetchall(
            "SELECT * FROM profiles ORDER BY name LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [self._row_to_profile(row) for row in rows]

    def get_active(self) -> Profile | None:
        """Get the currently active profile."""
        row = self.db.fetchone("SELECT * FROM profiles WHERE is_active = 1 LIMIT 1")
        return self._row_to_profile(row) if row else None

    def update(self, profile: Profile) -> Profile:
        """Update an existing profile."""
        if profile.id is None:
            raise ValueError("Profile ID is required for update")

        self.db.execute(
            """
            UPDATE profiles SET
                name = ?, type = ?, description = ?, env = ?,
                config = ?, is_active = ?, updated_at = ?
            WHERE id = ?
        """,
            (
                profile.name,
                profile.type.value,
                profile.description,
                json.dumps(profile.env),
                json.dumps(profile.config),
                1 if profile.is_active else 0,
                profile.updated_at,
                profile.id,
            ),
        )
        # Commit the transaction
        conn = self.db._get_connection()
        conn.commit()
        logger.info("profile_updated", profile_id=profile.id)
        return profile

    def delete(self, profile_id: int) -> bool:
        """Delete a profile by ID."""
        cursor = self.db.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("profile_deleted", profile_id=profile_id)
        return deleted

    def delete_by_name(self, name: str) -> bool:
        """Delete a profile by name."""
        cursor = self.db.execute("DELETE FROM profiles WHERE name = ?", (name,))
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("profile_deleted", name=name)
        return deleted

    def set_active(self, name: str) -> bool:
        """Set a profile as active (deactivates others)."""
        with self.db.transaction() as conn:
            conn.execute("UPDATE profiles SET is_active = 0")
            cursor = conn.execute(
                "UPDATE profiles SET is_active = 1 WHERE name = ?", (name,)
            )
            return cursor.rowcount > 0

    def _row_to_profile(self, row: tuple) -> Profile:
        """Convert database row to Profile."""
        return Profile(
            id=row[0],
            name=row[1],
            type=ProfileType(row[2]),
            description=row[3] or "",
            env=json.loads(row[4] or "{}"),
            config=json.loads(row[5] or "{}"),
            is_active=bool(row[6] or 0),
            created_at=row[7],
            updated_at=row[8],
        )


__all__ = ["ProfileRepository"]
