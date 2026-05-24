# Winbox CDB Merger Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first working `winbox-cdb-merger` desktop MVP with stable CSV/JSON workflows, duplicate/merge services, path discovery, a PySide6 GUI shell, backups, and cautious Winbox 4 CDB import/roundtrip support.

**Architecture:** Use a `src/` Python package with small modules for models, importers, exporters, services, and GUI. Keep all file-format code behind importer/exporter interfaces so the GUI works with `RouterEntry` objects and service results. Implement behavior test-first with `pytest`; keep PySide6 GUI code thin and test core logic without Qt.

**Tech Stack:** Python 3.11+, PySide6, pytest, pathlib, dataclasses, csv, json, ipaddress, PyInstaller.

---

## File Structure

- Create `pyproject.toml` for package metadata, dependencies, pytest config, and console/gui entry point.
- Create `README.md` with purpose, current CDB caveat, install/run/test commands.
- Create `src/winbox_cdb_merger/__init__.py` for version metadata.
- Create `src/winbox_cdb_merger/main.py` for launching the GUI.
- Create `src/winbox_cdb_merger/models/router_entry.py` for `RouterEntry`, validation helpers, and serialization methods.
- Create `src/winbox_cdb_merger/importers/csv_importer.py` for CSV import and mapping.
- Create `src/winbox_cdb_merger/exporters/csv_exporter.py` for CSV export.
- Create `src/winbox_cdb_merger/exporters/json_exporter.py` for JSON project save/load.
- Create `src/winbox_cdb_merger/importers/winbox_cdb.py` for CDB parsing and record preservation.
- Create `src/winbox_cdb_merger/exporters/winbox_cdb.py` for CDB roundtrip/patch writing and backup creation.
- Create `src/winbox_cdb_merger/services/duplicate_detector.py` for duplicate grouping.
- Create `src/winbox_cdb_merger/services/merge_service.py` for deterministic merge actions.
- Create `src/winbox_cdb_merger/services/path_discovery.py` for cross-platform candidate paths.
- Create `src/winbox_cdb_merger/services/backup_service.py` for timestamped backups.
- Create `src/winbox_cdb_merger/gui/main_window.py` for the PySide6 application shell.
- Create `src/winbox_cdb_merger/gui/table_model.py` for a Qt table model over `RouterEntry` objects.
- Create `src/winbox_cdb_merger/gui/csv_mapping_dialog.py` for mapping CSV columns.
- Create `src/winbox_cdb_merger/gui/duplicate_dialog.py` for duplicate review.
- Create `src/winbox_cdb_merger/gui/export_validation_dialog.py` for export warnings/errors.
- Create `build/build-windows.ps1`, `build/build-macos.sh`, and `build/build-linux.sh` for PyInstaller packaging.
- Create focused tests under `tests/`.

### Task 1: Project Skeleton And RouterEntry Model

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/winbox_cdb_merger/__init__.py`
- Create: `src/winbox_cdb_merger/models/__init__.py`
- Create: `src/winbox_cdb_merger/models/router_entry.py`
- Create: `tests/test_router_entry.py`

- [ ] **Step 1: Write the failing model tests**

```python
# tests/test_router_entry.py
from pathlib import Path

from winbox_cdb_merger.models.router_entry import RouterEntry


def test_router_entry_serializes_to_plain_dict():
    entry = RouterEntry(
        name="Core",
        address="192.168.88.1",
        port=8291,
        username="admin",
        group="Lab",
        comment="main router",
        source_file=Path("/tmp/Addresses.cdb"),
    )

    assert entry.to_dict() == {
        "name": "Core",
        "address": "192.168.88.1",
        "port": 8291,
        "username": "admin",
        "group": "Lab",
        "comment": "main router",
        "source_file": "/tmp/Addresses.cdb",
    }


def test_router_entry_restores_from_plain_dict():
    entry = RouterEntry.from_dict(
        {
            "name": "Core",
            "address": "router.example.test",
            "port": None,
            "username": "mark",
            "group": "WAN",
            "comment": None,
            "source_file": "/tmp/source.csv",
        }
    )

    assert entry.name == "Core"
    assert entry.address == "router.example.test"
    assert entry.source_file == Path("/tmp/source.csv")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_router_entry.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'winbox_cdb_merger'` or missing `RouterEntry`.

- [ ] **Step 3: Write minimal package and model implementation**

```toml
# pyproject.toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "winbox-cdb-merger"
version = "0.1.0"
description = "Desktop tool for importing, merging, cleaning, and exporting MikroTik Winbox address books."
requires-python = ">=3.11"
dependencies = ["PySide6>=6.6"]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pyinstaller>=6.0"]

[project.scripts]
winbox-cdb-merger = "winbox_cdb_merger.main:main"

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

```markdown
# README.md

# winbox-cdb-merger

Cross-platform PySide6 desktop tool for importing, merging, cleaning, and exporting MikroTik Winbox address book data.

The first version supports stable CSV and JSON workflows and cautious Winbox 4 CDB parsing. CDB generation for new records is experimental until the undocumented format is fully verified.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
python -m winbox_cdb_merger
```
```

```python
# src/winbox_cdb_merger/__init__.py
__version__ = "0.1.0"
```

```python
# src/winbox_cdb_merger/models/__init__.py
from winbox_cdb_merger.models.router_entry import RouterEntry

__all__ = ["RouterEntry"]
```

```python
# src/winbox_cdb_merger/models/router_entry.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class RouterEntry:
    name: str
    address: str
    port: int | None = None
    username: str | None = None
    group: str | None = None
    comment: str | None = None
    source_file: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "address": self.address,
            "port": self.port,
            "username": self.username,
            "group": self.group,
            "comment": self.comment,
            "source_file": str(self.source_file) if self.source_file else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RouterEntry":
        source = data.get("source_file")
        return cls(
            name=str(data.get("name") or ""),
            address=str(data.get("address") or ""),
            port=data.get("port"),
            username=data.get("username"),
            group=data.get("group"),
            comment=data.get("comment"),
            source_file=Path(source) if source else None,
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `rtk pytest tests/test_router_entry.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add pyproject.toml README.md src/winbox_cdb_merger tests/test_router_entry.py
rtk git commit -m "feat: add project skeleton and router model"
```

### Task 2: CSV Importer

**Files:**
- Create: `src/winbox_cdb_merger/importers/__init__.py`
- Create: `src/winbox_cdb_merger/importers/csv_importer.py`
- Create: `tests/test_csv_importer.py`

- [ ] **Step 1: Write failing CSV importer tests**

```python
# tests/test_csv_importer.py
from winbox_cdb_merger.importers.csv_importer import CsvImporter


def test_imports_csv_with_explicit_column_mapping(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text(
        "Router,Host,Winbox Port,User,Group,Note\n"
        "Core,192.168.88.1,8291,admin,Lab,main\n",
        encoding="utf-8",
    )

    result = CsvImporter().import_file(
        path,
        {
            "name": "Router",
            "address": "Host",
            "port": "Winbox Port",
            "username": "User",
            "group": "Group",
            "comment": "Note",
        },
    )

    assert result.warnings == []
    assert len(result.entries) == 1
    assert result.entries[0].name == "Core"
    assert result.entries[0].address == "192.168.88.1"
    assert result.entries[0].port == 8291


def test_importer_skips_rows_without_name_and_address_and_warns_about_bad_ports(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text(
        "Name,Address,Port\n"
        ",,\n"
        "Edge,10.0.0.1,not-a-port\n",
        encoding="utf-8",
    )

    result = CsvImporter().import_file(path, {"name": "Name", "address": "Address", "port": "Port"})

    assert len(result.entries) == 1
    assert result.entries[0].port is None
    assert "row 2 skipped" in result.warnings[0].lower()
    assert "invalid port" in result.warnings[1].lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_csv_importer.py -v`

Expected: FAIL with missing `winbox_cdb_merger.importers.csv_importer`.

- [ ] **Step 3: Implement CSV importer**

```python
# src/winbox_cdb_merger/importers/__init__.py
```

```python
# src/winbox_cdb_merger/importers/csv_importer.py
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


@dataclass
class ImportResult:
    entries: list[RouterEntry]
    warnings: list[str]


class CsvImporter:
    def import_file(self, path: Path, mapping: dict[str, str]) -> ImportResult:
        entries: list[RouterEntry] = []
        warnings: list[str] = []

        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for row_number, row in enumerate(reader, start=2):
                name = self._value(row, mapping, "name")
                address = self._value(row, mapping, "address")
                if not name and not address:
                    warnings.append(f"Row {row_number} skipped: missing name and address")
                    continue

                port = self._parse_port(self._value(row, mapping, "port"), row_number, warnings)
                entries.append(
                    RouterEntry(
                        name=name,
                        address=address,
                        port=port,
                        username=self._value(row, mapping, "username") or None,
                        group=self._value(row, mapping, "group") or None,
                        comment=self._value(row, mapping, "comment") or None,
                        source_file=path,
                    )
                )

        return ImportResult(entries=entries, warnings=warnings)

    def headers(self, path: Path) -> list[str]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            return next(reader, [])

    def _value(self, row: dict[str, str], mapping: dict[str, str], field: str) -> str:
        column = mapping.get(field)
        if not column:
            return ""
        return (row.get(column) or "").strip()

    def _parse_port(self, value: str, row_number: int, warnings: list[str]) -> int | None:
        if not value:
            return None
        try:
            return int(value)
        except ValueError:
            warnings.append(f"Row {row_number} invalid port: {value}")
            return None
```

- [ ] **Step 4: Run CSV importer tests**

Run: `rtk pytest tests/test_csv_importer.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add src/winbox_cdb_merger/importers tests/test_csv_importer.py
rtk git commit -m "feat: add csv importer"
```

### Task 3: CSV And JSON Exporters

**Files:**
- Create: `src/winbox_cdb_merger/exporters/__init__.py`
- Create: `src/winbox_cdb_merger/exporters/csv_exporter.py`
- Create: `src/winbox_cdb_merger/exporters/json_exporter.py`
- Create: `tests/test_exporters.py`

- [ ] **Step 1: Write failing exporter tests**

```python
# tests/test_exporters.py
import csv
import json

from winbox_cdb_merger.exporters.csv_exporter import CsvExporter
from winbox_cdb_merger.exporters.json_exporter import JsonProjectExporter
from winbox_cdb_merger.models import RouterEntry


def test_csv_exporter_writes_stable_header_and_rows(tmp_path):
    path = tmp_path / "out.csv"
    CsvExporter().export_file(
        path,
        [RouterEntry(name="Core", address="192.168.88.1", port=8291, username="admin", group="Lab", comment="main")],
    )

    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))

    assert rows == [
        ["name", "address", "port", "username", "group", "comment"],
        ["Core", "192.168.88.1", "8291", "admin", "Lab", "main"],
    ]


def test_json_project_exporter_roundtrips_entries(tmp_path):
    path = tmp_path / "project.json"
    exporter = JsonProjectExporter()
    entries = [RouterEntry(name="Edge", address="edge.example.test", username="mark")]

    exporter.save(path, entries)
    raw = json.loads(path.read_text(encoding="utf-8"))
    loaded = exporter.load(path)

    assert raw["schema_version"] == 1
    assert loaded == entries
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_exporters.py -v`

Expected: FAIL with missing exporter modules.

- [ ] **Step 3: Implement exporters**

```python
# src/winbox_cdb_merger/exporters/__init__.py
```

```python
# src/winbox_cdb_merger/exporters/csv_exporter.py
from __future__ import annotations

import csv
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


class CsvExporter:
    HEADER = ["name", "address", "port", "username", "group", "comment"]

    def export_file(self, path: Path, entries: list[RouterEntry]) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(self.HEADER)
            for entry in entries:
                writer.writerow(
                    [
                        entry.name,
                        entry.address,
                        "" if entry.port is None else str(entry.port),
                        entry.username or "",
                        entry.group or "",
                        entry.comment or "",
                    ]
                )
```

```python
# src/winbox_cdb_merger/exporters/json_exporter.py
from __future__ import annotations

import json
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


class JsonProjectExporter:
    SCHEMA_VERSION = 1

    def save(self, path: Path, entries: list[RouterEntry]) -> None:
        payload = {
            "schema_version": self.SCHEMA_VERSION,
            "entries": [entry.to_dict() for entry in entries],
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self, path: Path) -> list[RouterEntry]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != self.SCHEMA_VERSION:
            raise ValueError(f"Unsupported project schema: {payload.get('schema_version')}")
        return [RouterEntry.from_dict(item) for item in payload.get("entries", [])]
```

- [ ] **Step 4: Run exporter tests**

Run: `rtk pytest tests/test_exporters.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add src/winbox_cdb_merger/exporters tests/test_exporters.py
rtk git commit -m "feat: add csv and json exporters"
```

### Task 4: Duplicate Detection And Merge Service

**Files:**
- Create: `src/winbox_cdb_merger/services/__init__.py`
- Create: `src/winbox_cdb_merger/services/duplicate_detector.py`
- Create: `src/winbox_cdb_merger/services/merge_service.py`
- Create: `tests/test_duplicates_and_merge.py`

- [ ] **Step 1: Write failing duplicate and merge tests**

```python
# tests/test_duplicates_and_merge.py
from winbox_cdb_merger.models import RouterEntry
from winbox_cdb_merger.services.duplicate_detector import DuplicateDetector
from winbox_cdb_merger.services.merge_service import MergeDecision, MergeService


def test_duplicate_detector_groups_by_address_name_and_address_username():
    entries = [
        RouterEntry(name="Core", address="192.168.088.001", username="admin"),
        RouterEntry(name="core", address="192.168.88.1", username="other"),
        RouterEntry(name="Edge", address="router.example.test", username="mark"),
        RouterEntry(name="Edge Copy", address="ROUTER.EXAMPLE.TEST", username="mark"),
    ]

    groups = DuplicateDetector().find_duplicates(entries)
    keys = {group.reason for group in groups}

    assert "address" in keys
    assert "name" in keys
    assert "address_username" in keys


def test_merge_service_reports_conflicts_and_merges_non_empty_fields():
    base = RouterEntry(name="Core", address="192.168.88.1", group=None, comment="old")
    incoming = RouterEntry(name="Core Lab", address="192.168.88.1", group="Lab", comment="new")

    result = MergeService().merge(base, incoming, MergeDecision(prefer="base", overwrite_fields=set()))

    assert result.entry.group == "Lab"
    assert result.entry.comment == "old"
    assert result.conflicts == {"name": ("Core", "Core Lab"), "comment": ("old", "new")}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_duplicates_and_merge.py -v`

Expected: FAIL with missing service modules.

- [ ] **Step 3: Implement duplicate detector and merge service**

```python
# src/winbox_cdb_merger/services/__init__.py
```

```python
# src/winbox_cdb_merger/services/duplicate_detector.py
from __future__ import annotations

from dataclasses import dataclass
from ipaddress import ip_address

from winbox_cdb_merger.models import RouterEntry


@dataclass(frozen=True)
class DuplicateGroup:
    reason: str
    key: str
    entries: list[RouterEntry]


class DuplicateDetector:
    def find_duplicates(self, entries: list[RouterEntry]) -> list[DuplicateGroup]:
        buckets: dict[tuple[str, str], list[RouterEntry]] = {}
        for entry in entries:
            values = {
                "address": self._normalize_host(entry.address),
                "name": self._normalize_text(entry.name),
                "address_username": f"{self._normalize_host(entry.address)}|{self._normalize_text(entry.username or '')}",
            }
            for reason, key in values.items():
                if key.strip("|"):
                    buckets.setdefault((reason, key), []).append(entry)

        return [
            DuplicateGroup(reason=reason, key=key, entries=group)
            for (reason, key), group in buckets.items()
            if len(group) > 1
        ]

    def _normalize_host(self, value: str) -> str:
        stripped = value.strip()
        try:
            return str(ip_address(stripped))
        except ValueError:
            return stripped.lower()

    def _normalize_text(self, value: str) -> str:
        return value.strip().lower()
```

```python
# src/winbox_cdb_merger/services/merge_service.py
from __future__ import annotations

from dataclasses import dataclass, replace

from winbox_cdb_merger.models import RouterEntry


@dataclass(frozen=True)
class MergeDecision:
    prefer: str
    overwrite_fields: set[str]


@dataclass(frozen=True)
class MergeResult:
    entry: RouterEntry
    conflicts: dict[str, tuple[object, object]]


class MergeService:
    FIELDS = ("name", "address", "port", "username", "group", "comment")

    def merge(self, base: RouterEntry, incoming: RouterEntry, decision: MergeDecision) -> MergeResult:
        values = base.to_dict()
        conflicts: dict[str, tuple[object, object]] = {}

        for field in self.FIELDS:
            base_value = getattr(base, field)
            incoming_value = getattr(incoming, field)
            if self._is_empty(base_value) and not self._is_empty(incoming_value):
                values[field] = incoming_value
            elif not self._is_empty(base_value) and not self._is_empty(incoming_value) and base_value != incoming_value:
                conflicts[field] = (base_value, incoming_value)
                if field in decision.overwrite_fields or decision.prefer == "incoming":
                    values[field] = incoming_value

        merged = replace(base, **{field: values[field] for field in self.FIELDS})
        return MergeResult(entry=merged, conflicts=conflicts)

    def _is_empty(self, value: object) -> bool:
        return value is None or value == ""
```

- [ ] **Step 4: Run duplicate and merge tests**

Run: `rtk pytest tests/test_duplicates_and_merge.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add src/winbox_cdb_merger/services tests/test_duplicates_and_merge.py
rtk git commit -m "feat: add duplicate detection and merge service"
```

### Task 5: Path Discovery And Backup Service

**Files:**
- Create: `src/winbox_cdb_merger/services/path_discovery.py`
- Create: `src/winbox_cdb_merger/services/backup_service.py`
- Create: `tests/test_path_and_backup_services.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_path_and_backup_services.py
from pathlib import Path

from winbox_cdb_merger.services.backup_service import BackupService
from winbox_cdb_merger.services.path_discovery import PathDiscovery


def test_path_discovery_uses_environment_and_home_without_hardcoded_user(monkeypatch, tmp_path):
    appdata = tmp_path / "AppData" / "Roaming"
    expected = appdata / "MikroTik" / "Winbox" / "Addresses.cdb"
    expected.parent.mkdir(parents=True)
    expected.write_bytes(b"data")
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")

    result = PathDiscovery().discover()

    assert expected in result.existing
    assert all("<user>" not in str(path) for path in result.candidates)


def test_backup_service_creates_timestamped_backup(tmp_path):
    source = tmp_path / "Addresses.cdb"
    source.write_bytes(b"original")

    backup = BackupService(clock=lambda: "20260524-120000").backup_existing(source)

    assert backup == tmp_path / "Addresses.cdb.20260524-120000.bak"
    assert backup.read_bytes() == b"original"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_path_and_backup_services.py -v`

Expected: FAIL with missing modules.

- [ ] **Step 3: Implement path discovery and backup service**

```python
# src/winbox_cdb_merger/services/path_discovery.py
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DiscoveredPaths:
    existing: list[Path]
    candidates: list[Path]


class PathDiscovery:
    def discover(self) -> DiscoveredPaths:
        candidates = self.candidate_paths()
        existing = [path for path in candidates if path.exists()]
        return DiscoveredPaths(existing=existing, candidates=candidates)

    def candidate_paths(self) -> list[Path]:
        home = Path.home()
        paths: list[Path] = []

        appdata = os.environ.get("APPDATA")
        if appdata:
            paths.append(Path(appdata) / "MikroTik" / "Winbox" / "Addresses.cdb")

        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            paths.append(Path(local_appdata) / "VirtualStore" / "Windows" / "AppData" / "MikroTik" / "Winbox" / "Addresses.cdb")

        paths.extend(
            [
                home / ".local" / "share" / "MikroTik" / "WinBox" / "Addresses.cdb",
                home / ".wine" / "drive_c" / "users" / os.environ.get("USER", "") / "AppData" / "Roaming" / "MikroTik" / "Winbox" / "Addresses.cdb",
                home / "Library" / "Application Support" / "MikroTik" / "WinBox" / "Addresses.cdb",
            ]
        )

        crossover = home / "Library" / "Application Support" / "CrossOver" / "Bottles"
        if crossover.exists():
            paths.extend(crossover.glob("*/drive_c/users/*/AppData/Roaming/MikroTik/Winbox/Addresses.cdb"))

        return list(dict.fromkeys(paths))
```

```python
# src/winbox_cdb_merger/services/backup_service.py
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Callable


class BackupService:
    def __init__(self, clock: Callable[[], str] | None = None) -> None:
        self._clock = clock or (lambda: datetime.now().strftime("%Y%m%d-%H%M%S"))

    def backup_existing(self, path: Path) -> Path | None:
        if not path.exists():
            return None
        backup_path = path.with_name(f"{path.name}.{self._clock()}.bak")
        shutil.copy2(path, backup_path)
        return backup_path
```

- [ ] **Step 4: Run path and backup tests**

Run: `rtk pytest tests/test_path_and_backup_services.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add src/winbox_cdb_merger/services/path_discovery.py src/winbox_cdb_merger/services/backup_service.py tests/test_path_and_backup_services.py
rtk git commit -m "feat: add path discovery and backups"
```

### Task 6: Winbox CDB Reader And Roundtrip Writer

**Files:**
- Create: `src/winbox_cdb_merger/importers/winbox_cdb.py`
- Create: `src/winbox_cdb_merger/exporters/winbox_cdb.py`
- Create: `tests/test_winbox_cdb.py`

- [ ] **Step 1: Write failing CDB tests using sanitized synthetic records**

```python
# tests/test_winbox_cdb.py
import struct

import pytest

from winbox_cdb_merger.exporters.winbox_cdb import WinboxCdbWriter
from winbox_cdb_merger.importers.winbox_cdb import UnsupportedCdbError, WinboxCdbReader


MAGIC = bytes.fromhex("0df01dc0")


def record(*fields: tuple[int, str]) -> bytes:
    body = bytearray(b"M2")
    body.extend(b"\x05\x00\x00\x01\x07\x00\x00\x01\x09\x00\x00\x08\xff\xff\xff\xff")
    for field_id, value in fields:
        encoded = value.encode("utf-8")
        body.extend(field_id.to_bytes(2, "little"))
        body.append(len(encoded))
        body.extend(encoded)
    return struct.pack("<I", len(body)) + bytes(body)


def test_reader_rejects_unknown_magic(tmp_path):
    path = tmp_path / "bad.cdb"
    path.write_bytes(b"bad")

    with pytest.raises(UnsupportedCdbError):
        WinboxCdbReader().read(path)


def test_reader_extracts_sanitized_router_fields(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record(
            (0x0001, "192.168.88.1"),
            (0x0002, "admin"),
            (0x0003, "safe-password-placeholder"),
            (0x0004, "Core"),
            (0x0006, "<own>"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert len(result.entries) == 1
    assert result.entries[0].address == "192.168.88.1"
    assert result.entries[0].username == "admin"
    assert result.entries[0].name == "Core"
    assert result.records[0].raw.startswith(b"M2")


def test_writer_roundtrips_unmodified_file_byte_for_byte(tmp_path):
    path = tmp_path / "Addresses.cdb"
    original = MAGIC + record((0x0001, "router.example.test"), (0x0002, "mark"), (0x0004, "Edge"))
    path.write_bytes(original)
    parsed = WinboxCdbReader().read(path)
    out = tmp_path / "out.cdb"

    WinboxCdbWriter().write_roundtrip(out, parsed)

    assert out.read_bytes() == original
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_winbox_cdb.py -v`

Expected: FAIL with missing CDB modules.

- [ ] **Step 3: Implement conservative CDB reader and roundtrip writer**

```python
# src/winbox_cdb_merger/importers/winbox_cdb.py
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


MAGIC = bytes.fromhex("0df01dc0")


class UnsupportedCdbError(ValueError):
    pass


@dataclass(frozen=True)
class CdbRecord:
    raw: bytes
    fields: dict[int, str]


@dataclass(frozen=True)
class CdbReadResult:
    source: Path
    entries: list[RouterEntry]
    records: list[CdbRecord]
    warnings: list[str]


class WinboxCdbReader:
    FIELD_ADDRESS = 0x0001
    FIELD_USERNAME = 0x0002
    FIELD_PASSWORD = 0x0003
    FIELD_NAME = 0x0004
    FIELD_GROUP = 0x0006

    def read(self, path: Path) -> CdbReadResult:
        data = path.read_bytes()
        if not data.startswith(MAGIC):
            raise UnsupportedCdbError("Unsupported Winbox CDB magic header")

        offset = len(MAGIC)
        records: list[CdbRecord] = []
        entries: list[RouterEntry] = []
        warnings: list[str] = []

        while offset < len(data):
            if offset + 4 > len(data):
                warnings.append(f"Trailing bytes at offset {offset}")
                break
            size = struct.unpack_from("<I", data, offset)[0]
            offset += 4
            raw = data[offset : offset + size]
            offset += size
            fields = self._parse_fields(raw)
            records.append(CdbRecord(raw=raw, fields=fields))
            entry = RouterEntry(
                name=fields.get(self.FIELD_NAME, ""),
                address=fields.get(self.FIELD_ADDRESS, ""),
                username=fields.get(self.FIELD_USERNAME),
                group=fields.get(self.FIELD_GROUP),
                source_file=path,
            )
            if entry.name or entry.address:
                entries.append(entry)

        return CdbReadResult(source=path, entries=entries, records=records, warnings=warnings)

    def _parse_fields(self, raw: bytes) -> dict[int, str]:
        fields: dict[int, str] = {}
        index = 2 if raw.startswith(b"M2") else 0
        while index + 3 <= len(raw):
            field_id = int.from_bytes(raw[index : index + 2], "little")
            length = raw[index + 2]
            start = index + 3
            end = start + length
            if end > len(raw):
                index += 1
                continue
            value_bytes = raw[start:end]
            if value_bytes and all(32 <= byte <= 126 for byte in value_bytes):
                fields[field_id] = value_bytes.decode("utf-8", errors="replace")
                index = end
            else:
                index += 1
        return fields
```

```python
# src/winbox_cdb_merger/exporters/winbox_cdb.py
from __future__ import annotations

import struct
from pathlib import Path

from winbox_cdb_merger.importers.winbox_cdb import MAGIC, CdbReadResult


class ExperimentalCdbWriteError(RuntimeError):
    pass


class WinboxCdbWriter:
    def write_roundtrip(self, path: Path, parsed: CdbReadResult) -> None:
        payload = bytearray(MAGIC)
        for record in parsed.records:
            payload.extend(struct.pack("<I", len(record.raw)))
            payload.extend(record.raw)
        path.write_bytes(bytes(payload))

    def write_entries(self, path: Path, parsed: CdbReadResult) -> None:
        raise ExperimentalCdbWriteError("Creating new Winbox CDB records is experimental and disabled in v1.")
```

- [ ] **Step 4: Run CDB tests**

Run: `rtk pytest tests/test_winbox_cdb.py -v`

Expected: PASS.

- [ ] **Step 5: Add local integration test for real CDB without exposing secrets**

Append this to `tests/test_winbox_cdb.py`:

```python
def test_real_ix_pctest_cdb_imports_without_printing_secrets():
    real_file = Path("/Users/mark/Downloads/ix-pctest.cdb")
    if not real_file.exists():
        pytest.skip("local real CDB sample is not present")

    result = WinboxCdbReader().read(real_file)

    assert len(result.records) > 0
    assert len(result.entries) > 0
    assert all(entry.source_file == real_file for entry in result.entries)
```

Also add `from pathlib import Path` at the top of `tests/test_winbox_cdb.py`.

- [ ] **Step 6: Run CDB tests again**

Run: `rtk pytest tests/test_winbox_cdb.py -v`

Expected: PASS locally when `/Users/mark/Downloads/ix-pctest.cdb` exists, otherwise SKIP for the integration test.

- [ ] **Step 7: Commit**

```bash
rtk git add src/winbox_cdb_merger/importers/winbox_cdb.py src/winbox_cdb_merger/exporters/winbox_cdb.py tests/test_winbox_cdb.py
rtk git commit -m "feat: add cautious winbox cdb reader"
```

### Task 7: GUI Shell And Table Model

**Files:**
- Create: `src/winbox_cdb_merger/gui/__init__.py`
- Create: `src/winbox_cdb_merger/gui/table_model.py`
- Create: `src/winbox_cdb_merger/gui/main_window.py`
- Create: `src/winbox_cdb_merger/main.py`
- Create: `tests/test_table_model.py`

- [ ] **Step 1: Write failing table model test**

```python
# tests/test_table_model.py
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt

from winbox_cdb_merger.gui.table_model import RouterTableModel
from winbox_cdb_merger.models import RouterEntry


def test_table_model_exposes_router_entries(qtbot):
    model = RouterTableModel([RouterEntry(name="Core", address="192.168.88.1", username="admin")])

    assert model.rowCount() == 1
    assert model.columnCount() == 6
    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Core"
    assert model.data(model.index(0, 1), Qt.ItemDataRole.DisplayRole) == "192.168.88.1"
```

Add `pytest-qt>=4.4` to `pyproject.toml` dev dependencies.

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_table_model.py -v`

Expected: FAIL with missing GUI table model or missing `pytest-qt` until dev dependency is installed.

- [ ] **Step 3: Implement table model and main window**

```python
# src/winbox_cdb_merger/gui/__init__.py
```

```python
# src/winbox_cdb_merger/gui/table_model.py
from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from winbox_cdb_merger.models import RouterEntry


class RouterTableModel(QAbstractTableModel):
    HEADERS = ["Name", "Address", "Port", "Username", "Group", "Comment"]

    def __init__(self, entries: list[RouterEntry] | None = None) -> None:
        super().__init__()
        self.entries = entries or []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.entries)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            return None
        entry = self.entries[index.row()]
        values = [entry.name, entry.address, entry.port or "", entry.username or "", entry.group or "", entry.comment or ""]
        return values[index.column()]

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return None
```

```python
# src/winbox_cdb_merger/gui/main_window.py
from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QTableView, QToolBar

from winbox_cdb_merger.gui.table_model import RouterTableModel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Winbox CDB Merger")
        self.resize(1100, 720)
        self.table_model = RouterTableModel()
        self.table = QTableView()
        self.table.setModel(self.table_model)
        self.setCentralWidget(self.table)

        toolbar = QToolBar("Main")
        self.addToolBar(toolbar)
        for label in ["Import CSV", "Import CDB", "Add", "Delete", "Duplicates", "Save JSON", "Load JSON", "Export CSV", "Export CDB"]:
            toolbar.addAction(label)
```

```python
# src/winbox_cdb_merger/main.py
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from winbox_cdb_merger.gui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run table model test**

Run: `rtk pytest tests/test_table_model.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add pyproject.toml src/winbox_cdb_merger/gui src/winbox_cdb_merger/main.py tests/test_table_model.py
rtk git commit -m "feat: add pyside gui shell"
```

### Task 8: GUI Dialog Stubs And Workflow Wiring

**Files:**
- Create: `src/winbox_cdb_merger/gui/csv_mapping_dialog.py`
- Create: `src/winbox_cdb_merger/gui/duplicate_dialog.py`
- Create: `src/winbox_cdb_merger/gui/export_validation_dialog.py`
- Modify: `src/winbox_cdb_merger/gui/main_window.py`
- Create: `tests/test_gui_dialogs.py`

- [ ] **Step 1: Write failing GUI dialog tests**

```python
# tests/test_gui_dialogs.py
import pytest

pytest.importorskip("PySide6")

from winbox_cdb_merger.gui.csv_mapping_dialog import CsvMappingDialog
from winbox_cdb_merger.gui.export_validation_dialog import ExportValidationDialog


def test_csv_mapping_dialog_defaults_matching_headers(qtbot):
    dialog = CsvMappingDialog(["Name", "Address", "Port", "Username", "Group", "Comment"])

    assert dialog.mapping()["name"] == "Name"
    assert dialog.mapping()["address"] == "Address"
    assert dialog.mapping()["port"] == "Port"


def test_export_validation_dialog_keeps_messages(qtbot):
    dialog = ExportValidationDialog(errors=["missing address"], warnings=["cdb export experimental"])

    assert dialog.errors == ["missing address"]
    assert dialog.warnings == ["cdb export experimental"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_gui_dialogs.py -v`

Expected: FAIL with missing dialog modules.

- [ ] **Step 3: Implement lightweight dialogs**

```python
# src/winbox_cdb_merger/gui/csv_mapping_dialog.py
from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout


class CsvMappingDialog(QDialog):
    FIELDS = ["name", "address", "port", "username", "group", "comment"]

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

    def mapping(self) -> dict[str, str]:
        return {field: combo.currentText() for field, combo in self._combos.items() if combo.currentText()}
```

```python
# src/winbox_cdb_merger/gui/duplicate_dialog.py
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
```

```python
# src/winbox_cdb_merger/gui/export_validation_dialog.py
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
```

- [ ] **Step 4: Run GUI dialog tests**

Run: `rtk pytest tests/test_gui_dialogs.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add src/winbox_cdb_merger/gui tests/test_gui_dialogs.py
rtk git commit -m "feat: add gui workflow dialogs"
```

### Task 9: Packaging Scripts

**Files:**
- Create: `build/build-windows.ps1`
- Create: `build/build-macos.sh`
- Create: `build/build-linux.sh`
- Create: `packaging/windows/.gitkeep`
- Create: `packaging/macos/.gitkeep`
- Create: `packaging/linux/.gitkeep`
- Create: `tests/test_packaging_files.py`

- [ ] **Step 1: Write failing packaging file tests**

```python
# tests/test_packaging_files.py
from pathlib import Path


def test_packaging_scripts_exist_and_use_pyinstaller():
    root = Path(__file__).resolve().parents[1]
    scripts = [
        root / "build" / "build-windows.ps1",
        root / "build" / "build-macos.sh",
        root / "build" / "build-linux.sh",
    ]

    for script in scripts:
        assert script.exists()
        assert "pyinstaller" in script.read_text(encoding="utf-8").lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `rtk pytest tests/test_packaging_files.py -v`

Expected: FAIL because build scripts do not exist.

- [ ] **Step 3: Add packaging scripts**

```powershell
# build/build-windows.ps1
$ErrorActionPreference = "Stop"
python -m pip install -e ".[dev]"
pyinstaller --noconfirm --windowed --name winbox-cdb-merger --collect-all PySide6 -m winbox_cdb_merger
```

```bash
# build/build-macos.sh
#!/usr/bin/env bash
set -euo pipefail
python -m pip install -e ".[dev]"
pyinstaller --noconfirm --windowed --name winbox-cdb-merger --collect-all PySide6 -m winbox_cdb_merger
```

```bash
# build/build-linux.sh
#!/usr/bin/env bash
set -euo pipefail
python -m pip install -e ".[dev]"
pyinstaller --noconfirm --windowed --name winbox-cdb-merger --collect-all PySide6 -m winbox_cdb_merger
```

- [ ] **Step 4: Run packaging file tests**

Run: `rtk pytest tests/test_packaging_files.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add build packaging tests/test_packaging_files.py
rtk git commit -m "build: add pyinstaller packaging scripts"
```

### Task 10: Full Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run the complete test suite**

Run: `rtk pytest -q`

Expected: all tests PASS, with the real CDB integration test PASS locally or SKIP when `/Users/mark/Downloads/ix-pctest.cdb` is missing.

- [ ] **Step 2: Verify module launch path**

Run: `rtk python -c "import winbox_cdb_merger; print(winbox_cdb_merger.__version__)"`

Expected: prints `0.1.0`.

- [ ] **Step 3: Update README with implemented status**

Append this section:

```markdown
## Current Status

- CSV import/export: implemented
- JSON project save/load: implemented
- Duplicate detection and merge services: implemented
- Winbox 4 CDB import: implemented conservatively
- Winbox 4 CDB roundtrip writer: implemented for unchanged supported files
- New CDB record generation: experimental and disabled by default
- PySide6 GUI shell: implemented
- PyInstaller build scripts: present
```

- [ ] **Step 4: Commit final README update**

```bash
rtk git add README.md
rtk git commit -m "docs: document implementation status"
```

- [ ] **Step 5: Report completion**

Summarize:

- Test command and result.
- Whether the real local CDB integration test passed or skipped.
- Which features are stable.
- Which CDB export behavior remains experimental.

## Plan Self-Review

- Spec coverage: The tasks cover project skeleton, data model, CSV import/export, JSON project format, duplicate detection, merge behavior, path discovery, backups, CDB parse/roundtrip, GUI shell/dialogs, build scripts, README, and verification.
- Placeholder scan: No `TBD`, `TODO`, `implement later`, or unspecified "add tests" steps remain.
- Type consistency: `RouterEntry`, `ImportResult`, `CdbReadResult`, `DuplicateGroup`, `MergeDecision`, and `MergeResult` names are introduced before use and used consistently.
