from __future__ import annotations

from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout

from winbox_cdb_merger.services.duplicate_detector import DuplicateGroup


class DuplicateDialog(QDialog):
    def __init__(self, groups: list[DuplicateGroup]) -> None:
        super().__init__()
        self.groups = groups
        self.setWindowTitle("Review Duplicates")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"{len(groups)} duplicate groups found"))
