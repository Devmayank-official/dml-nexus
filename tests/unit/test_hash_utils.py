"""Unit tests for hash utilities."""

from __future__ import annotations

import pytest
from pathlib import Path

from dml_nexus.exceptions.storage import IntegrityError
from dml_nexus.utilities.hash_utils import (
    hash_data,
    hash_file,
    verify_file_hash,
    hash_directory,
    verify_directory_hashes,
    compare_files,
    quick_hash_check,
)


class TestHashData:
    """Test hash_data function."""

    def test_hash_data_string(self) -> None:
        """Test hashing string."""
        result = hash_data("test string")
        assert result is not None
        assert len(result) == 64  # SHA-256 hex length

    def test_hash_data_bytes(self) -> None:
        """Test hashing bytes."""
        result = hash_data(b"test bytes")
        assert result is not None
        assert len(result) == 64

    def test_hash_data_empty_string(self) -> None:
        """Test hashing empty string."""
        result = hash_data("")
        assert result is not None
        assert len(result) == 64

    def test_hash_data_consistent(self) -> None:
        """Test hash is consistent."""
        result1 = hash_data("test")
        result2 = hash_data("test")
        assert result1 == result2

    def test_hash_data_different(self) -> None:
        """Test different data produces different hash."""
        result1 = hash_data("test1")
        result2 = hash_data("test2")
        assert result1 != result2

    def test_hash_data_algorithm_sha256(self) -> None:
        """Test SHA-256 algorithm."""
        result = hash_data("test", algorithm="sha256")
        assert len(result) == 64

    def test_hash_data_algorithm_md5(self) -> None:
        """Test MD5 algorithm."""
        result = hash_data("test", algorithm="md5")
        assert len(result) == 32


class TestHashFile:
    """Test hash_file function."""

    def test_hash_file_basic(self, sample_file: Path) -> None:
        """Test basic file hashing."""
        result = hash_file(sample_file)
        assert result is not None
        assert len(result) == 64

    def test_hash_file_consistent(self, sample_file: Path) -> None:
        """Test file hash is consistent."""
        result1 = hash_file(sample_file)
        result2 = hash_file(sample_file)
        assert result1 == result2

    def test_hash_file_different_files(self, temp_dir: Path) -> None:
        """Test different files produce different hashes."""
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        file1.write_text("content1")
        file2.write_text("content2")
        
        result1 = hash_file(file1)
        result2 = hash_file(file2)
        assert result1 != result2

    def test_hash_file_nonexistent(self) -> None:
        """Test hashing nonexistent file."""
        with pytest.raises(IntegrityError):
            hash_file(Path("/nonexistent/file.txt"))

    def test_hash_file_algorithm(self, sample_file: Path) -> None:
        """Test file hash with different algorithm."""
        result = hash_file(sample_file, algorithm="md5")
        assert len(result) == 32


class TestVerifyFileHash:
    """Test verify_file_hash function."""

    def test_verify_file_hash_valid(self, sample_file: Path) -> None:
        """Test verifying valid hash."""
        correct_hash = hash_file(sample_file)
        result = verify_file_hash(sample_file, correct_hash)
        assert result is True

    def test_verify_file_hash_invalid(self, sample_file: Path) -> None:
        """Test verifying invalid hash."""
        with pytest.raises(IntegrityError):
            verify_file_hash(sample_file, "invalid_hash")

    def test_verify_file_hash_wrong(self, temp_dir: Path) -> None:
        """Test verifying wrong hash."""
        file = temp_dir / "test.txt"
        file.write_text("test content")
        
        wrong_hash = hash_data("different content")
        with pytest.raises(IntegrityError):
            verify_file_hash(file, wrong_hash)

    def test_verify_file_hash_nonexistent(self) -> None:
        """Test verifying hash of nonexistent file."""
        with pytest.raises(IntegrityError):
            verify_file_hash(Path("/nonexistent/file.txt"), "hash")


class TestHashDirectory:
    """Test hash_directory function."""

    def test_hash_directory_basic(self, temp_dir: Path) -> None:
        """Test basic directory hashing."""
        (temp_dir / "file1.txt").write_text("content1")
        (temp_dir / "file2.txt").write_text("content2")
        
        result = hash_directory(temp_dir)
        # Returns dict of filename: hash
        assert isinstance(result, dict)
        assert len(result) == 2

    def test_hash_directory_empty(self, temp_dir: Path) -> None:
        """Test hashing empty directory."""
        result = hash_directory(temp_dir)
        assert isinstance(result, dict)

    def test_hash_directory_nested(self, temp_dir: Path) -> None:
        """Test hashing nested directory."""
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "file.txt").write_text("content")
        
        result = hash_directory(temp_dir)
        assert isinstance(result, dict)

    def test_hash_directory_consistent(self, temp_dir: Path) -> None:
        """Test directory hash is consistent."""
        (temp_dir / "file.txt").write_text("content")
        
        result1 = hash_directory(temp_dir)
        result2 = hash_directory(temp_dir)
        assert result1 == result2


class TestVerifyDirectoryHashes:
    """Test verify_directory_hashes function."""

    def test_verify_directory_hashes_valid(self, temp_dir: Path) -> None:
        """Test verifying valid directory hashes."""
        (temp_dir / "file.txt").write_text("content")
        
        correct_hashes = hash_directory(temp_dir)
        result, _ = verify_directory_hashes(temp_dir, correct_hashes)
        assert result is True

    def test_verify_directory_hashes_invalid(self, temp_dir: Path) -> None:
        """Test verifying invalid directory hashes."""
        (temp_dir / "file.txt").write_text("content")
        
        # Create valid hashes first, then modify file
        correct_hashes = hash_directory(temp_dir)
        (temp_dir / "file.txt").write_text("modified content")
        
        result, mismatches = verify_directory_hashes(temp_dir, correct_hashes)
        assert result is False or len(mismatches) > 0


class TestCompareFiles:
    """Test compare_files function."""

    def test_compare_files_identical(self, temp_dir: Path) -> None:
        """Test comparing identical files."""
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        content = "same content"
        file1.write_text(content)
        file2.write_text(content)
        
        result = compare_files(file1, file2)
        assert result is True

    def test_compare_files_different(self, temp_dir: Path) -> None:
        """Test comparing different files."""
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        file1.write_text("content1")
        file2.write_text("content2")
        
        result = compare_files(file1, file2)
        assert result is False

    def test_compare_files_nonexistent(self, temp_dir: Path) -> None:
        """Test comparing nonexistent files."""
        file1 = temp_dir / "nonexistent1.txt"
        file2 = temp_dir / "nonexistent2.txt"
        
        with pytest.raises(IntegrityError):
            compare_files(file1, file2)


class TestQuickHashCheck:
    """Test quick_hash_check function."""

    def test_quick_hash_check_basic(self, temp_dir: Path) -> None:
        """Test basic quick hash check."""
        file = temp_dir / "test.txt"
        file.write_text("test content")
        
        result = quick_hash_check(file)
        assert result is not None

    def test_quick_hash_check_nonexistent(self) -> None:
        """Test quick hash check on nonexistent file."""
        with pytest.raises(FileNotFoundError):
            quick_hash_check(Path("/nonexistent/file.txt"))
