from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout


class CsvMappingDialog(QDialog):
    FIELDS = ["name", "address", "port", "username", "password", "group", "comment"]

    def __init__(self, headers: list[str]) -> None:
        super().__init__()
        self.setWindowTitle("Map CSV Columns")
        self._combos: dict[str, QComboBox] = {}
        layout = QFormLayout(self)
        options = [""] + headers
        lower_headers = {header.lower(): header for header in headers}
        for field in self.FIELDS:
            combo = QComboBox()
            combo.addItems(options)
            default = lower_headers.get(field)
            if default:
                combo.setCurrentText(default)
            self._combos[field] = combo
            layout.addRow(field.title(), combo)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Import")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def mapping(self) -> dict[str, str]:
        return {
            field: combo.currentText()
            for field, combo in self._combos.items()
            if combo.currentText()
        }
