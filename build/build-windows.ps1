$ErrorActionPreference = "Stop"
python -m pip install -e ".[dev]"
pyinstaller --noconfirm --windowed --name winbox-cdb-merger --collect-all PySide6 -m winbox_cdb_merger
