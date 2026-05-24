import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QDialogButtonBox

from winbox_cdb_merger.gui.csv_mapping_dialog import CsvMappingDialog
from winbox_cdb_merger.gui.export_validation_dialog import ExportValidationDialog
from winbox_cdb_merger.gui.router_entry_dialog import RouterEntryDialog


def test_csv_mapping_dialog_defaults_matching_headers(qtbot):
    dialog = CsvMappingDialog(
        ["Name", "Address", "Port", "Username", "Password", "Group", "Comment"]
    )

    assert dialog.mapping()["name"] == "Comment"
    assert dialog.mapping()["address"] == "Address"
    assert dialog.mapping()["port"] == "Port"
    assert dialog.mapping()["password"] == "Password"
    assert "comment" not in dialog.mapping()


def test_csv_mapping_dialog_has_import_and_cancel_buttons(qtbot):
    dialog = CsvMappingDialog(["name", "address"])
    qtbot.addWidget(dialog)

    buttons = dialog.findChild(QDialogButtonBox)

    assert buttons is not None
    assert buttons.button(QDialogButtonBox.StandardButton.Ok).text() == "Import"
    assert buttons.button(QDialogButtonBox.StandardButton.Cancel) is not None


def test_export_validation_dialog_keeps_messages(qtbot):
    dialog = ExportValidationDialog(errors=["missing address"], warnings=["cdb export experimental"])

    assert dialog.errors == ["missing address"]
    assert dialog.warnings == ["cdb export experimental"]
    assert dialog.message_label.text() == "1 errors, 1 warnings"


def test_router_entry_dialog_builds_entry(qtbot):
    dialog = RouterEntryDialog()
    qtbot.addWidget(dialog)
    dialog.name_input.setText("Core")
    dialog.address_input.setText("192.168.88.1")
    dialog.port_input.setText("8291")
    dialog.username_input.setText("admin")
    dialog.password_input.setText("safe-password-placeholder")
    dialog.group_input.setText("Lab")
    dialog.comment_input.setText("main")

    entry = dialog.entry()

    assert entry.name == "Core"
    assert entry.address == "192.168.88.1"
    assert entry.port == 8291
    assert entry.username == "admin"
    assert entry.password == "safe-password-placeholder"
    assert entry.group == "Lab"
    assert entry.comment == "main"
