import csv
import json

from winbox_cdb_merger.exporters.csv_exporter import CsvExporter
from winbox_cdb_merger.exporters.json_exporter import JsonProjectExporter
from winbox_cdb_merger.models import RouterEntry


def test_csv_exporter_writes_stable_header_and_rows(tmp_path):
    path = tmp_path / "out.csv"
    CsvExporter().export_file(
        path,
        [
            RouterEntry(
                name="Core",
                address="192.168.88.1",
                port=8291,
                username="admin",
                password="safe-password-placeholder",
                group="Lab",
                comment="main",
            )
        ],
    )

    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))

    assert rows == [
        ["name", "address", "port", "username", "password", "group", "comment"],
        [
            "Core",
            "192.168.88.1",
            "8291",
            "admin",
            "safe-password-placeholder",
            "Lab",
            "main",
        ],
    ]


def test_json_project_exporter_roundtrips_entries(tmp_path):
    path = tmp_path / "project.json"
    exporter = JsonProjectExporter()
    entries = [
        RouterEntry(
            name="Edge",
            address="edge.example.test",
            username="mark",
            password="safe-password-placeholder",
        )
    ]

    exporter.save(path, entries)
    raw = json.loads(path.read_text(encoding="utf-8"))
    loaded = exporter.load(path)

    assert raw["schema_version"] == 1
    assert loaded == entries
