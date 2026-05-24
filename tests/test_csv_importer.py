from winbox_cdb_merger.importers.csv_importer import CsvImporter


def test_imports_csv_with_explicit_column_mapping(tmp_path):
    path = tmp_path / "routers.csv"
    path.write_text(
        "Router,Host,Winbox Port,User,Group,Note\n"
        "Core,192.168.88.1,8291,admin,Lab,main\n",
        encoding="utf-8",
    )

    result = CsvImporter().import_file(
        path,
        {
            "name": "Router",
            "address": "Host",
            "port": "Winbox Port",
            "username": "User",
            "group": "Group",
            "comment": "Note",
        },
    )

    assert result.warnings == []
    assert len(result.entries) == 1
    assert result.entries[0].name == "Core"
    assert result.entries[0].address == "192.168.88.1"
    assert result.entries[0].port == 8291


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
