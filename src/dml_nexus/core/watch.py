"""Watch mode for file changes and auto-execution."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer


class FileChangeHandler(FileSystemEventHandler):
    """Handler for file system events."""

    def __init__(
        self,
        patterns: list[str] | None = None,
        ignore_patterns: list[str] | None = None,
        callback: Callable[[Path, str], None] | None = None,
    ) -> None:
        """Initialize file change handler.

        Args:
            patterns: File patterns to watch (e.g., ["*.py", "*.yaml"]).
            ignore_patterns: Patterns to ignore.
            callback: Function to call on file change.
        """
        super().__init__()
        self.patterns = patterns or ["*"]
        self.ignore_patterns = ignore_patterns or ["*.pyc", "__pycache__", ".git"]
        self.callback = callback
        self._debounce_timers: dict[str, float] = {}

    def _should_process(self, path: str) -> bool:
        """Check if file should be processed."""
        from fnmatch import fnmatch

        path_lower = path.lower()

        # Check ignore patterns
        for pattern in self.ignore_patterns:
            if fnmatch(path_lower, pattern.lower()):
                return False

        # Check include patterns
        for pattern in self.patterns:
            if fnmatch(path_lower, pattern.lower()):
                return True

        return False

    def _on_event(self, event: FileSystemEvent) -> None:
        """Handle file system event."""
        if event.is_directory:
            return

        if not self._should_process(event.src_path):
            return

        # Simple debounce - ignore rapid changes
        current_time = time.time()
        last_change = self._debounce_timers.get(event.src_path, 0)

        if current_time - last_change < 0.5:  # 500ms debounce
            return

        self._debounce_timers[event.src_path] = current_time

        if self.callback:
            self.callback(Path(event.src_path), event.event_type)

    def on_created(self, event: FileSystemEvent) -> None:
        """Handle file creation."""
        self._on_event(event)

    def on_modified(self, event: FileSystemEvent) -> None:
        """Handle file modification."""
        self._on_event(event)

    def on_deleted(self, event: FileSystemEvent) -> None:
        """Handle file deletion."""
        self._on_event(event)

    def on_moved(self, event: FileSystemEvent) -> None:
        """Handle file move."""
        self._on_event(event)


class WatchMode:
    """Watch mode for file changes.

    Features:
        - File pattern matching
        - Ignore patterns
        - Debouncing
        - Recursive watching
        - Callback on changes
    """

    def __init__(
        self,
        paths: list[Path],
        patterns: list[str] | None = None,
        ignore_patterns: list[str] | None = None,
        callback: Callable[[Path, str], None] | None = None,
        recursive: bool = True,
    ) -> None:
        """Initialize watch mode.

        Args:
            paths: Paths to watch.
            patterns: File patterns to watch.
            ignore_patterns: Patterns to ignore.
            callback: Function to call on file change.
            recursive: Watch subdirectories.
        """
        self.paths = paths
        self.patterns = patterns or ["*"]
        self.ignore_patterns = ignore_patterns or [
            "*.pyc",
            "__pycache__",
            ".git",
            ".venv",
            "node_modules",
            "*.log",
        ]
        self.callback = callback
        self.recursive = recursive

        self._observer = Observer()
        self._running = False

    def start(self) -> None:
        """Start watching."""
        handler = FileChangeHandler(
            patterns=self.patterns,
            ignore_patterns=self.ignore_patterns,
            callback=self.callback,
        )

        for path in self.paths:
            if not path.exists():
                continue

            self._observer.schedule(
                handler,
                str(path),
                recursive=self.recursive,
            )

        self._observer.start()
        self._running = True

    def stop(self) -> None:
        """Stop watching."""
        self._running = False
        self._observer.stop()
        self._observer.join()

    def run_forever(self, sleep_interval: float = 1.0) -> None:
        """Run watch mode indefinitely.

        Args:
            sleep_interval: Seconds between checks.
        """
        self.start()

        try:
            while self._running:
                time.sleep(sleep_interval)
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def is_running(self) -> bool:
        """Check if watch mode is running."""
        return self._running


def watch_files(
    paths: list[Path],
    patterns: list[str] | None = None,
    callback: Callable[[Path, str], None] | None = None,
) -> WatchMode:
    """Create and start file watcher.

    Args:
        paths: Paths to watch.
        patterns: File patterns to watch.
        callback: Function to call on file change.

    Returns:
        WatchMode instance.
    """
    watcher = WatchMode(paths, patterns, callback)
    watcher.start()
    return watcher


__all__ = ["WatchMode", "FileChangeHandler", "watch_files"]
