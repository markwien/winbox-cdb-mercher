# winbox-cdb-merger

Cross-platform PySide6 desktop tool for importing, merging, cleaning, and exporting MikroTik Winbox address book data.

The first version supports stable CSV and JSON workflows and cautious Winbox 4 CDB parsing. CDB generation for new records is experimental until the undocumented format is fully verified.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
python -m winbox_cdb_merger
```
