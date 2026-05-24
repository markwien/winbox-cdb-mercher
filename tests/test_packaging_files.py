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
