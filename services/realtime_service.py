"""Realtime subscription manager for Supabase Realtime on the `orders` table."""

from __future__ import annotations

import asyncio
import threading
from typing import Any

from core.events import default_bus
from core.exceptions import RealtimeError
from services.jwt_manager import JWTManager
from utils.constants import (
    HEARTBEAT_INTERVAL_SECONDS,
    RECONNECT_BASE_DELAY,
    RECONNECT_MAX_DELAY,
)
from utils.logging_config import log_event, logger


class RealtimeService:
    """Subscribes to Supabase Realtime INSERT/UPDATE on `orders`.

    Runs the Realtime client on a background thread (asyncio loop) and forwards
    events to the application event bus.
    """

    def __init__(self, supabase_url: str, anon_key: str,
                 jwt_manager: JWTManager,
                 event_bus=None) -> None:
        self.supabase_url = supabase_url
        self.anon_key = anon_key
        self.jwt = jwt_manager
        self.bus = event_bus or default_bus
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._realtime_client = None
        self._channel = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._connected = False
        self._reconnect_delay = RECONNECT_BASE_DELAY
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ lifecycle

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="realtime", daemon=True)
        self._thread.start()
        log_event(logger, 20, "Realtime service starting", event_type="realtime_starting")

    def stop(self) -> None:
        self._stop.set()
        if self._realtime_client is not None:
            try:
                self._realtime_client.disconnect()
            except Exception:  # pragma: no cover - best effort
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        self._connected = False
        log_event(logger, 20, "Realtime service stopped", event_type="realtime_stopped")

    @property
    def connected(self) -> bool:
        return self._connected

    # ------------------------------------------------------------------ internals

    def _run(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._main_loop())
        finally:
            self._loop.close()

    async def _main_loop(self) -> None:
        while not self._stop.is_set():
            try:
                await self._connect_and_listen()
            except RealtimeError as exc:
                logger.warning("Realtime error: %s", exc)
            except Exception as exc:  # pragma: no cover - network dependent
                logger.warning("Realtime unexpected error: %s", exc)
            if self._stop.is_set():
                break
            await self._backoff_sleep()

    async def _connect_and_listen(self) -> None:
        from realtime import RealtimeClient

        headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {self.jwt.get_token()}",
        }
        ws_url = self.supabase_url.replace("https://", "wss://") + "/realtime/v1"
        client = RealtimeClient(ws_url, {"headers": headers})
        channel = client.channel("realtime:public:orders")

        def on_insert(payload: Any):
            self.bus.publish("new_order", payload)

        def on_update(payload: Any):
            self.bus.publish("order_status_changed", payload)

        channel.on_postgres_changes(
            event="INSERT", schema="public", table="orders", callback=on_insert
        )
        channel.on_postgres_changes(
            event="UPDATE", schema="public", table="orders", callback=on_update
        )

        self._realtime_client = client
        self._channel = channel
        await client.connect()
        self._connected = True
        self._reconnect_delay = RECONNECT_BASE_DELAY
        log_event(logger, 20, "Realtime connected", event_type="realtime_connected")

        # Heartbeat + wait until stop.
        while not self._stop.is_set():
            await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)
            try:
                client.send_heartbeat()
            except Exception:  # pragma: no cover - network dependent
                raise RealtimeError("heartbeat failed")

        self._connected = False
        await client.disconnect()
        self._realtime_client = None
        self._channel = None

    async def _backoff_sleep(self) -> None:
        delay = min(self._reconnect_delay, RECONNECT_MAX_DELAY)
        self._reconnect_delay = min(self._reconnect_delay * 2, RECONNECT_MAX_DELAY)
        log_event(logger, 30, "Realtime reconnecting", event_type="realtime_reconnecting",
                  metadata={"delay": delay})
        await asyncio.sleep(delay)
