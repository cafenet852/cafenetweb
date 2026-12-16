"""Logs tab: view, filter, search, and export log entries."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from utils.logging_config import logger


class LogsTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.log_file = Path("logs/cafenet.log")
        self._build_ui()
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self.refresh)
        self._refresh_timer.start(2000)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search logs…")
        self.search.textChanged.connect(self.refresh)
        self.chk_autoscroll = QCheckBox("Auto-scroll")
        self.chk_autoscroll.setChecked(True)
        btn_export = QPushButton("Export…")
        btn_export.clicked.connect(self._export)
        btn_clear = QPushButton("Clear View")
        btn_clear.clicked.connect(self._clear_view)
        toolbar.addWidget(self.search)
        toolbar.addWidget(self.chk_autoscroll)
        toolbar.addStretch()
        toolbar.addWidget(btn_export)
        toolbar.addWidget(btn_clear)
        layout.addLayout(toolbar)

        self.edit = QPlainTextEdit()
        self.edit.setReadOnly(True)
        self.edit.setStyleSheet("font-family: Consolas, 'Courier New', monospace; font-size: 12px;")
        layout.addWidget(self.edit)

    def refresh(self) -> None:
        if not self.log_file.exists():
            self.edit.setPlainText("No log file found.")
            return
        try:
            text = self.log_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            self.edit.setPlainText("Unable to read log file.")
            return
        query = self.search.text().lower()
        if query:
            lines = [ln for ln in text.splitlines() if query in ln.lower()]
            text = "\n".join(lines[-200:]) if lines else "No matches."
        self.edit.setPlainText(text)
        if self.chk_autoscroll.isChecked():
            self.edit.moveCursor(self.edit.textCursor().End)

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export logs", "cafenet_export.log", "Text (*.log)")
        if path and self.log_file.exists():
            try:
                Path(path).write_bytes(self.log_file.read_bytes())
            except OSError as exc:
                logger.warning("Failed to export logs: %s", exc)

    def _clear_view(self) -> None:
        self.edit.clear()
