# winbox-cdb-merger

Cross-platform desktop tool for importing, merging, converting, and exporting MikroTik Winbox address book files.

The app can read Winbox `Addresses.cdb` files, import router lists from CSV, save/load a JSON project, and export the current table back to a Winbox-compatible CDB file.

## Features

- Import Winbox CDB address books
- Import CSV router lists with flexible column mapping
- Save and load JSON project files
- Export the current table as CSV
- Export the current table as Winbox CDB
- Merge multiple imported CDB/CSV/JSON sources by importing them into one table
- Preserve Winbox passwords when present in the source file
- Preserve real Winbox groups such as `MNM`
- Hide Winbox internal default group `<own>` in the UI and CSV
- Automatically back up existing files before overwriting an export target

## Current GUI

Toolbar order:

1. Import CDB
2. Import CSV
3. Load JSON
4. Save JSON
5. Export CSV
6. Export CDB

The first table column is `Comment`. In Winbox this is the visible router label/name. There is no separate Winbox name field in the exported CDB.

## Supported Data Columns

The internal router table supports:

- `comment`: Winbox visible label, stored internally as `RouterEntry.name`
- `address`: IP address, MAC address, hostname, or DNS name
- `port`: optional Winbox port
- `username`
- `password`
- `group`

CSV export uses this header:

```csv
comment,address,port,username,password,group
```

When importing CSV, map your visible Winbox router label to `Comment`.

## Installation For Development

Requires Python 3.11 or newer.

```bash
python3.11 -m pip install -e ".[dev]"
```

## Start The App

From the project root:

```bash
PYTHONPATH=src python3.11 -m winbox_cdb_merger
```

Or, after editable install:

```bash
winbox-cdb-merger
```

Do not use `QT_QPA_PLATFORM=offscreen` for normal GUI use. That setting is only for automated tests.

## Typical Workflows

### Merge Multiple Winbox CDB Files

1. Click `Import CDB`.
2. Select the first `Addresses.cdb`.
3. Repeat `Import CDB` for additional files.
4. Check the table.
5. Click `Export CDB`.
6. Save the merged file.

### Convert CSV To Winbox CDB

1. Click `Import CSV`.
2. Select your CSV file.
3. Map CSV columns to the app fields.
4. Make sure the visible router label is mapped to `Comment`.
5. Click `Export CDB`.

### Use JSON As Project Format

1. Import CDB and/or CSV files.
2. Click `Save JSON` to store the current project.
3. Later, click `Load JSON`.
4. Export to CSV or CDB when needed.

## CDB Format Notes

Winbox CDB is not officially documented. This project currently writes Winbox-style `M2` records using typed string fields, including the fields Winbox expects for display names and default ownership metadata.

Known field handling:

- `0x0001`: address
- `0x0002`: username
- `0x0003`: password
- `0x0004`: visible Winbox comment/name
- `0x0006`: internal group/default owner, usually `<own>`
- `0x0008`: real visible group, for example `MNM`
- `0x0009`: Winbox list/display name

The exported CDB has been verified to import successfully into Winbox during development.

## Tests

Run:

```bash
QT_QPA_PLATFORM=offscreen python3.11 -m pytest -q
```

The current suite covers:

- CSV import/export
- JSON project save/load
- CDB parsing
- CDB generation
- Winbox typed field encoding
- GUI import/export actions
- Table model behavior
- Backup handling

## Build Scripts

Build helper scripts are present in `build/`:

- `build/build-linux.sh`
- `build/build-macos.sh`
- `build/build-windows.ps1`

They use PyInstaller for portable desktop builds.

The scripts use `packaging/pyinstaller/winbox-cdb-merger.spec` instead of `--collect-all PySide6`. The spec excludes large unused Qt modules such as WebEngine, QML/Quick, Multimedia, Charts, Bluetooth, PDF, 3D, and similar optional components. This keeps the portable artifacts noticeably smaller while preserving the Qt Widgets UI used by the app.

## GitHub Actions Builds

The workflow `.github/workflows/build.yml` builds portable artifacts for all supported desktop platforms.

It runs on:

- manual `workflow_dispatch`
- pushes to `develop`
- tags matching `v*`

Produced artifacts:

- Windows: `winbox-cdb-merger-windows.zip`
- macOS: `winbox-cdb-merger-macos.dmg`
- Linux: `winbox-cdb-merger-linux.tar.gz`

For versioned releases, push a tag such as `v0.1.0`. The workflow uploads all three platform artifacts to a GitHub Release.
