"""Application state (connection, downloads, sync)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConnectionState:
    connected: bool = False
    reconnecting: bool = False
    reconnect_attempt: int = 0
    last_error: str | None = None


@dataclass
class DownloadState:
    active_downloads: int = 0
    completed_today: int = 0
    failed_today: int = 0
    total_size_downloaded_bytes: int = 0


@dataclass
class AppState:
    connection: ConnectionState = field(default_factory=ConnectionState)
    downloads: DownloadState = field(default_factory=DownloadState)
    service_running: bool = False
    service_paused: bool = False
    jwt_valid: bool = False

    def mark_connected(self) -> None:
        self.connection.connected = True
        self.connection.reconnecting = False
        self.connection.reconnect_attempt = 0
        self.connection.last_error = None

    def mark_disconnected(self, error: str | None = None) -> None:
        self.connection.connected = False
        self.connection.reconnecting = False
        if error:
            self.connection.last_error = error

    def mark_reconnecting(self, attempt: int, error: str | None = None) -> None:
        self.connection.connected = False
        self.connection.reconnecting = True
        self.connection.reconnect_attempt = attempt
        if error:
            self.connection.last_error = error
