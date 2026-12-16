"""Dashboard tab: connection status, stats, quick actions."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.state import AppState


class DashboardTab(QWidget):
    def __init__(self, state: AppState) -> None:
        super().__init__()
        self.state = state
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Connection status
        conn_group = QGroupBox("Connection")
        conn_layout = QHBoxLayout(conn_group)
        self.conn_label = QLabel("Disconnected")
        self.conn_label.setStyleSheet("font-weight: bold; color: #DC2626;")
        conn_layout.addWidget(self.conn_label)
        conn_layout.addStretch()
        layout.addWidget(conn_group)

        # Stats
        stats_group = QGroupBox("Today")
        stats_layout = QGridLayout(stats_group)
        self.customers_label = QLabel("0")
        self.files_label = QLabel("0")
        self.size_label = QLabel("0 MB")
        stats_layout.addWidget(QLabel("Customers"), 0, 0)
        stats_layout.addWidget(self.customers_label, 0, 1)
        stats_layout.addWidget(QLabel("Files"), 1, 0)
        stats_layout.addWidget(self.files_label, 1, 1)
        stats_layout.addWidget(QLabel("Total Size"), 2, 0)
        stats_layout.addWidget(self.size_label, 2, 1)
        layout.addWidget(stats_group)

        # Service status
        svc_group = QGroupBox("Service")
        svc_layout = QHBoxLayout(svc_group)
        self.svc_label = QLabel("Stopped")
        svc_layout.addWidget(self.svc_label)
        svc_layout.addStretch()
        self.btn_sync = QPushButton("Sync Now")
        self.btn_sync.clicked.connect(self._sync)
        svc_layout.addWidget(self.btn_sync)
        layout.addWidget(svc_group)

        layout.addStretch()

    def set_connection(self, connected: bool) -> None:
        self.conn_label.setText("Connected" if connected else "Disconnected")
        self.conn_label.setStyleSheet(
            f"font-weight: bold; color: {'#16A34A' if connected else '#DC2626'};"
        )

    def refresh(self) -> None:
        self.set_connection(self.state.connection.connected)
        self.files_label.setText(str(self.state.downloads.completed_today))
        self.size_label.setText(
            f"{self.state.downloads.total_size_downloaded_bytes / (1024 * 1024):.2f} MB"
        )

    def _sync(self) -> None:
        # Triggered externally via settings "Sync Now" wiring in main app.
        pass
