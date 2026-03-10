"""Unit tests for file utilities."""

from __future__ import annotations

import pytest
from pathlib import Path

from dml_nexus.utilities.file_utils import (
    read_file,
    write_file,
    read_file_binary,
    write_file_binary,
    file_exists,
    dir_exists,
    ensure_dir,
    delete_file,
    delete_dir,
    copy_file,
    copy_dir,
    file_hash,
    file_size,
    file_modified_time,
    list_files,
    get_file_extension,
    get_file_name,
    is_hidden,
    normalize_path,
    relative_path,
    common_path,
)


class TestFileUtils:
    """Test file utility functions."""

    @pytest.mark.unit
    def test_read_write_file(self, temp_dir: Path) -> None:
        """Test reading and writing files."""
        file_path = temp_dir / "test.txt"
        content = "Hello, World!"
        
        write_file(file_path, content)
        result = read_file(file_path)
        
        assert result == content

    @pytest.mark.unit
    def test_read_write_file_binary(self, temp_dir: Path) -> None:
        """Test reading and writing binary files."""
        file_path = temp_dir / "test.bin"
        content = b"\x00\x01\x02\x03"
        
        write_file_binary(file_path, content)
        result = read_file_binary(file_path)
        
        assert result == content

    @pytest.mark.unit
    def test_file_exists(self, temp_dir: Path) -> None:
        """Test file existence check."""
        existing_file = temp_dir / "exists.txt"
        existing_file.write_text("test")
        
        assert file_exists(existing_file) is True
        assert file_exists(temp_dir / "nonexistent.txt") is False

    @pytest.mark.unit
    def test_dir_exists(self, temp_dir: Path) -> None:
        """Test directory existence check."""
        existing_dir = temp_dir / "subdir"
        existing_dir.mkdir()
        
        assert dir_exists(existing_dir) is True
        assert dir_exists(temp_dir / "nonexistent_dir") is False

    @pytest.mark.unit
    def test_ensure_dir(self, temp_dir: Path) -> None:
        """Test directory creation."""
        new_dir = temp_dir / "new" / "nested" / "dir"
        
        ensure_dir(new_dir)
        assert new_dir.exists()
        assert new_dir.is_dir()

    @pytest.mark.unit
    def test_delete_file(self, temp_dir: Path) -> None:
        """Test file deletion."""
        file_path = temp_dir / "to_delete.txt"
        file_path.write_text("test")
        
        assert file_path.exists()
        delete_file(file_path)
        assert not file_path.exists()

    @pytest.mark.unit
    def test_delete_dir(self, temp_dir: Path) -> None:
        """Test directory deletion."""
        dir_path = temp_dir / "to_delete"
        dir_path.mkdir()
        (dir_path / "file.txt").write_text("test")
        
        assert dir_path.exists()
        delete_dir(dir_path)
        assert not dir_path.exists()

    @pytest.mark.unit
    def test_copy_file(self, temp_dir: Path) -> None:
        """Test file copying."""
        src = temp_dir / "source.txt"
        dst = temp_dir / "destination.txt"
        src.write_text("test content")
        
        copy_file(src, dst)
        
        assert dst.exists()
        assert dst.read_text() == "test content"

    @pytest.mark.unit
    def test_copy_dir(self, temp_dir: Path) -> None:
        """Test directory copying."""
        src = temp_dir / "source_dir"
        dst = temp_dir / "dest_dir"
        src.mkdir()
        (src / "file.txt").write_text("test")
        
        copy_dir(src, dst)
        
        assert dst.exists()
        assert (dst / "file.txt").read_text() == "test"

    @pytest.mark.unit
    def test_file_hash(self, temp_dir: Path) -> None:
        """Test file hash calculation."""
        file_path = temp_dir / "hash_test.txt"
        file_path.write_text("test content")
        
        sha256_hash = file_hash(file_path, algorithm="sha256")
        md5_hash = file_hash(file_path, algorithm="md5")
        
        assert len(sha256_hash) == 64  # SHA256 hex length
        assert len(md5_hash) == 32  # MD5 hex length
        assert sha256_hash != md5_hash

    @pytest.mark.unit
    def test_file_size(self, temp_dir: Path) -> None:
        """Test file size calculation."""
        file_path = temp_dir / "size_test.txt"
        content = "A" * 1000
        file_path.write_text(content)
        
        size = file_size(file_path)
        assert size == 1000

    @pytest.mark.unit
    def test_file_modified_time(self, temp_dir: Path) -> None:
        """Test file modification time."""
        file_path = temp_dir / "mtime_test.txt"
        file_path.write_text("test")
        
        mtime = file_modified_time(file_path)
        assert mtime > 0  # Should be a valid timestamp

    @pytest.mark.unit
    def test_list_files(self, temp_dir: Path) -> None:
        """Test listing files."""
        # Create test files
        (temp_dir / "file1.txt").write_text("test")
        (temp_dir / "file2.txt").write_text("test")
        (temp_dir / "file3.py").write_text("test")
        
        # List all files
        all_files = list_files(temp_dir)
        assert len(all_files) >= 3
        
        # List with pattern
        txt_files = list_files(temp_dir, pattern="*.txt")
        assert len(txt_files) == 2
        
        # List recursively
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "nested.txt").write_text("test")
        
        recursive_files = list_files(temp_dir, pattern="*.txt", recursive=True)
        assert len(recursive_files) == 3

    @pytest.mark.unit
    def test_get_file_extension(self) -> None:
        """Test file extension extraction."""
        assert get_file_extension(Path("file.txt")) == ".txt"
        assert get_file_extension(Path("file.tar.gz")) == ".gz"
        assert get_file_extension(Path("file")) == ""

    @pytest.mark.unit
    def test_get_file_name(self) -> None:
        """Test file name extraction."""
        path = Path("/path/to/file.txt")
        
        assert get_file_name(path, with_extension=True) == "file.txt"
        assert get_file_name(path, with_extension=False) == "file"

    @pytest.mark.unit
    def test_is_hidden(self) -> None:
        """Test hidden file detection."""
        assert is_hidden(Path(".hidden")) is True
        assert is_hidden(Path(".gitignore")) is True
        assert is_hidden(Path("visible.txt")) is False

    @pytest.mark.unit
    def test_normalize_path(self, temp_dir: Path) -> None:
        """Test path normalization."""
        path = temp_dir / "test"
        normalized = normalize_path(path)
        
        assert normalized.is_absolute()
        assert normalized == path.resolve()

    @pytest.mark.unit
    def test_relative_path(self, temp_dir: Path) -> None:
        """Test relative path calculation."""
        base = temp_dir
        full_path = temp_dir / "subdir" / "file.txt"
        
        relative = relative_path(full_path, base)
        assert relative == Path("subdir/file.txt")

    @pytest.mark.unit
    def test_common_path(self) -> None:
        """Test common path finding."""
        paths = [
            Path("/home/user/project/file1.txt"),
            Path("/home/user/project/file2.txt"),
            Path("/home/user/project/subdir/file3.txt"),
        ]
        
        common = common_path(paths)
        assert common == Path("/home/user/project")
        
        # Empty list
        assert common_path([]) is None
        
        # No common path
        no_common = common_path([Path("/home/user"), Path("/etc/config")])
        assert no_common == Path("/home") or no_common == Path("/")
