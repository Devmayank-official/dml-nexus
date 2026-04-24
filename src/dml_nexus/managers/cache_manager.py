"""Cache manager with L1/L2/L3 caching strategy."""

from __future__ import annotations

import json
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import diskcache
from platformdirs import user_cache_dir

from dml_nexus.constants.app import APP_NAME


class CacheManager:
    """Multi-level cache manager.

    Levels:
        L1: in-memory (lru_cache) - fastest, process lifetime
        L2: diskcache - persistent, fast
        L3: SQLite - structured, queryable
    """

    def __init__(
        self,
        cache_dir: Path | None = None,
        l1_size: int = 256,
        l2_size_mb: int = 500,
    ) -> None:
        """Initialize cache manager.

        Args:
            cache_dir: Cache directory (default: platform cache dir).
            l1_size: L1 cache size (number of items).
            l2_size_mb: L2 cache size in megabytes.
        """
        if cache_dir is None:
            cache_dir = Path(user_cache_dir(APP_NAME)) / "cache"

        cache_dir.mkdir(parents=True, exist_ok=True)

        self._l1_cache: dict[str, Any] = {}
        self._l1_size = l1_size
        self._l2_cache = diskcache.Cache(
            str(cache_dir / "l2"),
            size_limit=l2_size_mb * 1024 * 1024,
        )
        self._l3_path = cache_dir / "l3.db"

    def get(self, key: str, default: Any = None) -> Any:
        """Get value from cache (L1 -> L2 -> L3).

        Args:
            key: Cache key.
            default: Default value if not found.

        Returns:
            Cached value or default.
        """
        # Try L1 (in-memory)
        if key in self._l1_cache:
            return self._l1_cache[key]

        # Try L2 (diskcache)
        value = self._l2_cache.get(key)
        if value is not None:
            # Promote to L1
            self._set_l1(key, value)
            return value

        # Try L3 (SQLite)
        value = self._get_l3(key)
        if value is not None:
            # Promote to L1 and L2
            self._set_l1(key, value)
            self._l2_cache[key] = value
            return value

        return default

    def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        levels: list[str] | None = None,
    ) -> None:
        """Set value in cache.

        Args:
            key: Cache key.
            value: Value to cache.
            ttl: Time-to-live in seconds (None = forever).
            levels: Cache levels to use (default: all).
        """
        if levels is None:
            levels = ["l1", "l2", "l3"]

        if "l1" in levels:
            self._set_l1(key, value)

        if "l2" in levels:
            if ttl:
                self._l2_cache.set(key, value, expire=ttl)
            else:
                self._l2_cache[key] = value

        if "l3" in levels:
            self._set_l3(key, value, ttl)

    def _set_l1(self, key: str, value: Any) -> None:
        """Set value in L1 cache."""
        # Simple LRU eviction
        if len(self._l1_cache) >= self._l1_size:
            # Remove oldest item
            oldest_key = next(iter(self._l1_cache))
            del self._l1_cache[oldest_key]

        self._l1_cache[key] = value

    def _get_l3(self, key: str) -> Any | None:
        """Get value from L3 (SQLite)."""
        import sqlite3

        try:
            conn = sqlite3.connect(str(self._l3_path))
            cursor = conn.cursor()

            cursor.execute(
                "SELECT value, expires_at FROM cache WHERE key = ?",
                (key,),
            )
            row = cursor.fetchone()

            if row:
                value, expires_at = row
                if expires_at is None or expires_at > time.time():
                    return json.loads(value)

            return None
        except Exception:
            return None
        finally:
            conn.close()

    def _set_l3(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Set value in L3 (SQLite)."""
        import sqlite3

        try:
            conn = sqlite3.connect(str(self._l3_path))
            cursor = conn.cursor()

            # Create table if not exists
            cursor.execute(
                """CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    expires_at INTEGER
                )""",
            )

            expires_at = int(time.time() + ttl) if ttl else None

            cursor.execute(
                """INSERT OR REPLACE INTO cache (key, value, expires_at)
                   VALUES (?, ?, ?)""",
                (key, json.dumps(value), expires_at),
            )

            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    def delete(self, key: str) -> bool:
        """Delete value from cache.

        Args:
            key: Cache key.

        Returns:
            True if deleted.
        """
        deleted = False

        if key in self._l1_cache:
            del self._l1_cache[key]
            deleted = True

        if key in self._l2_cache:
            del self._l2_cache[key]
            deleted = True

        self._delete_l3(key)

        return deleted

    def _delete_l3(self, key: str) -> None:
        """Delete value from L3 (SQLite)."""
        import sqlite3

        try:
            conn = sqlite3.connect(str(self._l3_path))
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cache WHERE key = ?", (key,))
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    def clear(self) -> None:
        """Clear all cache levels."""
        self._l1_cache.clear()
        self._l2_cache.clear()
        self._clear_l3()

    def _clear_l3(self) -> None:
        """Clear L3 cache (SQLite)."""
        import sqlite3

        try:
            conn = sqlite3.connect(str(self._l3_path))
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cache", ())
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    def keys(self, pattern: str | None = None) -> list[str]:
        """List cache keys.

        Args:
            pattern: Optional glob pattern to filter keys.

        Returns:
            List of cache keys.
        """
        keys = set(self._l1_cache.keys())
        keys.update(self._l2_cache.iterkeys())
        keys.update(self._get_l3_keys())

        if pattern:
            import fnmatch
            return [k for k in keys if fnmatch.fnmatch(k, pattern)]
        return list(keys)

    def _get_l3_keys(self) -> list[str]:
        """Get all L3 cache keys."""
        import sqlite3

        try:
            conn = sqlite3.connect(str(self._l3_path))
            cursor = conn.cursor()
            cursor.execute("SELECT key FROM cache", ())
            return [row[0] for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            conn.close()

    def stats(self) -> dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dictionary with cache statistics.
        """
        return {
            "l1_size": len(self._l1_cache),
            "l1_max": self._l1_size,
            "l2_size": len(self._l2_cache),
            "l2_hits": self._l2_cache.hits,
            "l2_misses": self._l2_cache.misses,
            "l3_size": len(self._get_l3_keys()),
        }

    def clear(self) -> None:
        """Clear all cache levels."""
        self._l1_cache.clear()
        self._l2_cache.clear()
        self._delete_l3_all()

    def _delete_l3_all(self) -> None:
        """Delete all L3 cache."""
        import sqlite3

        try:
            conn = sqlite3.connect(str(self._l3_path))
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cache")
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    def stats(self) -> dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dictionary with cache stats.
        """
        return {
            "l1_size": len(self._l1_cache),
            "l1_max_size": self._l1_size,
            "l2_size": len(self._l2_cache),
            "l2_disk_size_mb": self._l2_cache.volume() / (1024 * 1024),
        }

    def close(self) -> None:
        """Close cache connections."""
        self._l2_cache.close()

    def __enter__(self) -> CacheManager:
        """Enter context manager."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit context manager."""
        self.close()


# Global default cache manager
_default_cache: CacheManager | None = None


def get_default_cache() -> CacheManager:
    """Get or create default cache manager.

    Returns:
        Default cache manager instance.
    """
    global _default_cache
    if _default_cache is None:
        _default_cache = CacheManager()
    return _default_cache
