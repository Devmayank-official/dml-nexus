"""File utilities."""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path


def read_file(path: Path, encoding: str = "utf-8") -> str:
    """Read file contents.

    Args:
        path: File path.
        encoding: File encoding.

    Returns:
        File contents as string.
    """
    with open(path, encoding=encoding) as f:
        return f.read()


def write_file(path: Path, content: str, encoding: str = "utf-8") -> None:
    """Write content to file.

    Args:
        path: File path.
        content: Content to write.
        encoding: File encoding.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding=encoding) as f:
        f.write(content)


def read_file_binary(path: Path) -> bytes:
    """Read file as binary.

    Args:
        path: File path.

    Returns:
        File contents as bytes.
    """
    with open(path, "rb") as f:
        return f.read()


def write_file_binary(path: Path, content: bytes) -> None:
    """Write binary content to file.

    Args:
        path: File path.
        content: Binary content to write.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)


def file_exists(path: Path) -> bool:
    """Check if file exists.

    Args:
        path: File path.

    Returns:
        True if file exists.
    """
    return path.is_file()


def dir_exists(path: Path) -> bool:
    """Check if directory exists.

    Args:
        path: Directory path.

    Returns:
        True if directory exists.
    """
    return path.is_dir()


def ensure_dir(path: Path) -> None:
    """Ensure directory exists.

    Args:
        path: Directory path.
    """
    path.mkdir(parents=True, exist_ok=True)


def delete_file(path: Path) -> None:
    """Delete file.

    Args:
        path: File path.
    """
    if path.exists():
        path.unlink()


def delete_dir(path: Path) -> None:
    """Delete directory recursively.

    Args:
        path: Directory path.
    """
    if path.exists():
        shutil.rmtree(path)


def copy_file(src: Path, dst: Path) -> None:
    """Copy file.

    Args:
        src: Source file path.
        dst: Destination file path.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def copy_dir(src: Path, dst: Path) -> None:
    """Copy directory recursively.

    Args:
        src: Source directory path.
        dst: Destination directory path.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)


def file_hash(path: Path, algorithm: str = "sha256") -> str:
    """Calculate file hash.

    Args:
        path: File path.
        algorithm: Hash algorithm.

    Returns:
        Hex-encoded hash.
    """
    hash_func = hashlib.new(algorithm)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hash_func.update(chunk)
    return hash_func.hexdigest()


def file_size(path: Path) -> int:
    """Get file size in bytes.

    Args:
        path: File path.

    Returns:
        File size in bytes.
    """
    return path.stat().st_size


def file_modified_time(path: Path) -> float:
    """Get file modification time.

    Args:
        path: File path.

    Returns:
        Modification time as timestamp.
    """
    return path.stat().st_mtime


def list_files(
    directory: Path,
    pattern: str = "*",
    recursive: bool = False,
) -> list[Path]:
    """List files in directory.

    Args:
        directory: Directory path.
        pattern: Glob pattern.
        recursive: Whether to search recursively.

    Returns:
        List of file paths.
    """
    if recursive:
        return list(directory.rglob(pattern))
    else:
        return list(directory.glob(pattern))


def get_file_extension(path: Path) -> str:
    """Get file extension.

    Args:
        path: File path.

    Returns:
        File extension (including dot).
    """
    return path.suffix.lower()


def get_file_name(path: Path, with_extension: bool = True) -> str:
    """Get file name.

    Args:
        path: File path.
        with_extension: Include extension.

    Returns:
        File name.
    """
    if with_extension:
        return path.name
    else:
        return path.stem


def is_hidden(path: Path) -> bool:
    """Check if file/directory is hidden.

    Args:
        path: File path.

    Returns:
        True if hidden.
    """
    return path.name.startswith(".")


def normalize_path(path: Path) -> Path:
    """Normalize path (resolve symlinks, normalize separators).

    Args:
        path: File path.

    Returns:
        Normalized path.
    """
    return path.resolve()


def relative_path(path: Path, base: Path) -> Path:
    """Get relative path from base.

    Args:
        path: File path.
        base: Base directory.

    Returns:
        Relative path.
    """
    return path.relative_to(base)


def common_path(paths: list[Path]) -> Path | None:
    """Find common path prefix.

    Args:
        paths: List of paths.

    Returns:
        Common path prefix.
    """
    if not paths:
        return None
    try:
        return Path(os.path.commonpath(paths))
    except ValueError:
        return None
