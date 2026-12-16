"""Entry point: QApplication, service wiring, asyncio worker thread, main window."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Coroutine
from pathlib import Path
from typing import Any

from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QApplication

from config.settings import Settings
from core.events import default_bus
from core.state import AppState
from database.local_db import LocalDB
from database.repositories import (
    DownloadLogRepository,
    OrderFileRepository,
    OrderRepository,
)
from services.download_manager import DownloadManager
from services.jwt_manager import JWTManager
from services.realtime_service import RealtimeService
from services.supabase_client import SupabaseClient
from services.sync_service import SyncService
from storage.file_verifier import FileVerifier
from storage.folder_manager import FolderManager
from ui.main_window import MainWindow
from ui.widgets.event_bridge import EventBridge
from utils.constants import APP_NAME
from utils.logging_config import get_logger, setup_logging

logger = get_logger("cafenet.main")


class AsyncioThread(QThread):
    """Runs an asyncio event loop on a background thread for all I/O."""

    def __init__(self) -> None:
        super().__init__()
        self._loop: asyncio.AbstractEventLoop | None = None

    def run(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def stop(self) -> None:
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self.wait(5000)


def main() -> int:
    setup_logging()
    settings = Settings()
    state = AppState()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    # Local SQLite + repositories
    db_path = Path(settings.local_storage_base) / "cafenet.db"
    db = LocalDB(str(db_path))
    db.migrate()
    order_repo = OrderRepository(db)
    file_repo = OrderFileRepository(db)
    log_repo = DownloadLogRepository(db)

    # Folder / storage
    folder = FolderManager(settings.local_storage_base)
    verifier = FileVerifier()

    # Auth / Supabase
    jwt_manager = JWTManager(settings)
    supabase = SupabaseClient(settings, jwt_manager)

    # Download manager
    download_manager = DownloadManager(
        supabase=supabase,
        db_files=file_repo,
        db_logs=log_repo,
        folder=folder,
        verifier=verifier,
        max_concurrent=settings.max_concurrent_downloads,
        max_retries=settings.download_retry_attempts,
    )

    # Sync service
    sync_service = SyncService(
        supabase=supabase, db=db,
        order_repo=order_repo, file_repo=file_repo,
        download_manager=download_manager, folder=folder, verifier=verifier,
    )

    # Realtime service (only if Supabase configured)
    realtime: RealtimeService | None = None
    if settings.supabase_url and settings.supabase_anon_key:
        realtime = RealtimeService(
            supabase_url=settings.supabase_url,
            anon_key=settings.supabase_anon_key,
            jwt_manager=jwt_manager,
            event_bus=default_bus,
        )

    # UI
    bridge = EventBridge(default_bus)
    window = MainWindow(settings, state, bridge)
    window.show()

    # Asyncio thread for I/O
    io_thread = AsyncioThread()
    io_thread.start()

    def schedule(coro: Coroutine[Any, Any, Any]) -> None:
        if io_thread._loop is not None:
            asyncio.run_coroutine_threadsafe(coro, io_thread._loop)

    # Wire quick actions
    window.dashboard.btn_sync.clicked.connect(
        lambda: schedule(sync_service.sync(str(settings.local_storage_base)))
    )

    # Start realtime + initial sync on the IO loop
    def bootstrap() -> None:
        if realtime:
            realtime.start()
        schedule(sync_service.sync(str(settings.local_storage_base)))

    bootstrap_timer = QTimer()
    bootstrap_timer.setSingleShot(True)
    bootstrap_timer.timeout.connect(bootstrap)
    bootstrap_timer.start(1000)

    def cleanup() -> None:
        bridge.stop()
        if realtime:
            realtime.stop()
        download_manager.close()
        io_thread.stop()
        db.close()

    app.aboutToQuit.connect(cleanup)

    try:
        return app.exec()
    finally:
        cleanup()


if __name__ == "__main__":
    sys.exit(main())
