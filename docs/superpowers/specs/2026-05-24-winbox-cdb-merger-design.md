# Winbox CDB Merger Design

## Goal

Build `winbox-cdb-merger`, a cross-platform Python 3.11+ desktop application for importing, merging, cleaning, editing, and exporting MikroTik Winbox address book data on Windows, macOS, and Linux.

The first release targets a useful, testable MVP with stable CSV and JSON workflows, a PySide6 table-based GUI, duplicate detection and merge support, automatic backups, and real Winbox 4 CDB import/roundtrip support validated against `/Users/mark/Downloads/ix-pctest.cdb`.

## Scope

Version 1 includes:

- Import multiple Winbox `Addresses.cdb` files.
- Import CSV files with flexible column mapping.
- Display all router entries in a single editable table.
- Add, edit, and delete router entries.
- Search and filter by name, address, group, username, and comment.
- Detect duplicates by address/hostname, name, and address plus username.
- Resolve duplicates by keeping, merging, overwriting, or ignoring.
- Save and load an internal JSON project file.
- Export CSV.
- Export Winbox-compatible CDB where safe, with CDB record creation clearly marked experimental.
- Back up existing destination files before overwriting them.
- Discover likely Winbox address book paths without hardcoded user-specific locations.
- Provide unit tests for CSV import/export, JSON import/export, duplicate detection, merge behavior, path discovery, and CDB parsing/roundtrip behavior.

Version 1 does not promise a fully reverse-engineered CDB writer for arbitrary new record creation. The writer must preserve byte-identical roundtrip behavior for known Winbox 4 CDB records before it is allowed to write CDB output.

## Context And CDB Findings

The provided real file `/Users/mark/Downloads/ix-pctest.cdb` is a small Winbox 4-style CDB file. Initial inspection shows:

- Magic header: `0D F0 1D C0`.
- Records with little-endian size prefixes.
- Record bodies beginning with `M2`.
- Recognizable string fields for router names, addresses, usernames, groups, comments, and credentials.

The file contains sensitive saved login data. The implementation must avoid copying real secrets into tests, fixtures, logs, screenshots, README examples, or generated documentation. Tests may reference the local file path only when explicitly marked as integration tests, or may use sanitized synthetic fixtures.

Open-source research found an MIT-licensed reference project, `dko-strd/winbox4-cdb-editor`, and a MikroTik forum announcement describing its reverse-engineered Winbox 4 CDB parser. The implementation may use the documented structure as a reference, while keeping the project API independent:

- `file := MAGIC record*`
- `record := size:u32_le body[size]`
- `body := "M2" kind_header field*`
- Known string fields include address, login, password, comment/display label, group, and RoMON agent.

## Architecture

The application uses a `src/` layout and separates GUI, models, importers, exporters, and services:

```text
src/winbox_cdb_merger/
  main.py
  gui/
  models/
  importers/
  exporters/
  services/
  utils/
tests/
build/
packaging/
```

The GUI depends on application services and model classes, not on file-format internals. Importers return `RouterEntry` values plus metadata. Exporters receive validated `RouterEntry` values and write to user-selected destinations. Duplicate detection and merge behavior live in services that are independently tested without Qt.

## Data Model

Primary router data is represented by:

```python
from dataclasses import dataclass
from pathlib import Path

@dataclass
class RouterEntry:
    name: str
    address: str
    port: int | None = None
    username: str | None = None
    group: str | None = None
    comment: str | None = None
    source_file: Path | None = None
```

The internal application may keep additional non-exported metadata separately, such as source format, row state, duplicate cluster ID, CDB raw record data, or validation messages. Sensitive fields, if parsed from CDB, must be represented separately from normal display fields and masked by default in the GUI.

## Importers

### CSV Import

`CsvImporter` reads CSV files using `pathlib.Path`, Python's standard `csv` module, and configurable column mappings. It supports these target fields:

- `name`
- `address`
- `port`
- `username`
- `group`
- `comment`

The GUI presents detected headers and lets users map CSV columns to supported fields. Required output validation requires at least an address or name; rows missing both are skipped with an import warning. Ports are parsed as integers when present and reported as row-level warnings when invalid.

### Winbox CDB Import

`WinboxCdbReader` parses Winbox 4-style files with the known magic header and `M2` record structure. It must:

- Reject files with unknown magic as unsupported.
- Preserve raw record bytes for roundtrip writing.
- Extract best-effort router fields from known string field IDs.
- Return warnings for records with unknown fields rather than failing the whole import.
- Provide a roundtrip serializer that reproduces unchanged supported files byte-for-byte.

The sample file `/Users/mark/Downloads/ix-pctest.cdb` is used during local verification only. Any committed fixture must be sanitized.

## Exporters

### CSV Export

`CsvExporter` writes stable UTF-8 CSV with a predictable header:

```text
name,address,port,username,group,comment
```

It must not include masked or sensitive CDB-only credential values unless they are explicitly represented by non-secret `RouterEntry` fields.

### JSON Project Export

`JsonProjectExporter` stores project data for roundtrip editing. The JSON file contains a schema version, project metadata, and router entries. It is the reliable interchange format for all application data not safely representable in CSV.

### Winbox CDB Export

`WinboxCdbWriter` supports two levels:

1. Safe roundtrip and patch mode for records imported from supported CDB files.
2. Experimental generation or cloning for new records, gated behind a clear warning in the GUI.

Before overwriting an existing file, the exporter creates a timestamped backup next to the destination. After writing a CDB file, the application re-parses the output. If verification fails, the write is reported as failed and the backup remains available.

## Duplicate And Merge Services

`DuplicateDetector` groups entries by:

- normalized address or hostname
- normalized name
- normalized address plus normalized username

Normalization trims whitespace and lowercases hostnames, usernames, and names for comparison. IPv4 and IPv6 addresses are normalized with `ipaddress` where possible; values that are not valid IP addresses are treated as hostnames.

`MergeService` supports explicit actions:

- keep selected entry
- merge non-empty fields into a chosen base entry
- overwrite selected fields from another entry
- ignore a duplicate group for the current session

Merge behavior must be deterministic. Conflicts are returned to the GUI as field-level choices rather than silently choosing one value.

## GUI Design

The PySide6 GUI starts directly in the work surface, not a landing page. The main window contains:

- Toolbar actions for import, add, delete, duplicate review, save project, load project, export CSV, and export CDB.
- A searchable/filterable table of router entries.
- A side panel or filter row for source file, group, duplicate state, and text search.
- A duplicate review dialog showing conflicting entries side by side.
- A CSV column mapping dialog.
- An export validation dialog that lists blocking errors and warnings.

Password or secret-like values parsed from CDB are masked by default and not copied into normal table cells. The application may later add an explicit reveal action, but the first release does not need it.

Undo and redo use Qt's undo stack for add, edit, delete, and merge operations. File import/export operations are not undoable, but imported entries can be removed as a normal edit operation.

## Path Discovery

`path_discovery.py` searches likely locations using environment variables and home-relative paths, never hardcoded user names:

- Windows: `%APPDATA%/MikroTik/Winbox/Addresses.cdb`
- Windows VirtualStore fallback: `%LOCALAPPDATA%/VirtualStore/Windows/AppData/MikroTik/Winbox/Addresses.cdb`
- Linux native Winbox 4: `~/.local/share/MikroTik/WinBox/Addresses.cdb`
- Linux Wine: `~/.wine/drive_c/users/<user>/AppData/Roaming/MikroTik/Winbox/Addresses.cdb`
- macOS native or Wine-style support paths under `~/Library/Application Support/MikroTik/WinBox/`
- macOS CrossOver bottle paths under `~/Library/Application Support/CrossOver/Bottles/*/drive_c/users/*/AppData/Roaming/MikroTik/Winbox/Addresses.cdb`

The service returns discovered existing paths plus candidate paths for manual selection.

## Packaging

The repository includes PyInstaller-based build scripts:

- `build/build-windows.ps1`
- `build/build-macos.sh`
- `build/build-linux.sh`

Briefcase can be evaluated later, but PyInstaller is the first implementation target because it is direct for a PySide6 desktop MVP.

## Testing

Automated tests use `pytest`.

Unit tests cover:

- CSV import with explicit mapping.
- CSV import with invalid ports and skipped rows.
- CSV export header and row serialization.
- JSON project save/load.
- Duplicate grouping rules.
- Merge conflict behavior.
- Path discovery with patched environment/home paths.
- CDB parser rejection of unknown magic.
- CDB parser extraction from a sanitized fixture.
- CDB byte-identical roundtrip for supported records.

Integration tests may read `/Users/mark/Downloads/ix-pctest.cdb` only when the file exists locally and the test is explicitly skipped otherwise. These tests must assert structure and counts without printing sensitive values.

## Risks

The primary technical risk is the undocumented CDB format. The mitigation is strict encapsulation, byte-identical roundtrip tests, conservative writer behavior, backup creation, and clear UI labeling for experimental CDB generation.

The primary product risk is overbuilding before the CDB behavior is trustworthy. The mitigation is to make CSV and JSON workflows fully reliable and treat CDB writing as layered capability rather than the only useful output.

## Acceptance Criteria

The first implementation is acceptable when:

- `pytest` passes.
- The app launches with `python -m winbox_cdb_merger`.
- A CSV can be imported, edited, deduplicated, saved to JSON, reloaded, and exported to CSV.
- The real CDB file can be imported locally without exposing secrets in logs.
- The CDB reader can roundtrip a supported fixture byte-for-byte.
- Existing export destinations are backed up before overwrite.
- Build scripts exist for Windows, macOS, and Linux packaging.
