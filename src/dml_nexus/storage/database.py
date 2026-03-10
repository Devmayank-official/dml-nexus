"""SQLite database connection and management."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

import aiosqlite

from dml_nexus.constants import DATA_DIR, DATABASE_FILE
from dml_nexus.exceptions.storage import DatabaseError, IntegrityError, MigrationError
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


class Database:
    """SQLite database manager with WAL mode and foreign keys."""

    def __init__(self, db_path: Path | None = None) -> None:
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file. Defaults to DATA_DIR/DATABASE_FILE.
        """
        if db_path is None:
            db_path = DATA_DIR / DATABASE_FILE

        self.db_path = db_path
        self._ensure_parent_dir()
        self._conn: sqlite3.Connection | None = None

    def _ensure_parent_dir(self) -> None:
        """Ensure parent directory exists."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        """Get or create database connection.

        Returns:
            SQLite connection.
        """
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            # Enable WAL mode for better concurrency
            self._conn.execute("PRAGMA journal_mode=WAL")
            # Enable foreign keys
            self._conn.execute("PRAGMA foreign_keys=ON")
            # Set busy timeout
            self._conn.execute("PRAGMA busy_timeout=5000")
        return self._conn

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Get a database connection context manager.

        Yields:
            Configured SQLite connection.
        """
        conn = self._get_connection()
        try:
            yield conn
        except Exception as e:
            logger.error("connection_error", error=str(e))
            raise

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Get a transaction context manager.

        Yields:
            Connection within a transaction.

        Raises:
            DatabaseError: If transaction fails.
        """
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error("transaction_failed", error=str(e))
            raise DatabaseError(f"Transaction failed: {e}") from e

    async def async_connection(self) -> aiosqlite.Connection:
        """Get an async database connection.

        Returns:
            Configured async SQLite connection.
        """
        conn = await aiosqlite.connect(str(self.db_path))
        await conn.execute("PRAGMA journal_mode=WAL")
        await conn.execute("PRAGMA foreign_keys=ON")
        await conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def execute(self, query: str, params: tuple | dict | None = None) -> sqlite3.Cursor:
        """Execute a SQL query.

        Args:
            query: SQL query string.
            params: Optional query parameters.

        Returns:
            Cursor with query results.

        Raises:
            DatabaseError: If query execution fails.
        """
        conn = self._get_connection()
        try:
            if params:
                return conn.execute(query, params)
            return conn.execute(query)
        except Exception as e:
            logger.error("query_failed", query=query, error=str(e))
            raise DatabaseError(f"Query failed: {e}") from e

    def executemany(
        self, query: str, params_list: list[tuple | dict]
    ) -> sqlite3.Cursor:
        """Execute a SQL query with multiple parameter sets.

        Args:
            query: SQL query string.
            params_list: List of parameter sets.

        Returns:
            Cursor with query results.

        Raises:
            DatabaseError: If query execution fails.
        """
        conn = self._get_connection()
        try:
            return conn.executemany(query, params_list)
        except Exception as e:
            logger.error("query_failed", query=query, error=str(e))
            raise DatabaseError(f"Query failed: {e}") from e

    def fetchone(self, query: str, params: tuple | dict | None = None) -> tuple | None:
        """Execute query and fetch one result.

        Args:
            query: SQL query string.
            params: Optional query parameters.

        Returns:
            Single result tuple or None.
        """
        cursor = self.execute(query, params)
        return cursor.fetchone()

    def fetchall(self, query: str, params: tuple | dict | None = None) -> list[tuple]:
        """Execute query and fetch all results.

        Args:
            query: SQL query string.
            params: Optional query parameters.

        Returns:
            List of result tuples.
        """
        cursor = self.execute(query, params)
        return cursor.fetchall()

    def check_integrity(self) -> bool:
        """Run integrity check on database.

        Returns:
            True if database is intact, False otherwise.

        Raises:
            IntegrityError: If integrity check fails.
        """
        result = self.execute("PRAGMA integrity_check").fetchone()
        if result[0] != "ok":
            raise IntegrityError(f"Database integrity check failed: {result[0]}")
        return True

    def get_version(self) -> int:
        """Get database schema version.

        Returns:
            Schema version number.
        """
        conn = self._get_connection()
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER)"
            )
            result = conn.execute("SELECT version FROM schema_version").fetchone()
            return result[0] if result else 0
        except Exception as e:
            logger.error("version_check_failed", error=str(e))
            return 0

    def set_version(self, version: int) -> None:
        """Set database schema version.

        Args:
            version: Schema version number.
        """
        conn = self._get_connection()
        conn.execute("DELETE FROM schema_version")
        conn.execute("INSERT INTO schema_version (version) VALUES (?)", (version,))
        conn.commit()

    def vacuum(self) -> None:
        """Vacuum database to reclaim space."""
        self.execute("VACUUM")
        logger.info("database_vacuumed")

    def close(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self._conn.close()
            self._conn = None
            logger.info("database_closed")


# Global database instance
_database: Database | None = None


def get_database() -> Database:
    """Get the global database instance.

    Returns:
        Global Database instance.
    """
    global _database
    if _database is None:
        _database = Database()
    return _database


def init_database(db_path: Path | None = None) -> Database:
    """Initialize the global database instance.

    Args:
        db_path: Optional custom database path.

    Returns:
        Initialized Database instance.
    """
    global _database
    _database = Database(db_path)
    return _database


__all__ = ["Database", "get_database", "init_database"]
