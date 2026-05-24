import pytest

pytest.importorskip("PySide6")

from winbox_cdb_merger.gui.csv_mapping_dialog import CsvMappingDialog
from winbox_cdb_merger.gui.export_validation_dialog import ExportValidationDialog


def test_csv_mapping_dialog_defaults_matching_headers(qtbot):
    dialog = CsvMappingDialog(
        ["Name", "Address", "Port", "Username", "Password", "Group", "Comment"]
    )

    assert dialog.mapping()["name"] == "Name"
    assert dialog.mapping()["address"] == "Address"
    assert dialog.mapping()["port"] == "Port"
    assert dialog.mapping()["password"] == "Password"


def test_export_validation_dialog_keeps_messages(qtbot):
    dialog = ExportValidationDialog(errors=["missing address"], warnings=["cdb export experimental"])

    assert dialog.errors == ["missing address"]
    assert dialog.warnings == ["cdb export experimental"]
    assert dialog.message_label.text() == "1 errors, 1 warnings"
