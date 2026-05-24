# winbox-cdb-merger

Cross-platform PySide6 desktop tool for importing, merging, cleaning, and exporting MikroTik Winbox address book data.

The first version supports stable CSV and JSON workflows and cautious Winbox 4 CDB parsing. CDB generation for new records is experimental until the undocumented format is fully verified.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
python -m winbox_cdb_merger
```

## Current Status

- CSV import/export: implemented
- JSON project save/load: implemented
- Duplicate detection and merge services: implemented
- Winbox 4 CDB import: implemented conservatively
- Winbox 4 CDB roundtrip writer: implemented for unchanged supported files
- New CDB record generation: experimental and disabled by default
- PySide6 GUI shell: implemented
- PyInstaller build scripts: present
