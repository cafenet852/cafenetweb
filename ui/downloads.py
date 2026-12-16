"""Recent Downloads tab: sortable table of downloaded files."""

from __future__ import annotations

from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QMenu,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)


class DownloadsTab(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.model = QStandardItemModel(0, 6)
        self.model.setHorizontalHeaderLabels(
            ["Customer", "Phone", "File", "Size", "Time", "Status"]
        )
        self.proxy = QSortFilterProxyModel()
        self.proxy.setSourceModel(self.model)
        self.proxy.setSortCaseSensitivity(Qt.CaseInsensitive)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._open_context_menu)
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        self.btn_retry = QPushButton("Retry Failed")
        self.btn_retry.clicked.connect(self._retry_failed)
        btn_layout.addWidget(self.btn_retry)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def refresh(self) -> None:
        """Placeholder: populated by the app layer from local DB."""
        self.model.removeRows(0, self.model.rowCount())

    def add_row(self, customer: str, phone: str, file_name: str,
                size: str, time_str: str, status: str) -> None:
        row = [
            QStandardItem(customer), QStandardItem(phone),
            QStandardItem(file_name), QStandardItem(size),
            QStandardItem(time_str), QStandardItem(status),
        ]
        for item in row:
            item.setEditable(False)
        self.model.appendRow(row)

    def _open_context_menu(self, position) -> None:
        index = self.table.indexAt(position)
        if not index.isValid():
            return
        menu = QMenu(self)
        menu.addAction("Retry Failed", self._retry_failed)
        menu.addAction("Open File", self._open_file)
        menu.addAction("Open Folder", self._open_folder)
        menu.exec_(self.table.viewport().mapToGlobal(position))

    def _retry_failed(self) -> None:
        pass

    def _open_file(self) -> None:
        pass

    def _open_folder(self) -> None:
        pass
