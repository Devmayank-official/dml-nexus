"""File integrity verification."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from dml_nexus.utilities.hash_utils import hash_file


HashAlgorithm = Literal["md5", "sha1", "sha256", "sha512"]


class IntegrityChecker:
    """Verifies file integrity using checksums."""

    def __init__(self, algorithm: HashAlgorithm = "sha256") -> None:
        """Initialize integrity checker.

        Args:
            algorithm: Hash algorithm to use.
        """
        self.algorithm = algorithm

    def verify(self, file_path: Path, expected_hash: str) -> tuple[bool, str | None]:
        """Verify file integrity.

        Args:
            file_path: Path to file.
            expected_hash: Expected hash value.

        Returns:
            Tuple of (is_valid, error_message).
        """
        if not file_path.exists():
            return False, f"File not found: {file_path}"

        if not file_path.is_file():
            return False, f"Not a file: {file_path}"

        try:
            actual_hash = hash_file(file_path, self.algorithm)

            if actual_hash.lower() != expected_hash.lower():
                return False, f"Hash mismatch\n  Expected: {expected_hash}\n  Actual: {actual_hash}"

            return True, None

        except Exception as e:
            return False, f"Failed to compute hash: {e}"

    def verify_multiple(
        self,
        files: dict[Path, str],
    ) -> dict[Path, tuple[bool, str | None]]:
        """Verify multiple files.

        Args:
            files: Dictionary mapping file paths to expected hashes.

        Returns:
            Dictionary mapping file paths to verification results.
        """
        results = {}

        for file_path, expected_hash in files.items():
            results[file_path] = self.verify(file_path, expected_hash)

        return results

    def generate_hash(self, file_path: Path) -> str | None:
        """Generate hash for a file.

        Args:
            file_path: Path to file.

        Returns:
            Hash string or None if failed.
        """
        try:
            return hash_file(file_path, self.algorithm)
        except Exception:
            return None

    def generate_hashes(self, directory: Path, pattern: str = "*") -> dict[str, str]:
        """Generate hashes for all files in directory.

        Args:
            directory: Directory path.
            pattern: Glob pattern for files.

        Returns:
            Dictionary mapping relative paths to hashes.
        """
        hashes = {}

        for file_path in directory.glob(pattern):
            if file_path.is_file():
                relative_path = file_path.relative_to(directory)
                hash_value = self.generate_hash(file_path)
                if hash_value:
                    hashes[str(relative_path)] = hash_value

        return hashes


def verify_file_integrity(
    file_path: Path,
    expected_hash: str,
    algorithm: HashAlgorithm = "sha256",
) -> tuple[bool, str | None]:
    """Verify file integrity.

    Args:
        file_path: Path to file.
        expected_hash: Expected hash value.
        algorithm: Hash algorithm.

    Returns:
        Tuple of (is_valid, error_message).
    """
    checker = IntegrityChecker(algorithm)
    return checker.verify(file_path, expected_hash)
