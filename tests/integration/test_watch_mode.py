"""Tests for watch mode."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from dml_nexus.core.watch import WatchMode, FileChangeHandler, watch_files


class TestFileChangeHandler:
    """Test file change handler."""

    def test_handler_creation(self) -> None:
        """Test handler creation."""
        handler = FileChangeHandler()
        assert handler is not None
        assert handler.patterns == ["*"]

    def test_handler_with_patterns(self) -> None:
        """Test handler with custom patterns."""
        handler = FileChangeHandler(patterns=["*.py", "*.yaml"])
        assert handler.patterns == ["*.py", "*.yaml"]

    def test_handler_with_ignore_patterns(self) -> None:
        """Test handler with ignore patterns."""
        handler = FileChangeHandler(ignore_patterns=["*.pyc", ".git"])
        assert handler.ignore_patterns == ["*.pyc", ".git"]

    def test_should_process_allowed(self, temp_dir: Path) -> None:
        """Test file processing with allowed pattern."""
        handler = FileChangeHandler(patterns=["*.py"])
        test_file = str(temp_dir / "test.py")
        
        assert handler._should_process(test_file) is True

    def test_should_process_ignored(self, temp_dir: Path) -> None:
        """Test file processing with ignored pattern."""
        handler = FileChangeHandler(ignore_patterns=["*.pyc"])
        test_file = str(temp_dir / "test.pyc")
        
        assert handler._should_process(test_file) is False

    def test_should_process_directory(self) -> None:
        """Test that directories are not processed."""
        handler = FileChangeHandler()
        
        # Simulate directory event
        from watchdog.events import DirCreatedEvent
        event = DirCreatedEvent("/tmp/test_dir")
        
        handler._on_event(event)
        # Should not call callback for directories


class TestWatchMode:
    """Test watch mode."""

    def test_watch_mode_creation(self, temp_dir: Path) -> None:
        """Test watch mode creation."""
        watcher = WatchMode(paths=[temp_dir])
        assert watcher is not None
        assert watcher.paths == [temp_dir]
        assert watcher.recursive is True

    def test_watch_mode_with_patterns(self, temp_dir: Path) -> None:
        """Test watch mode with file patterns."""
        watcher = WatchMode(
            paths=[temp_dir],
            patterns=["*.py", "*.yaml"],
        )
        assert watcher.patterns == ["*.py", "*.yaml"]

    def test_watch_mode_start_stop(self, temp_dir: Path) -> None:
        """Test watch mode start and stop."""
        watcher = WatchMode(paths=[temp_dir])
        
        assert watcher.is_running() is False
        
        watcher.start()
        assert watcher.is_running() is True
        
        watcher.stop()
        assert watcher.is_running() is False

    def test_watch_mode_callback(self, temp_dir: Path) -> None:
        """Test watch mode callback."""
        changes = []
        
        def on_change(file: Path, event: str) -> None:
            changes.append((file, event))
        
        watcher = WatchMode(
            paths=[temp_dir],
            callback=on_change,
            patterns=["*.txt"],
        )
        
        watcher.start()
        
        # Create a file
        test_file = temp_dir / "test.txt"
        test_file.write_text("test content")
        
        # Wait for event
        time.sleep(1.0)
        
        watcher.stop()
        
        # Callback should have been called
        assert len(changes) > 0


class TestWatchFiles:
    """Test watch_files helper function."""

    def test_watch_files_function(self, temp_dir: Path) -> None:
        """Test watch_files helper."""
        watcher = watch_files([temp_dir])
        
        assert watcher is not None
        assert watcher.is_running() is True
        
        watcher.stop()


__all__ = ["TestFileChangeHandler", "TestWatchMode", "TestWatchFiles"]
