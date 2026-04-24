"""Hash utilities for file integrity and data verification."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from dml_nexus.exceptions.storage import IntegrityError


HashAlgorithm = Literal["md5", "sha1", "sha256", "sha512"]


def hash_data(
    data: bytes | str,
    algorithm: HashAlgorithm = "sha256",
) -> str:
    """Calculate hash of data.

    Args:
        data: Data to hash (bytes or string).
        algorithm: Hash algorithm to use.

    Returns:
        Hex-encoded hash string.
    """
    if isinstance(data, str):
        data = data.encode("utf-8")

    hash_func = hashlib.new(algorithm)
    hash_func.update(data)
    return hash_func.hexdigest()


def hash_file(
    path: Path,
    algorithm: HashAlgorithm = "sha256",
    chunk_size: int = 8192,
) -> str:
    """Calculate hash of file.

    Args:
        path: File path.
        algorithm: Hash algorithm to use.
        chunk_size: Size of chunks to read.

    Returns:
        Hex-encoded hash string.

    Raises:
        IntegrityError: If file cannot be read.
    """
    if not path.exists():
        raise IntegrityError(f"File not found: {path}")

    if not path.is_file():
        raise IntegrityError(f"Not a file: {path}")

    try:
        hash_func = hashlib.new(algorithm)
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                hash_func.update(chunk)
        return hash_func.hexdigest()
    except OSError as e:
        raise IntegrityError(f"Failed to hash file: {e}")


def verify_file_hash(
    path: Path,
    expected_hash: str,
    algorithm: HashAlgorithm = "sha256",
) -> bool:
    """Verify file hash matches expected value.

    Args:
        path: File path.
        expected_hash: Expected hash value.
        algorithm: Hash algorithm used.

    Returns:
        True if hash matches.

    Raises:
        IntegrityError: If hash does not match.
    """
    actual_hash = hash_file(path, algorithm)

    if actual_hash.lower() != expected_hash.lower():
        raise IntegrityError(
            f"Hash mismatch for {path}\n"
            f"  Expected: {expected_hash}\n"
            f"  Actual:   {actual_hash}",
        )

    return True


def hash_directory(
    directory: Path,
    algorithm: HashAlgorithm = "sha256",
    pattern: str = "*",
) -> dict[str, str]:
    """Calculate hashes for all files in directory.

    Args:
        directory: Directory path.
        algorithm: Hash algorithm to use.
        pattern: Glob pattern for files.

    Returns:
        Dictionary mapping file paths to their hashes.
    """
    hashes = {}

    for file_path in directory.glob(pattern):
        if file_path.is_file():
            relative_path = file_path.relative_to(directory)
            hashes[str(relative_path)] = hash_file(file_path, algorithm)

    return hashes


def verify_directory_hashes(
    directory: Path,
    expected_hashes: dict[str, str],
    algorithm: HashAlgorithm = "sha256",
) -> tuple[bool, list[str]]:
    """Verify hashes for all files in directory.

    Args:
        directory: Directory path.
        expected_hashes: Dictionary of expected hashes.
        algorithm: Hash algorithm used.

    Returns:
        Tuple of (all_valid, list_of_mismatched_files).
    """
    mismatches = []

    for relative_path, expected_hash in expected_hashes.items():
        file_path = directory / relative_path

        if not file_path.exists():
            mismatches.append(f"{relative_path} (missing)")
            continue

        try:
            actual_hash = hash_file(file_path, algorithm)
            if actual_hash.lower() != expected_hash.lower():
                mismatches.append(
                    f"{relative_path} (expected: {expected_hash}, actual: {actual_hash})",
                )
        except IntegrityError:
            mismatches.append(f"{relative_path} (read error)")

    return len(mismatches) == 0, mismatches


def compare_files(file1: Path, file2: Path) -> bool:
    """Compare two files by their hash.

    Args:
        file1: First file path.
        file2: Second file path.

    Returns:
        True if files have identical content.
    """
    hash1 = hash_file(file1)
    hash2 = hash_file(file2)
    return hash1 == hash2


def quick_hash_check(
    path: Path,
    size_bytes: int = 1024 * 1024,
) -> str:
    """Quick hash check using first N bytes of file.

    Useful for quick duplicate detection without reading entire file.

    Args:
        path: File path.
        size_bytes: Number of bytes to hash.

    Returns:
        Hash of first N bytes.
    """
    with open(path, "rb") as f:
        chunk = f.read(size_bytes)
    return hashlib.sha256(chunk).hexdigest()
