import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QDialog

from winbox_cdb_merger.gui import main_window
from winbox_cdb_merger.gui.main_window import MainWindow
from winbox_cdb_merger.importers.winbox_cdb import CdbReadResult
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


def test_add_action_appends_entry(monkeypatch, qtbot):
    class FakeEntryDialog:
        def __init__(self, parent=None):
            self.parent = parent

        def exec(self):
            return QDialog.DialogCode.Accepted

        def entry(self):
            return RouterEntry(name="Added", address="10.0.0.1", username="admin")

    monkeypatch.setattr(main_window, "RouterEntryDialog", FakeEntryDialog)

    window = MainWindow()
    qtbot.addWidget(window)

    window.add_entry()

    assert window.table_model.rowCount() == 1
    assert window.table_model.entries[0].name == "Added"


def test_delete_action_removes_selected_entry(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.table_model.append_entries(
        [
            RouterEntry(name="Keep", address="10.0.0.1"),
            RouterEntry(name="Delete", address="10.0.0.2"),
        ]
    )
    window.table.selectRow(1)

    window.delete_selected()

    assert [entry.name for entry in window.table_model.entries] == ["Keep"]


def test_save_and_load_json_actions(monkeypatch, tmp_path, qtbot):
    project_path = tmp_path / "project.json"
    window = MainWindow()
    qtbot.addWidget(window)
    window.table_model.append_entries(
        [RouterEntry(name="Saved", address="router.example.test", password="secret")]
    )

    monkeypatch.setattr(
        main_window.QFileDialog,
        "getSaveFileName",
        lambda *args, **kwargs: (str(project_path), "JSON files (*.json)"),
    )
    window.save_json()

    window.table_model.set_entries([])
    monkeypatch.setattr(
        main_window.QFileDialog,
        "getOpenFileName",
        lambda *args, **kwargs: (str(project_path), "JSON files (*.json)"),
    )
    window.load_json()

    assert window.table_model.rowCount() == 1
    assert window.table_model.entries[0].name == "Saved"
    assert window.table_model.entries[0].password == "secret"


def test_export_csv_action_writes_file(monkeypatch, tmp_path, qtbot):
    csv_path = tmp_path / "routers.csv"
    window = MainWindow()
    qtbot.addWidget(window)
    window.table_model.append_entries(
        [RouterEntry(name="Exported", address="10.0.0.1", password="secret")]
    )
    monkeypatch.setattr(
        main_window.QFileDialog,
        "getSaveFileName",
        lambda *args, **kwargs: (str(csv_path), "CSV files (*.csv)"),
    )

    window.export_csv()

    assert "Exported,10.0.0.1,,,secret,," in csv_path.read_text(encoding="utf-8")


def test_duplicates_action_opens_duplicate_dialog(monkeypatch, qtbot):
    captured = {}

    class FakeDuplicateDialog:
        def __init__(self, groups):
            captured["groups"] = groups

        def exec(self):
            captured["exec_called"] = True

    monkeypatch.setattr(main_window, "DuplicateDialog", FakeDuplicateDialog)
    window = MainWindow()
    qtbot.addWidget(window)
    window.table_model.append_entries(
        [
            RouterEntry(name="Core", address="10.0.0.1"),
            RouterEntry(name="Core Copy", address="10.0.0.1"),
        ]
    )

    window.review_duplicates()

    assert captured["exec_called"] is True
    assert captured["groups"]


def test_export_cdb_action_merges_all_imported_cdb_results(monkeypatch, tmp_path, qtbot):
    out_path = tmp_path / "Addresses.cdb"
    first = CdbReadResult(
        source=tmp_path / "first.cdb",
        entries=[RouterEntry(name="Core", address="10.0.0.1")],
        records=[],
        warnings=[],
    )
    second = CdbReadResult(
        source=tmp_path / "second.cdb",
        entries=[RouterEntry(name="Edge", address="10.0.0.2")],
        records=[],
        warnings=[],
    )
    captured = {}

    class FakeWriter:
        def write_merged_roundtrip(self, path, parsed_results):
            captured["path"] = path
            captured["parsed"] = parsed_results

    monkeypatch.setattr(main_window, "WinboxCdbWriter", FakeWriter)
    monkeypatch.setattr(
        main_window.QFileDialog,
        "getSaveFileName",
        lambda *args, **kwargs: (str(out_path), "CDB files (*.cdb)"),
    )
    window = MainWindow()
    qtbot.addWidget(window)
    window._cdb_results = [first, second]

    window.export_cdb()

    assert captured == {"path": out_path, "parsed": [first, second]}
