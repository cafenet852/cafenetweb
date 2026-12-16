"""Unit tests for storage.file_verifier."""

from __future__ import annotations

from pathlib import Path

from storage.file_verifier import FileVerifier
from utils.helpers import sha256_file


def test_verify_matching_checksum(tmp_path):
    p = tmp_path / "file.txt"
    p.write_bytes(b"hello world")
    checksum = sha256_file(p)
    assert FileVerifier().verify(p, checksum) is True


def test_verify_mismatch_checksum(tmp_path):
    p = tmp_path / "file.txt"
    p.write_bytes(b"hello")
    assert FileVerifier().verify(p, "deadbeef") is False


def test_verify_missing_file():
    assert FileVerifier().verify(Path("does-not-exist.pdf"), "abc") is False


def test_verify_no_expected_passes(tmp_path):
    p = tmp_path / "file.txt"
    p.write_bytes(b"data")
    assert FileVerifier().verify(p, None) is True


def test_compute(tmp_path):
    p = tmp_path / "file.txt"
    p.write_bytes(b"hello world")
    from utils.helpers import sha256_bytes
    assert FileVerifier().compute(p) == sha256_bytes(b"hello world")
