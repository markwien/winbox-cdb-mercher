from winbox_cdb_merger.importers.csv_importer import CsvImporter


def test_imports_csv_with_explicit_column_mapping(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text(
        "Router,Host,Winbox Port,User,Password,Group,Note\n"
        "Core,192.168.88.1,8291,admin,safe-password-placeholder,Lab,main\n",
        encoding="utf-8",
    )

    result = CsvImporter().import_file(
        path,
        {
            "name": "Router",
            "address": "Host",
            "port": "Winbox Port",
            "username": "User",
            "password": "Password",
            "group": "Group",
            "comment": "Note",
        },
    )

    assert result.warnings == []
    assert len(result.entries) == 1
    assert result.entries[0].name == "Core"
    assert result.entries[0].address == "192.168.88.1"
    assert result.entries[0].port == 8291
    assert result.entries[0].username == "admin"
    assert result.entries[0].password == "safe-password-placeholder"
    assert result.entries[0].group == "Lab"
    assert result.entries[0].comment is None
    assert result.entries[0].source_file == path


def test_importer_maps_csv_comment_to_winbox_comment_when_name_is_not_mapped(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text(
        "Comment,Address\n"
        "Core,192.168.88.1\n",
        encoding="utf-8",
    )

    result = CsvImporter().import_file(path, {"comment": "Comment", "address": "Address"})

    assert result.warnings == []
    assert result.entries[0].name == "Core"
    assert result.entries[0].comment is None


def test_headers_returns_first_row_and_strips_utf8_bom(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text("\ufeffRouter,Host,Winbox Port\nCore,192.168.88.1,8291\n", encoding="utf-8")

    assert CsvImporter().headers(path) == ["Router", "Host", "Winbox Port"]


def test_import_returns_warning_without_processing_rows_when_mapped_column_is_missing(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text("Router,IP\nCore,192.168.88.1\n", encoding="utf-8")

    result = CsvImporter().import_file(path, {"name": "Router", "address": "Host"})

    assert result.entries == []
    assert result.warnings == ["Mapped column not found: Host"]


def test_importer_skips_rows_without_name_and_address_and_warns_about_bad_ports(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text(
        "Name,Address,Port\n"
        ",,\n"
        "Edge,10.0.0.1,not-a-port\n",
        encoding="utf-8",
    )

    result = CsvImporter().import_file(path, {"name": "Name", "address": "Address", "port": "Port"})

    assert len(result.entries) == 1
    assert result.entries[0].port is None
    assert "row 2 skipped" in result.warnings[0].lower()
    assert "invalid port" in result.warnings[1].lower()
