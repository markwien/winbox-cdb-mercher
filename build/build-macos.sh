#!/usr/bin/env bash
set -euo pipefail
PYTHON_BIN="${PYTHON:-python3.11}"
"${PYTHON_BIN}" -m pip install -e ".[dev]"
"${PYTHON_BIN}" -m PyInstaller --noconfirm packaging/pyinstaller/winbox-cdb-merger.spec
