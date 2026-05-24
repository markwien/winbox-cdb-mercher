from __future__ import annotations

from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout


class ExportValidationDialog(QDialog):
    def __init__(self, errors: list[str], warnings: list[str]) -> None:
        super().__init__()
        self.errors = errors
        self.warnings = warnings
        self.setWindowTitle("Export Validation")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"{len(errors)} errors, {len(warnings)} warnings"))
