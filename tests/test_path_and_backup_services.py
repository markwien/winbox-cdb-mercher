import getpass
from collections import Counter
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


def test_path_discovery_includes_localappdata_virtualstore_candidate(monkeypatch, tmp_path):
    local_appdata = tmp_path / "neutral-local-appdata"
    monkeypatch.setenv("LOCALAPPDATA", str(local_appdata))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "neutral-home")

    expected = (
        local_appdata
        / "VirtualStore"
        / "Windows"
        / "AppData"
        / "MikroTik"
        / "Winbox"
        / "Addresses.cdb"
    )

    assert expected in PathDiscovery().candidate_paths()


def test_path_discovery_includes_linux_native_candidate(monkeypatch, tmp_path):
    home = tmp_path / "neutral-home"
    monkeypatch.setattr(Path, "home", lambda: home)

    expected = home / ".local" / "share" / "MikroTik" / "WinBox" / "Addresses.cdb"

    assert expected in PathDiscovery().candidate_paths()


def test_path_discovery_includes_macos_native_candidate(monkeypatch, tmp_path):
    home = tmp_path / "neutral-home"
    monkeypatch.setattr(Path, "home", lambda: home)

    expected = (
        home
        / "Library"
        / "Application Support"
        / "MikroTik"
        / "WinBox"
        / "Addresses.cdb"
    )

    assert expected in PathDiscovery().candidate_paths()


def test_path_discovery_expands_crossover_bottle_candidates(monkeypatch, tmp_path):
    home = tmp_path / "neutral-home"
    monkeypatch.setattr(Path, "home", lambda: home)
    expected = (
        home
        / "Library"
        / "Application Support"
        / "CrossOver"
        / "Bottles"
        / "Router Tools"
        / "drive_c"
        / "users"
        / "crossover-user"
        / "AppData"
        / "Roaming"
        / "MikroTik"
        / "Winbox"
        / "Addresses.cdb"
    )
    expected.parent.mkdir(parents=True)
    expected.write_bytes(b"data")

    assert expected in PathDiscovery().candidate_paths()


def test_path_discovery_dedupes_candidates(monkeypatch, tmp_path):
    local_appdata = tmp_path / "neutral-local-appdata"
    appdata = local_appdata / "VirtualStore" / "Windows" / "AppData"
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(local_appdata))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "neutral-home")

    candidates = PathDiscovery().candidate_paths()
    expected = appdata / "MikroTik" / "Winbox" / "Addresses.cdb"

    assert expected in candidates
    assert Counter(candidates)[expected] == 1


def test_path_discovery_does_not_emit_known_hardcoded_users(monkeypatch, tmp_path):
    home = tmp_path / "neutral-home"
    appdata = tmp_path / "neutral-appdata"
    local_appdata = tmp_path / "neutral-local-appdata"
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(local_appdata))
    monkeypatch.setenv("USER", "neutral-user")
    monkeypatch.setattr(getpass, "getuser", lambda: "neutral-getpass-user")

    forbidden_parts = {"mark", "admin", "<user>"}

    for candidate in PathDiscovery().candidate_paths():
        assert forbidden_parts.isdisjoint(candidate.parts)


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


def test_path_discovery_uses_home_directory_name_when_user_is_missing(monkeypatch, tmp_path):
    home = tmp_path / "homeuser"
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.delenv("USER", raising=False)
    monkeypatch.setattr(getpass, "getuser", lambda: "")

    candidates = PathDiscovery().candidate_paths()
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

    assert expected in candidates
    assert all(
        not any(parts[index : index + 2] == ("users", "AppData") for index in range(len(parts)))
        for parts in (path.parts for path in candidates)
    )


def test_backup_service_creates_timestamped_backup(tmp_path):
    source = tmp_path / "Addresses.cdb"
    source.write_bytes(b"original")

    backup = BackupService(clock=lambda: "20260524-120000").backup_existing(source)

    assert backup == tmp_path / "Addresses.cdb.20260524-120000.bak"
    assert backup.read_bytes() == b"original"


def test_backup_service_avoids_same_second_name_collisions(tmp_path):
    source = tmp_path / "Addresses.cdb"
    service = BackupService(clock=lambda: "20260524-120000")

    source.write_bytes(b"first")
    first_backup = service.backup_existing(source)
    source.write_bytes(b"second")
    second_backup = service.backup_existing(source)

    assert first_backup == tmp_path / "Addresses.cdb.20260524-120000.bak"
    assert second_backup == tmp_path / "Addresses.cdb.20260524-120000.1.bak"
    assert first_backup.read_bytes() == b"first"
    assert second_backup.read_bytes() == b"second"


def test_backup_service_returns_none_for_missing_path(tmp_path):
    missing = tmp_path / "Addresses.cdb"

    assert BackupService(clock=lambda: "20260524-120000").backup_existing(missing) is None
    assert list(tmp_path.iterdir()) == []
