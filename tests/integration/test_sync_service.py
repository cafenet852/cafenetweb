"""Integration-style tests for services.sync_service (mocked Supabase/downloads)."""

from __future__ import annotations

from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from database.models import Customer, Order, OrderFile
from services.sync_service import SyncService


class FakeSupabase:
    def __init__(self, order=None):
        self._order = order or {}

    def get_order(self, order_id):
        return dict(self._order) if self._order else None


class FakeDownloadManager:
    def __init__(self):
        self.calls = []

    async def download_order(self, order, customer_id, files):
        self.calls.append((order.id, customer_id, len(files)))
        # mark files completed
        for f in files:
            f.download_status = "completed"


@pytest.mark.asyncio
async def test_sync_resumes_incomplete_orders(tmp_path, repos):
    # Use the repos db directly
    oid = uuid4()
    cid = uuid4()
    repos["customers"].upsert(Customer(id=cid, full_name="", phone=""))
    repos["orders"].upsert(Order(id=oid, customer_id=cid, status="pending", total_files=1))
    repos["files"].upsert(OrderFile(
        id=uuid4(), order_id=oid, storage_path="c/o/f.pdf", original_name="f.pdf",
        mime_type="application/pdf", size_bytes=10, download_status="pending",
    ))

    fake_supabase = FakeSupabase({"id": str(oid), "customer_id": str(cid), "status": "pending",
                                  "total_files": 1, "total_size": 10})
    fake_dm = FakeDownloadManager()

    svc = SyncService(
        supabase=fake_supabase, db=repos["orders"].db,
        order_repo=repos["orders"], file_repo=repos["files"],
        download_manager=fake_dm, folder=MagicMock(), verifier=MagicMock(),
    )
    await svc.sync(str(cid))
    assert len(fake_dm.calls) == 1
    assert repos["orders"].get(oid).status == "completed"


def test_cleanup_orphan_parts(tmp_path, repos):
    from storage.folder_manager import FolderManager
    base = tmp_path / "base"
    (base / "c" / "o").mkdir(parents=True)
    (base / "c" / "o" / "orphan.txt.part").write_text("x")
    (base / "c" / "o" / "kept.txt.part").write_text("y")
    (base / "c" / "o" / "kept.txt").write_text("final")

    svc = SyncService(
        supabase=MagicMock(), db=repos["orders"].db,
        order_repo=repos["orders"], file_repo=repos["files"],
        download_manager=MagicMock(),
        folder=FolderManager(str(base)), verifier=MagicMock(),
    )
    removed = svc.cleanup_orphan_parts()
    assert removed == 1
    assert not (base / "c" / "o" / "orphan.txt.part").exists()
    assert (base / "c" / "o" / "kept.txt.part").exists()
