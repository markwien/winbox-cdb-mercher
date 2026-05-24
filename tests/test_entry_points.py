import os
import subprocess
import sys

from winbox_cdb_merger.main import main


def test_main_returns_success(capsys):
    assert main() == 0

    captured = capsys.readouterr()
    assert "Winbox CDB Merger" in captured.out


def test_package_can_run_as_module():
    env = {**os.environ, "PYTHONPATH": "src"}
    result = subprocess.run(
        [sys.executable, "-m", "winbox_cdb_merger"],
        capture_output=True,
        check=False,
        env=env,
        text=True,
    )

    assert result.returncode == 0
    assert "Winbox CDB Merger" in result.stdout
