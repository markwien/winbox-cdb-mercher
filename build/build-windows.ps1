$ErrorActionPreference = "Stop"
$PythonBin = if ($env:PYTHON) { $env:PYTHON } else { "python" }
& $PythonBin -m pip install -e ".[dev]"
& $PythonBin -m PyInstaller --noconfirm packaging/pyinstaller/winbox-cdb-merger.spec
