from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from winbox_cdb_merger.models import RouterEntry


class RouterTableModel(QAbstractTableModel):
    HEADERS = ["Name", "Address", "Port", "Username", "Password", "Group", "Comment"]

    def __init__(self, entries: list[RouterEntry] | None = None) -> None:
        super().__init__()
        self.entries = entries or []

    def append_entries(self, entries: list[RouterEntry]) -> None:
        if not entries:
            return
        first = len(self.entries)
        last = first + len(entries) - 1
        self.beginInsertRows(QModelIndex(), first, last)
        self.entries.extend(entries)
        self.endInsertRows()

    def set_entries(self, entries: list[RouterEntry]) -> None:
        self.beginResetModel()
        self.entries = list(entries)
        self.endResetModel()

    def remove_rows(self, rows: list[int]) -> None:
        for row in sorted(set(rows), reverse=True):
            if not 0 <= row < len(self.entries):
                continue
            self.beginRemoveRows(QModelIndex(), row, row)
            del self.entries[row]
            self.endRemoveRows()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.entries)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.HEADERS)

    def data(
        self,
        index: QModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        if not index.isValid() or role not in (
            Qt.ItemDataRole.DisplayRole,
            Qt.ItemDataRole.EditRole,
        ):
            return None

        row = index.row()
        column = index.column()
        if not (0 <= row < len(self.entries)) or not (0 <= column < len(self.HEADERS)):
            return None

        entry = self.entries[row]
        values = [
            entry.name,
            entry.address,
            entry.port or "",
            entry.username or "",
            entry.password or "",
            entry.group or "",
            entry.comment or "",
        ]
        return values[column]

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(self.HEADERS)
        ):
            return self.HEADERS[section]
        return None
