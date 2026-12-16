"""Pytest fixtures: temp DB, temp storage folder, settings, repositories."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from config.settings import Settings
from database.local_db import LocalDB
from database.repositories import (
    CustomerRepository,
    DownloadLogRepository,
    OrderFileRepository,
    OrderRepository,
)
from storage.file_verifier import FileVerifier
from storage.folder_manager import FolderManager


@pytest.fixture
def tmp_settings(tmp_path: Path) -> Settings:
    return Settings(
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        jwt_secret="test-secret",
        local_storage_base=str(tmp_path / "storage"),
        max_concurrent_downloads=2,
        download_retry_attempts=2,
        log_retention_days=7,
    )


@pytest.fixture
def tmp_db(tmp_path: Path) -> LocalDB:
    db = LocalDB(str(tmp_path / "cafenet.db"))
    db.migrate()
    yield db
    db.close()


@pytest.fixture
def repos(tmp_db: LocalDB):
    return {
        "customers": CustomerRepository(tmp_db),
        "orders": OrderRepository(tmp_db),
        "files": OrderFileRepository(tmp_db),
        "logs": DownloadLogRepository(tmp_db),
    }


@pytest.fixture
def folder(tmp_settings: Settings) -> FolderManager:
    return FolderManager(tmp_settings.local_storage_base)


@pytest.fixture
def verifier() -> FileVerifier:
    return FileVerifier()


@pytest.fixture
def sample_order() -> dict:
    from database.models import Order
    return Order(
        id=uuid.uuid4(),
        customer_id=uuid.uuid4(),
        status="pending",
        total_files=1,
        total_size=100,
    )


@pytest.fixture
def sample_file() -> dict:
    from database.models import OrderFile
    return OrderFile(
        id=uuid.uuid4(),
        order_id=uuid.uuid4(),
        storage_path="customer/order/file.pdf",
        original_name="file.pdf",
        mime_type="application/pdf",
        size_bytes=100,
        download_status="pending",
    )
