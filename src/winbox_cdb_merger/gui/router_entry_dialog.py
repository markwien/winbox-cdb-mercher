from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit

from winbox_cdb_merger.models import RouterEntry


class RouterEntryDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Router")
        self.name_input = QLineEdit()
        self.address_input = QLineEdit()
        self.port_input = QLineEdit()
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.group_input = QLineEdit()
        self.comment_input = QLineEdit()

        layout = QFormLayout(self)
        layout.addRow("Name", self.name_input)
        layout.addRow("Address", self.address_input)
        layout.addRow("Port", self.port_input)
        layout.addRow("Username", self.username_input)
        layout.addRow("Password", self.password_input)
        layout.addRow("Group", self.group_input)
        layout.addRow("Comment", self.comment_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def entry(self) -> RouterEntry:
        port_text = self.port_input.text().strip()
        port = int(port_text) if port_text else None
        return RouterEntry(
            name=self.name_input.text().strip(),
            address=self.address_input.text().strip(),
            port=port,
            username=self.username_input.text().strip() or None,
            password=self.password_input.text().strip() or None,
            group=self.group_input.text().strip() or None,
            comment=self.comment_input.text().strip() or None,
        )
