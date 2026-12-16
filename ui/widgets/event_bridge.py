"""Qt-aware event bridge: forwards EventBus events to the GUI thread.

Qt signal emission is thread-safe; receivers living in the GUI thread are
invoked via queued connections automatically.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from core.events import EventBus


class EventBridge(QObject):
    new_order = Signal(object)
    order_status_changed = Signal(object)
    file_downloaded = Signal(object)
    file_failed = Signal(object)
    connection_changed = Signal(bool)

    def __init__(self, event_bus: EventBus) -> None:
        super().__init__()
        self._bus = event_bus

    def start(self) -> None:
        self._bus.subscribe("new_order", self._on_new_order)
        self._bus.subscribe("order_status_changed", self._on_order_status_changed)
        self._bus.subscribe("file_downloaded", self._on_file_downloaded)
        self._bus.subscribe("file_failed", self._on_file_failed)
        self._bus.subscribe("connection_changed", self._on_connection_changed)

    def stop(self) -> None:
        self._bus.unsubscribe("new_order", self._on_new_order)
        self._bus.unsubscribe("order_status_changed", self._on_order_status_changed)
        self._bus.unsubscribe("file_downloaded", self._on_file_downloaded)
        self._bus.unsubscribe("file_failed", self._on_file_failed)
        self._bus.unsubscribe("connection_changed", self._on_connection_changed)

    def _on_new_order(self, payload) -> None:
        self.new_order.emit(payload)

    def _on_order_status_changed(self, payload) -> None:
        self.order_status_changed.emit(payload)

    def _on_file_downloaded(self, payload) -> None:
        self.file_downloaded.emit(payload)

    def _on_file_failed(self, payload) -> None:
        self.file_failed.emit(payload)

    def _on_connection_changed(self, connected) -> None:
        self.connection_changed.emit(bool(connected))
