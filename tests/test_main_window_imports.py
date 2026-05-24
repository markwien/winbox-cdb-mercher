import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QDialog

from winbox_cdb_merger.gui import main_window
from winbox_cdb_merger.gui.main_window import MainWindow
from winbox_cdb_merger.models import RouterEntry


def test_import_csv_action_loads_entries(monkeypatch, tmp_path, qtbot):
    csv_path = tmp_path / "routers.csv"
    csv_path.write_text("Name,Address\nCore,192.168.88.1\n", encoding="utf-8")

    class FakeMappingDialog:
        def __init__(self, headers):
            self.headers = headers

        def exec(self):
            return QDialog.DialogCode.Accepted

        def mapping(self):
            return {"name": "Name", "address": "Address"}

    monkeypatch.setattr(
        main_window.QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(csv_path), "CSV files (*.csv)"),
    )
    monkeypatch.setattr(main_window, "CsvMappingDialog", FakeMappingDialog)

    window = MainWindow()
    qtbot.addWidget(window)

    window.import_csv()

    assert window.table_model.rowCount() == 1
    assert window.table_model.entries[0].name == "Core"
    assert window.table_model.entries[0].address == "192.168.88.1"


def test_import_cdb_action_loads_entries(monkeypatch, tmp_path, qtbot):
    cdb_path = tmp_path / "Addresses.cdb"
    cdb_path.write_bytes(b"placeholder")

    class FakeCdbReader:
        def read(self, path):
            assert path == cdb_path
            return type(
                "Result",
                (),
                {
                    "entries": [
                        RouterEntry(name="Edge", address="router.example.test")
                    ],
                    "warnings": [],
                },
            )()

    monkeypatch.setattr(
        main_window.QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(cdb_path), "CDB files (*.cdb)"),
    )
    monkeypatch.setattr(main_window, "WinboxCdbReader", FakeCdbReader)

    window = MainWindow()
    qtbot.addWidget(window)

    window.import_cdb()

    assert window.table_model.rowCount() == 1
    assert window.table_model.entries[0].name == "Edge"
    assert window.table_model.entries[0].address == "router.example.test"


def test_toolbar_import_actions_trigger_import_methods(monkeypatch, qtbot):
    calls = []

    monkeypatch.setattr(MainWindow, "import_csv", lambda self: calls.append("csv"))
    monkeypatch.setattr(MainWindow, "import_cdb", lambda self: calls.append("cdb"))

    window = MainWindow()
    qtbot.addWidget(window)

    window.actions["Import CSV"].trigger()
    window.actions["Import CDB"].trigger()

    assert calls == ["csv", "cdb"]
