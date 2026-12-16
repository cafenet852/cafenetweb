"""SQLite local database: connection, schema migrations, and helpers."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1

MIGRATIONS = [
    """
    CREATE TABLE IF NOT EXISTS customers (
        id TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        created_at TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS orders (
        id TEXT PRIMARY KEY,
        customer_id TEXT REFERENCES customers(id) ON DELETE CASCADE,
        status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'downloading', 'completed', 'failed')),
        total_files INT NOT NULL DEFAULT 0,
        total_size BIGINT NOT NULL DEFAULT 0,
        created_at TEXT,
        updated_at TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS order_files (
        id TEXT PRIMARY KEY,
        order_id TEXT REFERENCES orders(id) ON DELETE CASCADE,
        storage_path TEXT NOT NULL,
        original_name TEXT NOT NULL,
        mime_type TEXT NOT NULL,
        size_bytes BIGINT NOT NULL,
        checksum_sha256 TEXT,
        download_status TEXT NOT NULL DEFAULT 'pending' CHECK (download_status IN ('pending', 'downloading', 'completed', 'failed', 'verified')),
        downloaded_at TEXT,
        local_path TEXT,
        created_at TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS download_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT REFERENCES orders(id) ON DELETE SET NULL,
        file_id TEXT REFERENCES order_files(id) ON DELETE SET NULL,
        event_type TEXT NOT NULL,
        message TEXT,
        metadata TEXT,
        created_at TEXT
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_order_files_order ON order_files(order_id);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_order_files_status ON order_files(download_status);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_download_logs_order ON download_logs(order_id);
    """,
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """,
    "INSERT OR REPLACE INTO schema_meta(key, value) VALUES ('version', ?);",
]


class LocalDB:
    """Wrapper around a SQLite connection with WAL mode and foreign keys."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def migrate(self) -> None:
        conn = self.connect()
        cur = conn.cursor()
        cur.execute(
            "CREATE TABLE IF NOT EXISTS schema_meta (key TEXT PRIMARY KEY, value TEXT);"
        )
        cur.execute("SELECT value FROM schema_meta WHERE key='version'")
        row = cur.fetchone()
        current_version = int(row["value"]) if row else 0

        for index in range(current_version, len(MIGRATIONS)):
            migration = MIGRATIONS[index]
            if migration.strip().endswith("VALUES ('version', ?);"):
                cur.execute(migration, (str(index + 1),))
            else:
                cur.execute(migration)
            conn.execute(
                "INSERT OR REPLACE INTO schema_meta(key, value) VALUES ('version', ?);",
                (str(index + 1),),
            )
        conn.commit()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.connect().execute(sql, params)

    def executemany(self, sql: str, params: list[tuple]) -> sqlite3.Cursor:
        return self.connect().executemany(sql, params)

    def commit(self) -> None:
        self.connect().commit()

    def fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        return self.connect().execute(sql, params).fetchone()

    def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self.connect().execute(sql, params).fetchall()

    def __enter__(self) -> LocalDB:
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.commit()
        self.close()
