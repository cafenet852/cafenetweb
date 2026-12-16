"""Main window: QMainWindow with tabs, system tray, and event bridge."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QSystemTrayIcon,
    QTabWidget,
)

from config.settings import Settings
from core.state import AppState
from ui.dashboard import DashboardTab
from ui.downloads import DownloadsTab
from ui.logs import LogsTab
from ui.settings import SettingsTab
from ui.widgets.event_bridge import EventBridge
from utils.logging_config import get_logger

logger = get_logger("cafenet.ui.main_window")


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings, state: AppState,
                 event_bridge: EventBridge) -> None:
        super().__init__()
        self.settings = settings
        self.state = state
        self.bridge = event_bridge

        self.setWindowTitle(f"{settings.APP_NAME if hasattr(settings, 'APP_NAME') else 'CafeNet File Receiver'}")
        self.resize(1000, 700)

        # Tabs
        self.tabs = QTabWidget()
        self.dashboard = DashboardTab(state)
        self.downloads = DownloadsTab()
        self.settings_tab = SettingsTab(settings)
        self.logs = LogsTab()
        self.tabs.addTab(self.dashboard, "Dashboard")
        self.tabs.addTab(self.downloads, "Recent Downloads")
        self.tabs.addTab(self.settings_tab, "Settings")
        self.tabs.addTab(self.logs, "Logs")
        self.setCentralWidget(self.tabs)

        # Status bar
        self.status_label = QLabel("Disconnected")
        self.statusBar().addWidget(self.status_label)

        # System tray
        self._setup_tray()

        # Event bridge connections
        self.bridge.connection_changed.connect(self._on_connection_changed)
        self.bridge.new_order.connect(self._on_new_order)
        self.bridge.file_downloaded.connect(self._on_file_downloaded)
        self.bridge.file_failed.connect(self._on_file_failed)
        self.bridge.start()

        # Periodic dashboard refresh
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self.dashboard.refresh)
        self._refresh_timer.start(5000)

    # ------------------------------------------------------------------ tray

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(self)
        self.tray.setToolTip("CafeNet File Receiver - Disconnected")
        try:
            self.tray.setIcon(QIcon.fromTheme("application-x-executable"))
        except Exception:
            pass

        menu_actions = []
        self.action_open = QAction("Open", self)
        self.action_open.triggered.connect(self.showNormal)
        menu_actions.append(self.action_open)

        self.action_settings = QAction("Settings", self)
        self.action_settings.triggered.connect(lambda: self.tabs.setCurrentWidget(self.settings_tab))
        menu_actions.append(self.action_settings)

        self.action_exit = QAction("Exit", self)
        self.action_exit.triggered.connect(self._exit_app)
        menu_actions.append(self.action_exit)

        from PySide6.QtWidgets import QMenu
        self.tray_menu = QMenu()
        for act in menu_actions:
            self.tray_menu.addAction(act)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason) -> None:
        from PySide6.QtWidgets import QSystemTrayIcon
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.showNormal()
            self.activateWindow()

    def _exit_app(self) -> None:
        self.tray.hide()
        QApplication.instance().quit()

    # ------------------------------------------------------------------ events

    def _on_connection_changed(self, connected: bool) -> None:
        self.state.connection.mark_connected() if connected else self.state.connection.mark_disconnected()
        text = "Connected" if connected else "Disconnected"
        self.status_label.setText(text)
        self.tray.setToolTip(f"CafeNet File Receiver - {text}")
        self.dashboard.set_connection(connected)

    def _on_new_order(self, payload) -> None:
        logger.info("New order received", extra={"event_type": "new_order"})
        self.downloads.refresh()
        self.dashboard.refresh()
        self.tray.showMessage("CafeNet", "New order received", QSystemTrayIcon.MessageIcon.Information, 5000)

    def _on_file_downloaded(self, payload) -> None:
        self.downloads.refresh()
        self.dashboard.refresh()

    def _on_file_failed(self, payload) -> None:
        self.downloads.refresh()
        self.dashboard.refresh()

    # ------------------------------------------------------------------ window

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.settings.minimize_to_tray and self.tray.isVisible():
            event.ignore()
            self.hide()
            self.tray.showMessage(
                "CafeNet File Receiver",
                "Application minimized to system tray.",
                QSystemTrayIcon.MessageIcon.Information,
                3000,
            )
        else:
            event.accept()
