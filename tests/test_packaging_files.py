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
        text = script.read_text(encoding="utf-8")
        assert "pyinstaller" in text.lower()
        assert "src/winbox_cdb_merger/__main__.py" in text
        assert " -m winbox_cdb_merger" not in text
        assert "-m winbox_cdb_merger" not in text


def test_github_actions_build_workflow_exists():
    root = Path(__file__).resolve().parents[1]
    workflow = root / ".github" / "workflows" / "build.yml"

    assert workflow.exists()
    text = workflow.read_text(encoding="utf-8")
    assert "windows-latest" in text
    assert "macos-latest" in text
    assert "ubuntu-latest" in text
    assert "actions/upload-artifact@v4" in text
    assert "winbox-cdb-merger-windows.zip" in text
    assert "winbox-cdb-merger-macos.dmg" in text
    assert "winbox-cdb-merger-linux.tar.gz" in text
