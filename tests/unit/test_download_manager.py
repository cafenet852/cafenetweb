"""Unit tests for services.download_manager (mocked I/O, no network)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from database.models import Order, OrderFile
from services.download_manager import DownloadManager


class _MockStream:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    async def aiter_bytes(self, chunk_size=1024 * 1024):
        yield b"chunk1"
        yield b"chunk2"


class _MockClient:
    def stream(self, method, url):
        return _MockStream()


@pytest.mark.asyncio
async def test_download_file_success(repos, folder, verifier, tmp_path):
    supabase = MagicMock()
    supabase.get_signed_download_url.return_value = "http://test/file.pdf"

    dm = DownloadManager(
        supabase=supabase,
        db_files=repos["files"],
        db_logs=repos["logs"],
        folder=folder,
        verifier=verifier,
        max_concurrent=1,
        max_retries=1,
    )
    dm._client = _MockClient()

    oid = uuid4()
    file = OrderFile(
        id=uuid4(), order_id=oid, storage_path="c/o/f.pdf",
        original_name="f.pdf", mime_type="application/pdf", size_bytes=100,
        download_status="pending",
    )
    repos["orders"].upsert(Order(id=oid, customer_id=None, status="pending", total_files=1))
    repos["files"].upsert(file)
    result = await dm.download_file(file, "cust-1", str(oid))

    assert result.success is True
    assert result.local_path is not None
    assert Path(result.local_path).exists()
    fetched = repos["files"].get(file.id)
    assert fetched.download_status == "completed"
    assert fetched.local_path == result.local_path


@pytest.mark.asyncio
async def test_download_file_verification_failure_fails(repos, folder, tmp_path):
    from storage.file_verifier import FileVerifier

    class FailingVerifier(FileVerifier):
        def verify(self, file_path, expected_checksum=None):
            return False

    supabase = MagicMock()
    supabase.get_signed_download_url.return_value = "http://test/file.pdf"

    dm = DownloadManager(
        supabase=supabase,
        db_files=repos["files"],
        db_logs=repos["logs"],
        folder=folder,
        verifier=FailingVerifier(),
        max_concurrent=1,
        max_retries=1,
    )
    dm._client = _MockClient()

    oid = uuid4()
    file = OrderFile(
        id=uuid4(), order_id=oid, storage_path="c/o/f.pdf",
        original_name="f.pdf", mime_type="application/pdf", size_bytes=100,
        checksum_sha256="abc", download_status="pending",
    )
    repos["orders"].upsert(Order(id=oid, customer_id=None, status="pending", total_files=1))
    repos["files"].upsert(file)
    result = await dm.download_file(file, "cust-1", str(oid))
    assert result.success is False
    fetched = repos["files"].get(file.id)
    assert fetched.download_status == "failed"
