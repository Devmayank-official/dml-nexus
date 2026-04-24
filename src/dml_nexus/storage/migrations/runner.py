"""Database migration runner with versioning and checksums."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from dml_nexus.constants import DATA_DIR
from dml_nexus.exceptions.storage import MigrationError
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database

logger = get_logger(__name__)


class MigrationRunner:
    """Manages database schema migrations.

    Features:
        - Versioned migrations
        - Checksum verification
        - Transactional execution
        - Automatic rollback on failure
        - Migration history tracking
    """

    def __init__(
        self,
        db: Database,
        migrations_dir: Path | None = None,
    ) -> None:
        """Initialize migration runner.

        Args:
            db: Database instance.
            migrations_dir: Directory containing migration files.
        """
        self.db = db
        self.migrations_dir = migrations_dir or Path(__file__).parent
        self._init_schema_migrations_table()

    def _init_schema_migrations_table(self) -> None:
        """Initialize schema_migrations table."""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                checksum TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
        """)

    def _get_applied_migrations(self) -> set[str]:
        """Get set of already applied migration versions.

        Returns:
            Set of version strings.
        """
        rows = self.db.fetchall("SELECT version FROM schema_migrations ORDER BY version")
        return {row[0] for row in rows}

    def _compute_checksum(self, content: str) -> str:
        """Compute SHA-256 checksum of migration content.

        Args:
            content: Migration SQL content.

        Returns:
            Hex-encoded checksum.
        """
        return hashlib.sha256(content.encode()).hexdigest()

    def _get_migration_files(self) -> list[Path]:
        """Get sorted list of migration files.

        Returns:
            List of migration file paths sorted by version.
        """
        if not self.migrations_dir.exists():
            return []

        return sorted(
            self.migrations_dir.glob("*.sql"),
            key=lambda p: p.name,
        )

    def _parse_migration_file(self, path: Path) -> tuple[str, str, str]:
        """Parse migration file to extract metadata.

        Args:
            path: Path to migration file.

        Returns:
            Tuple of (version, name, sql_content).
        """
        content = path.read_text(encoding="utf-8")
        lines = content.split("\n")

        # Extract metadata from comments
        version = path.stem  # e.g., "0001_initial"
        name = path.stem

        # Look for -- name: comment
        for line in lines[:10]:
            if line.startswith("-- name:"):
                name = line.replace("-- name:", "").strip()
                break

        return version, name, content

    def run(self) -> list[str]:
        """Run all pending migrations.

        Returns:
            List of applied migration versions.
        """
        applied = self._get_applied_migrations()
        migration_files = self._get_migration_files()
        applied_migrations = []

        for migration_path in migration_files:
            version, name, content = self._parse_migration_file(migration_path)

            if version in applied:
                # Verify checksum hasn't changed
                stored_checksum = self._get_stored_checksum(version)
                current_checksum = self._compute_checksum(content)
                if stored_checksum != current_checksum:
                    raise MigrationError(
                        f"Migration checksum mismatch: {version}",
                        details={
                            "stored": stored_checksum,
                            "current": current_checksum,
                        },
                    )
                logger.debug("migration_already_applied", version=version)
                continue

            # Apply migration
            try:
                self._apply_migration(version, name, content)
                applied_migrations.append(version)
                logger.info("migration_applied", version=version, name=name)
            except Exception as e:
                logger.error("migration_failed", version=version, error=str(e))
                raise MigrationError(
                    f"Migration {version} failed: {e}",
                    details={"version": version, "name": name},
                ) from e

        if applied_migrations:
            logger.info("migrations_completed", count=len(applied_migrations))
        else:
            logger.info("migrations_up_to_date")

        return applied_migrations

    def _apply_migration(
        self,
        version: str,
        name: str,
        content: str,
    ) -> None:
        """Apply a single migration.

        Args:
            version: Migration version.
            name: Migration name.
            content: SQL content.
        """
        from datetime import datetime, timezone

        checksum = self._compute_checksum(content)

        # Execute migration in transaction
        with self.db.transaction() as conn:
            # Split by semicolons but handle comments
            statements = self._split_sql_statements(content)

            for statement in statements:
                if statement.strip():
                    conn.execute(statement)

            # Record migration
            conn.execute(
                """
                INSERT INTO schema_migrations (version, name, checksum, applied_at)
                VALUES (?, ?, ?, ?)
            """,
                (
                    version,
                    name,
                    checksum,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

    def _split_sql_statements(self, content: str) -> list[str]:
        """Split SQL content into individual statements.

        Args:
            content: SQL content.

        Returns:
            List of SQL statements.
        """
        statements = []
        current_statement = []

        for line in content.split("\n"):
            # Skip comment-only lines
            if line.strip().startswith("--"):
                continue

            current_statement.append(line)

            # Check if statement ends with semicolon
            if line.strip().endswith(";"):
                statement = "\n".join(current_statement).strip()
                if statement:
                    statements.append(statement)
                current_statement = []

        # Handle last statement without semicolon
        if current_statement:
            statement = "\n".join(current_statement).strip()
            if statement:
                statements.append(statement)

        return statements

    def _get_stored_checksum(self, version: str) -> str | None:
        """Get stored checksum for a migration.

        Args:
            version: Migration version.

        Returns:
            Checksum or None if not found.
        """
        row = self.db.fetchone(
            "SELECT checksum FROM schema_migrations WHERE version = ?",
            (version,),
        )
        return row[0] if row else None

    def status(self) -> list[dict[str, Any]]:
        """Get migration status.

        Returns:
            List of migration status dictionaries.
        """
        applied = self._get_applied_migrations()
        migration_files = self._get_migration_files()
        status = []

        for migration_path in migration_files:
            version, name, _ = self._parse_migration_file(migration_path)
            status.append({
                "version": version,
                "name": name,
                "applied": version in applied,
                "checksum": self._get_stored_checksum(version),
            })

        return status

    def rollback(self, version: str) -> bool:
        """Rollback a specific migration.

        Args:
            version: Migration version to rollback.

        Returns:
            True if rollback successful.

        Raises:
            MigrationError: If rollback fails or migration not found.
        """
        applied = self._get_applied_migrations()

        if version not in applied:
            raise MigrationError(f"Migration {version} not applied")

        # Note: This is a simplified rollback - in production you'd want
        # down migrations for each up migration
        try:
            with self.db.transaction() as conn:
                conn.execute(
                    "DELETE FROM schema_migrations WHERE version = ?",
                    (version,),
                )
            logger.info("migration_rolled_back", version=version)
            return True
        except Exception as e:
            raise MigrationError(f"Rollback failed: {e}") from e

    def current_version(self) -> str | None:
        """Get current (latest applied) migration version.

        Returns:
            Latest version string or None if no migrations applied.
        """
        row = self.db.fetchone(
            "SELECT version FROM schema_migrations ORDER BY version DESC LIMIT 1"
        )
        return row[0] if row else None

    def is_up_to_date(self) -> bool:
        """Check if database is up to date with migrations.

        Returns:
            True if all migrations applied.
        """
        applied = self._get_applied_migrations()
        migration_files = self._get_migration_files()

        return len(applied) == len(migration_files)


# Global migration runner instance
_migration_runner: MigrationRunner | None = None


def get_migration_runner(db: Database | None = None) -> MigrationRunner:
    """Get the global migration runner instance.

    Args:
        db: Optional database instance.

    Returns:
        Global MigrationRunner instance.
    """
    global _migration_runner
    if _migration_runner is None:
        from dml_nexus.storage.database import get_database

        database = db or get_database()
        _migration_runner = MigrationRunner(database)
    return _migration_runner


def run_migrations(db: Database | None = None) -> list[str]:
    """Convenience function to run all pending migrations.

    Args:
        db: Optional database instance.

    Returns:
        List of applied migration versions.
    """
    return get_migration_runner(db).run()


__all__ = [
    "MigrationRunner",
    "get_migration_runner",
    "run_migrations",
]
