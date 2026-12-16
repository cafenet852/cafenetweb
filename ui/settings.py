"""Settings tab: storage path, auto-start, concurrency, notifications, logging."""

from __future__ import annotations

import os
import winreg

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings


class SettingsTab(QWidget):
    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self.settings = settings
        self._build_ui()
        self._load()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Storage
        storage_group = QGroupBox("Storage")
        storage_layout = QFormLayout(storage_group)
        self.storage_path = QLabel()
        self.storage_path.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        btn_browse = QPushButton("Browse…")
        btn_browse.clicked.connect(self._browse_storage)
        row = QHBoxLayout()
        row.addWidget(self.storage_path)
        row.addWidget(btn_browse)
        storage_layout.addRow("Base path", row)
        layout.addWidget(storage_group)

        # Auto-start
        start_group = QGroupBox("Auto-start")
        start_layout = QHBoxLayout(start_group)
        self.chk_autostart = QCheckBox("Start with Windows")
        self.chk_autostart.stateChanged.connect(self._toggle_autostart)
        start_layout.addWidget(self.chk_autostart)
        start_layout.addStretch()
        layout.addWidget(start_group)

        # Downloads
        dl_group = QGroupBox("Downloads")
        dl_layout = QFormLayout(dl_group)
        self.spin_concurrent = QSpinBox()
        self.spin_concurrent.setRange(1, 10)
        self.spin_concurrent.valueChanged.connect(self._save)
        dl_layout.addRow("Concurrent downloads", self.spin_concurrent)
        self.chk_notifications = QCheckBox("Enable notifications")
        self.chk_notifications.stateChanged.connect(self._save)
        dl_layout.addRow(self.chk_notifications)
        layout.addWidget(dl_group)

        # Advanced
        adv_group = QGroupBox("Advanced")
        adv_layout = QFormLayout(adv_group)
        self.spin_retention = QSpinBox()
        self.spin_retention.setRange(1, 365)
        self.spin_retention.valueChanged.connect(self._save)
        adv_layout.addRow("Log retention (days)", self.spin_retention)
        self.btn_sync = QPushButton("Sync Now")
        self.btn_sync.clicked.connect(self._sync_now)
        adv_layout.addRow(self.btn_sync)
        layout.addWidget(adv_group)

        layout.addStretch()

    def _load(self) -> None:
        self.storage_path.setText(self.settings.local_storage_base)
        self.spin_concurrent.setValue(self.settings.max_concurrent_downloads)
        self.chk_notifications.setChecked(self.settings.enable_notifications)
        self.spin_retention.setValue(self.settings.log_retention_days)
        self.chk_autostart.setChecked(self._is_autostart_enabled())

    def _save(self) -> None:
        self.settings.local_storage_base = self.storage_path.text()
        self.settings.max_concurrent_downloads = self.spin_concurrent.value()
        self.settings.enable_notifications = self.chk_notifications.isChecked()
        self.settings.log_retention_days = self.spin_retention.value()
        # Note: pydantic BaseSettings does not persist to disk; this updates the
        # in-memory object. A real deployment would write back to .env.

    def _browse_storage(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select storage base folder")
        if folder:
            self.storage_path.setText(folder)
            self._save()

    def _is_autostart_enabled(self) -> bool:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0, winreg.KEY_READ,
            ) as key:
                winreg.QueryValueEx(key, "CafeNetFileReceiver")
                return True
        except FileNotFoundError:
            return False
        except OSError:
            return False

    def _toggle_autostart(self, state) -> None:
        enabled = state == Qt.CheckState.Checked.value
        try:
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            value = f'"{os.path.abspath(__file__)}" --minimized'
            if enabled:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.SetValueEx(key, "CafeNetFileReceiver", 0, winreg.REG_SZ, value)
            else:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.DeleteValue(key, "CafeNetFileReceiver")
        except OSError as exc:
            QMessageBox.warning(self, "Auto-start", f"Could not update auto-start: {exc}")
            self.chk_autostart.setChecked(not enabled)

    def _sync_now(self) -> None:
        QMessageBox.information(self, "Sync", "Sync service triggered (wired in main app).")
