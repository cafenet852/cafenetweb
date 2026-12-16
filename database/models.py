"""Data models for local tracking (dataclasses, DB-agnostic)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4


@dataclass
class Customer:
    id: UUID = field(default_factory=uuid4)
    full_name: str = ""
    phone: str = ""
    created_at: datetime | None = None


@dataclass
class Order:
    id: UUID = field(default_factory=uuid4)
    customer_id: UUID | None = None
    status: str = "pending"
    total_files: int = 0
    total_size: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class OrderFile:
    id: UUID = field(default_factory=uuid4)
    order_id: UUID | None = None
    storage_path: str = ""
    original_name: str = ""
    mime_type: str = ""
    size_bytes: int = 0
    checksum_sha256: str | None = None
    download_status: str = "pending"
    downloaded_at: datetime | None = None
    local_path: str | None = None
    created_at: datetime | None = None


@dataclass
class DownloadLog:
    id: int | None = None
    order_id: UUID | None = None
    file_id: UUID | None = None
    event_type: str = ""
    message: str = ""
    metadata: dict = field(default_factory=dict)
    created_at: datetime | None = None
