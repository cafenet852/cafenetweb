"""Startup sync service: recovers missed/incomplete orders on launch."""

from __future__ import annotations

from pathlib import Path

from database.local_db import LocalDB
from database.models import Order
from database.repositories import OrderFileRepository, OrderRepository
from services.download_manager import DownloadManager
from services.supabase_client import SupabaseClient
from storage.file_verifier import FileVerifier
from storage.folder_manager import FolderManager
from utils.logging_config import log_event, logger


class SyncService:
    """On startup, query non-completed orders and resume their downloads."""

    def __init__(self, supabase: SupabaseClient, db: LocalDB,
                 order_repo: OrderRepository, file_repo: OrderFileRepository,
                 download_manager: DownloadManager, folder: FolderManager,
                 verifier: FileVerifier) -> None:
        self.supabase = supabase
        self.db = db
        self.order_repo = order_repo
        self.file_repo = file_repo
        self.download_manager = download_manager
        self.folder = folder
        self.verifier = verifier

    async def sync(self, customer_id: str) -> None:
        """Resume all incomplete orders for the given customer."""
        orders = self.order_repo.list_not_completed()
        log_event(logger, 20, "Sync starting", event_type="sync_starting",
                  metadata={"pending_orders": len(orders)})
        for order in orders:
            try:
                await self._sync_order(order, customer_id)
            except Exception as exc:  # pragma: no cover - network dependent
                logger.warning("Sync failed for order %s: %s", order.id, exc)
                self.order_repo.update_status(order.id, "failed")
        log_event(logger, 20, "Sync complete", event_type="sync_complete")

    async def _sync_order(self, order: Order, customer_id: str) -> None:
        files = self.file_repo.list_by_order(order.id)
        if not files:
            # Refresh from Supabase to get file list.
            remote = self.supabase.get_order(str(order.id))
            if remote:
                self.order_repo.upsert(self._remote_to_order(remote))
            files = self.file_repo.list_by_order(order.id)
        await self.download_manager.download_order(order, customer_id, files)
        self.order_repo.update_status(order.id, "completed")

    def cleanup_orphan_parts(self) -> int:
        """Remove orphaned `.part` files whose final file no longer exists."""
        removed = 0
        base = self.folder.base_path
        if not base.exists():
            return 0
        for customer_dir in base.iterdir():
            if not customer_dir.is_dir():
                continue
            for order_dir in customer_dir.iterdir():
                if not order_dir.is_dir():
                    continue
                for part in order_dir.glob("*.part"):
                    final = part.with_suffix("")  # strip `.part` -> original name
                    # .part path is `name.ext.part`; strip only the trailing `.part`
                    final = Path(str(part)[:-5])
                    if not final.exists():
                        try:
                            part.unlink()
                            removed += 1
                        except OSError:
                            pass
        return removed

    @staticmethod
    def _remote_to_order(remote: dict) -> Order:
        from uuid import UUID
        return Order(
            id=UUID(remote["id"]),
            customer_id=UUID(remote["customer_id"]) if remote.get("customer_id") else None,
            status=remote.get("status", "pending"),
            total_files=remote.get("total_files", 0),
            total_size=remote.get("total_size", 0),
        )
