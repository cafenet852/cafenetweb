"""Unit tests for utils.helpers."""

from __future__ import annotations

import pytest

from utils.helpers import (
    format_size,
    is_allowed_extension,
    sanitize_customer_folder,
    sanitize_filename,
    sha256_bytes,
)


@pytest.mark.parametrize("unsafe, expected", [
    ("../../etc/passwd", "passwd"),
    ("file<>:name.pdf", "file_name.pdf"),
    ("CON.pdf", "CON.pdf_"),
    ("  spaced  .pdf ", "spaced  .pdf"),
    ("a" * 300 + ".pdf", None),  # truncated
])
def test_sanitize_filename(unsafe, expected):
    result = sanitize_filename(unsafe)
    assert "/" not in result and "\\" not in result
    if expected is not None:
        assert result == expected
    else:
        assert len(result) <= 200


def test_sanitize_customer_folder():
    folder = sanitize_customer_folder("John Doe", "abc-123")
    assert folder == "John Doe_abc-123"


def test_sha256_bytes():
    assert sha256_bytes(b"") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


@pytest.mark.parametrize("size, expected", [
    (0, "0 B"),
    (1500, "1.46 KB"),
    (1024 * 1024 * 5, "5.00 MB"),
    (None, "-"),
])
def test_format_size(size, expected):
    assert format_size(size) == expected


def test_is_allowed_extension():
    assert is_allowed_extension("doc.pdf")
    assert not is_allowed_extension("script.exe")
    assert not is_allowed_extension("noext")
