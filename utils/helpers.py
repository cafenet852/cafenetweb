"""Helper utilities: sanitization, formatting, path handling."""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import PurePath

# Characters illegal on Windows filenames + path traversal guards.
_INVALID_CHARS = '<>:"/\\|?*'
_CONTROL_CHARS = "".join(chr(i) for i in range(32))
_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}
_MAX_SEGMENT_LENGTH = 200


def sanitize_filename(filename: str, max_length: int = _MAX_SEGMENT_LENGTH) -> str:
    """Sanitize a filename for safe local storage.

    Removes path separators, invalid Windows characters, control characters,
    and strips leading/trailing dots and spaces. Prevents path traversal.
    Reserved Windows device names are suffixed with an underscore.
    """
    if not filename:
        filename = "unnamed"
    # Strip directory components to prevent traversal.
    name = os.path.basename(filename)
    # Replace invalid chars with underscore.
    name = re.sub("[" + re.escape(_INVALID_CHARS + _CONTROL_CHARS) + "]", "_", name)
    # Collapse multiple underscores.
    name = re.sub(r"_+", "_", name)
    # Strip leading/trailing dots and spaces.
    name = name.strip(". ")
    if not name:
        name = "unnamed"
    # Reserve device names.
    stem = PurePath(name).stem.upper()
    if stem in _RESERVED_NAMES:
        name = name + "_"
    # Truncate to max length, preserving extension where possible.
    if len(name) > max_length:
        stem, ext = os.path.splitext(name)
        keep = max_length - len(ext)
        name = (stem[: max(keep, 1)] + ext) if keep > 0 else stem[:max_length]
    return name or "unnamed"


def sanitize_customer_folder(customer_name: str, customer_id: str) -> str:
    """Build a sanitized customer folder name with a unique customer_id suffix."""
    safe = sanitize_filename(customer_name) or "customer"
    return f"{safe}_{customer_id}"


def sha256_file(path: str | os.PathLike[str]) -> str:
    """Return the SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def format_size(num_bytes: int | None) -> str:
    """Human-readable file size."""
    if num_bytes is None:
        return "-"
    if num_bytes < 1024:
        return f"{num_bytes} B"
    for unit in ("KB", "MB", "GB", "TB"):
        num_bytes /= 1024.0
        if num_bytes < 1024.0:
            return f"{num_bytes:.2f} {unit}"
    return f"{num_bytes:.2f} PB"


def is_allowed_extension(filename: str) -> bool:
    from utils.constants import ALLOWED_EXTENSIONS
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS


def ensure_parent_dir(path: str | os.PathLike[str]) -> None:
    parent = os.path.dirname(str(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
