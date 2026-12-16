"""Data access layer for local SQLite tracking."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from database.local_db import LocalDB
from database.models import Customer, DownloadLog, Order, OrderFile
from utils.logging_config import log_event, logger


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class CustomerRepository:
    def __init__(self, db: LocalDB) -> None:
        self.db = db

    def upsert(self, customer: Customer) -> Customer:
        self.db.execute(
            """
            INSERT INTO customers (id, full_name, phone, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET full_name=excluded.full_name, phone=excluded.phone
            """,
            (
                str(customer.id),
                customer.full_name,
                customer.phone,
                customer.created_at.isoformat() if customer.created_at else _now_iso(),
            ),
        )
        self.db.commit()
        log_event(logger, 20, "Customer upserted", event_type="customer_upserted",
                  customer_id=str(customer.id))
        return customer

    def get_by_phone(self, phone: str) -> Customer | None:
        row = self.db.fetchone(
            "SELECT * FROM customers WHERE phone = ?", (phone,)
        )
        return self._row_to_customer(row) if row else None

    def _row_to_customer(self, row) -> Customer:
        return Customer(
            id=UUID(row["id"]),
            full_name=row["full_name"],
            phone=row["phone"],
            created_at=row["created_at"],
        )


class OrderRepository:
    def __init__(self, db: LocalDB) -> None:
        self.db = db

    def upsert(self, order: Order) -> Order:
        now = _now_iso()
        self.db.execute(
            """
            INSERT INTO orders (id, customer_id, status, total_files, total_size, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status=excluded.status,
                total_files=excluded.total_files,
                total_size=excluded.total_size,
                updated_at=excluded.updated_at
            """,
            (
                str(order.id),
                str(order.customer_id) if order.customer_id else None,
                order.status,
                order.total_files,
                order.total_size,
                order.created_at.isoformat() if order.created_at else now,
                now,
            ),
        )
        self.db.commit()
        log_event(logger, 20, "Order upserted", event_type="order_upserted",
                  order_id=str(order.id))
        return order

    def get(self, order_id: UUID) -> Order | None:
        row = self.db.fetchone("SELECT * FROM orders WHERE id = ?", (str(order_id),))
        return self._row_to_order(row) if row else None

    def list_not_completed(self) -> list[Order]:
        rows = self.db.fetchall(
            "SELECT * FROM orders WHERE status != 'completed' ORDER BY created_at DESC"
        )
        return [self._row_to_order(r) for r in rows]

    def list_recent(self, limit: int = 100) -> list[Order]:
        rows = self.db.fetchall(
            "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return [self._row_to_order(r) for r in rows]

    def update_status(self, order_id: UUID, status: str) -> None:
        self.db.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now_iso(), str(order_id)),
        )
        self.db.commit()

    def _row_to_order(self, row) -> Order:
        return Order(
            id=UUID(row["id"]),
            customer_id=UUID(row["customer_id"]) if row["customer_id"] else None,
            status=row["status"],
            total_files=row["total_files"],
            total_size=row["total_size"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


class OrderFileRepository:
    def __init__(self, db: LocalDB) -> None:
        self.db = db

    def upsert(self, file: OrderFile) -> OrderFile:
        now = _now_iso()
        self.db.execute(
            """
            INSERT INTO order_files (id, order_id, storage_path, original_name, mime_type,
                size_bytes, checksum_sha256, download_status, downloaded_at, local_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                storage_path=excluded.storage_path,
                original_name=excluded.original_name,
                mime_type=excluded.mime_type,
                size_bytes=excluded.size_bytes,
                checksum_sha256=excluded.checksum_sha256,
                download_status=excluded.download_status,
                downloaded_at=excluded.downloaded_at,
                local_path=excluded.local_path
            """,
            (
                str(file.id),
                str(file.order_id) if file.order_id else None,
                file.storage_path,
                file.original_name,
                file.mime_type,
                file.size_bytes,
                file.checksum_sha256,
                file.download_status,
                file.downloaded_at.isoformat() if file.downloaded_at else None,
                file.local_path,
                file.created_at.isoformat() if file.created_at else now,
            ),
        )
        self.db.commit()
        return file

    def get(self, file_id: UUID) -> OrderFile | None:
        row = self.db.fetchone("SELECT * FROM order_files WHERE id = ?", (str(file_id),))
        return self._row_to_file(row) if row else None

    def list_by_order(self, order_id: UUID) -> list[OrderFile]:
        rows = self.db.fetchall(
            "SELECT * FROM order_files WHERE order_id = ? ORDER BY created_at",
            (str(order_id),),
        )
        return [self._row_to_file(r) for r in rows]

    def list_pending(self) -> list[OrderFile]:
        rows = self.db.fetchall(
            "SELECT * FROM order_files WHERE download_status IN ('pending', 'downloading') "
            "ORDER BY created_at"
        )
        return [self._row_to_file(r) for r in rows]

    def update_status(self, file_id: UUID, status: str, local_path: str | None = None,
                      checksum: str | None = None) -> None:
        fields = ["download_status = ?", "downloaded_at = ?"]
        params: list = [status, _now_iso() if status in ("completed", "verified") else None]
        if local_path is not None:
            fields.append("local_path = ?")
            params.append(local_path)
        if checksum is not None:
            fields.append("checksum_sha256 = ?")
            params.append(checksum)
        params.append(str(file_id))
        self.db.execute(
            f"UPDATE order_files SET {', '.join(fields)} WHERE id = ?",
            tuple(params),
        )
        self.db.commit()

    def _row_to_file(self, row) -> OrderFile:
        return OrderFile(
            id=UUID(row["id"]),
            order_id=UUID(row["order_id"]) if row["order_id"] else None,
            storage_path=row["storage_path"],
            original_name=row["original_name"],
            mime_type=row["mime_type"],
            size_bytes=row["size_bytes"],
            checksum_sha256=row["checksum_sha256"],
            download_status=row["download_status"],
            downloaded_at=row["downloaded_at"],
            local_path=row["local_path"],
            created_at=row["created_at"],
        )


class DownloadLogRepository:
    def __init__(self, db: LocalDB) -> None:
        self.db = db

    def insert(self, log: DownloadLog) -> DownloadLog:
        self.db.execute(
            """
            INSERT INTO download_logs (order_id, file_id, event_type, message, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(log.order_id) if log.order_id else None,
                str(log.file_id) if log.file_id else None,
                log.event_type,
                log.message,
                __import__("json").dumps(log.metadata),
                log.created_at.isoformat() if log.created_at else _now_iso(),
            ),
        )
        self.db.commit()
        return log

    def list_by_order(self, order_id: UUID, limit: int = 50) -> list[DownloadLog]:
        rows = self.db.fetchall(
            "SELECT * FROM download_logs WHERE order_id = ? ORDER BY created_at DESC LIMIT ?",
            (str(order_id), limit),
        )
        return [self._row_to_log(r) for r in rows]

    def _row_to_log(self, row) -> DownloadLog:
        import json
        return DownloadLog(
            id=row["id"],
            order_id=UUID(row["order_id"]) if row["order_id"] else None,
            file_id=UUID(row["file_id"]) if row["file_id"] else None,
            event_type=row["event_type"],
            message=row["message"],
            metadata=json.loads(row["metadata"]) if row["metadata"] else {},
            created_at=row["created_at"],
        )
