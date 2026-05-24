from pathlib import Path

from winbox_cdb_merger.services.backup_service import BackupService
from winbox_cdb_merger.services.path_discovery import PathDiscovery


def test_path_discovery_uses_environment_and_home_without_hardcoded_user(monkeypatch, tmp_path):
    appdata = tmp_path / "AppData" / "Roaming"
    expected = appdata / "MikroTik" / "Winbox" / "Addresses.cdb"
    expected.parent.mkdir(parents=True)
    expected.write_bytes(b"data")
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")

    result = PathDiscovery().discover()

    assert expected in result.existing
    assert all("<user>" not in str(path) for path in result.candidates)


def test_path_discovery_uses_home_directory_name_for_wine_user(monkeypatch, tmp_path):
    home = tmp_path / "homeuser"
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.setenv("USER", "wronguser")

    expected = (
        home
        / ".wine"
        / "drive_c"
        / "users"
        / "homeuser"
        / "AppData"
        / "Roaming"
        / "MikroTik"
        / "Winbox"
        / "Addresses.cdb"
    )

    assert expected in PathDiscovery().candidate_paths()


def test_backup_service_creates_timestamped_backup(tmp_path):
    source = tmp_path / "Addresses.cdb"
    source.write_bytes(b"original")

    backup = BackupService(clock=lambda: "20260524-120000").backup_existing(source)

    assert backup == tmp_path / "Addresses.cdb.20260524-120000.bak"
    assert backup.read_bytes() == b"original"
