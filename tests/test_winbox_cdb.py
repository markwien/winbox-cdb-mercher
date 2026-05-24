from pathlib import Path
import struct

import pytest

from winbox_cdb_merger.exporters.winbox_cdb import WinboxCdbWriter
from winbox_cdb_merger.importers.winbox_cdb import UnsupportedCdbError, WinboxCdbReader
from winbox_cdb_merger.models import RouterEntry
from winbox_cdb_merger.services.backup_service import BackupService


MAGIC = bytes.fromhex("0df01dc0")


def record(*fields: tuple[int, str]) -> bytes:
    body = bytearray(b"M2")
    body.extend(b"\x05\x00\x00\x01\x07\x00\x00\x01\x09\x00\x00\x08\xff\xff\xff\xff")
    for field_id, value in fields:
        encoded = value.encode("utf-8")
        body.extend(field_id.to_bytes(2, "little"))
        body.append(len(encoded))
        body.extend(encoded)
    return struct.pack("<I", len(body)) + bytes(body)


def raw_record(body: bytes) -> bytes:
    return struct.pack("<I", len(body)) + body


def typed_record(*fields: tuple[int, str]) -> bytes:
    body = bytearray(b"M2")
    body.extend(b"\x05\x00\x00\x01\x07\x00\x00\x01\x09\x00\x00\x08\xff\xff\xff\xff")
    for field_id, value in fields:
        encoded = value.encode("utf-8")
        body.extend(field_id.to_bytes(2, "little"))
        body.extend(b"\x00!")
        body.append(len(encoded))
        body.extend(encoded)
    return struct.pack("<I", len(body)) + bytes(body)


def fe_typed_record(*fields: tuple[int, str]) -> bytes:
    body = bytearray(b"M2")
    body.extend(b"\x05\x00\x00\x01\x07\x00\x00\x01\x09\x00\x00\x08\xff\xff\xff\xff")
    for field_id, value in fields:
        encoded = value.encode("utf-8")
        body.extend(field_id.to_bytes(2, "little"))
        body.extend(b"\xfe!")
        body.append(len(encoded))
        body.extend(encoded)
    return struct.pack("<I", len(body)) + bytes(body)


def test_reader_rejects_unknown_magic(tmp_path):
    path = tmp_path / "bad.cdb"
    path.write_bytes(b"bad")

    with pytest.raises(UnsupportedCdbError):
        WinboxCdbReader().read(path)


def test_reader_extracts_sanitized_router_fields(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record(
            (0x0001, "192.168.88.1"),
            (0x0002, "admin"),
            (0x0003, "safe-password-placeholder"),
            (0x0004, "Core"),
            (0x0006, "<own>"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert len(result.entries) == 1
    assert result.entries[0].address == "192.168.88.1"
    assert result.entries[0].username == "admin"
    assert result.entries[0].password == "safe-password-placeholder"
    assert result.entries[0].name == "Core"
    assert result.records[0].raw.startswith(b"M2")


def test_record_repr_does_not_expose_raw_field_values(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record(
            (0x0001, "router.example.test"),
            (0x0003, "safe-password-placeholder"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert "router.example.test" not in repr(result.records[0])
    assert "safe-password-placeholder" not in repr(result.records[0])


def test_reader_extracts_typed_string_router_fields(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + typed_record(
            (0x0001, "router.example.test"),
            (0x0002, "mark"),
            (0x0003, "safe-password-placeholder"),
            (0x0004, "Edge"),
            (0x0006, "<own>"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert len(result.entries) == 1
    assert result.entries[0].address == "router.example.test"
    assert result.entries[0].username == "mark"
    assert result.entries[0].password == "safe-password-placeholder"
    assert result.entries[0].name == "Edge"
    assert result.entries[0].group is None


def test_reader_extracts_fe_typed_string_fields_without_marker_warning(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + fe_typed_record(
            (0x0001, "router.example.test"),
            (0x0002, "mark"),
            (0x0004, "Edge"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert len(result.entries) == 1
    assert result.entries[0].address == "router.example.test"
    assert result.entries[0].username == "mark"
    assert result.entries[0].name == "Edge"
    assert all("0x21fe" not in warning for warning in result.warnings)


def test_reader_prefers_display_group_field_over_internal_group(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record(
            (0x0001, "192.168.1.111"),
            (0x0004, "OFFICE SWITCH IX"),
            (0x0006, "<own>"),
            (0x0008, "MNM"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert result.entries[0].group == "MNM"
    assert all("0x0008" not in warning for warning in result.warnings)


def test_reader_treats_winbox_list_name_field_as_known(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record(
            (0x0009, "DSL FTTH Agregator"),
            (0x0004, "DSL FTTH Agregator"),
            (0x0001, "92.61.60.13"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert result.entries[0].name == "DSL FTTH Agregator"
    assert all("0x0009" not in warning for warning in result.warnings)


def test_reader_treats_own_internal_group_as_empty(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record(
            (0x0001, "192.168.88.1"),
            (0x0004, "MARK-AC2"),
            (0x0006, "<own>"),
        )
    )

    result = WinboxCdbReader().read(path)

    assert result.entries[0].group is None


def test_writer_roundtrips_unmodified_file_byte_for_byte(tmp_path):
    path = tmp_path / "Addresses.cdb"
    original = MAGIC + record((0x0001, "router.example.test"), (0x0002, "mark"), (0x0004, "Edge"))
    path.write_bytes(original)
    parsed = WinboxCdbReader().read(path)
    out = tmp_path / "out.cdb"

    WinboxCdbWriter().write_roundtrip(out, parsed)

    assert out.read_bytes() == original


def test_writer_backs_up_existing_destination_before_roundtrip_write(tmp_path):
    source = tmp_path / "Addresses.cdb"
    original = MAGIC + record((0x0001, "router.example.test"), (0x0004, "Edge"))
    source.write_bytes(original)
    parsed = WinboxCdbReader().read(source)
    out = tmp_path / "out.cdb"
    out.write_bytes(b"previous")

    backup = WinboxCdbWriter(
        backup_service=BackupService(clock=lambda: "20260524-120000")
    ).write_roundtrip(out, parsed)

    assert backup == tmp_path / "out.cdb.20260524-120000.bak"
    assert backup.read_bytes() == b"previous"
    assert out.read_bytes() == original


def test_writer_output_reparses_and_roundtrips_safely(tmp_path):
    source = tmp_path / "Addresses.cdb"
    original = MAGIC + record((0x0001, "router.example.test"), (0x0004, "Edge")) + b"xy"
    source.write_bytes(original)
    parsed = WinboxCdbReader().read(source)
    out = tmp_path / "out.cdb"
    second_out = tmp_path / "second.cdb"

    WinboxCdbWriter().write_roundtrip(out, parsed)
    reparsed = WinboxCdbReader().read(out)
    WinboxCdbWriter().write_roundtrip(second_out, reparsed)

    assert out.read_bytes() == original
    assert second_out.read_bytes() == original


def test_writer_merges_records_from_multiple_cdb_imports(tmp_path):
    first = tmp_path / "first.cdb"
    second = tmp_path / "second.cdb"
    first.write_bytes(MAGIC + record((0x0001, "10.0.0.1"), (0x0004, "First")))
    second.write_bytes(MAGIC + record((0x0001, "10.0.0.2"), (0x0004, "Second")))
    out = tmp_path / "merged.cdb"

    WinboxCdbWriter().write_merged_roundtrip(
        out,
        [WinboxCdbReader().read(first), WinboxCdbReader().read(second)],
    )

    merged = WinboxCdbReader().read(out)
    assert [entry.name for entry in merged.entries] == ["First", "Second"]
    assert [entry.address for entry in merged.entries] == ["10.0.0.1", "10.0.0.2"]


def test_writer_creates_cdb_from_router_entries(tmp_path):
    out = tmp_path / "created.cdb"
    entries = [
        RouterEntry(
            name="CSV Router",
            address="192.168.88.1",
            username="admin",
            password="safe-password-placeholder",
            group="Lab",
            comment="legacy note",
        ),
        RouterEntry(name="JSON Router", address="router.example.test"),
    ]

    WinboxCdbWriter().write_entries(out, entries)

    parsed = WinboxCdbReader().read(out)
    assert [entry.comment for entry in parsed.entries] == [None, None]
    assert [
        (
            entry.name,
            entry.address,
            entry.username,
            entry.password,
            entry.group,
        )
        for entry in parsed.entries
    ] == [
        (
            "CSV Router",
            "192.168.88.1",
            "admin",
            "safe-password-placeholder",
            "Lab",
        ),
        ("JSON Router", "router.example.test", None, None, None),
    ]


def test_writer_uses_winbox_typed_string_encoding_for_created_entries(tmp_path):
    out = tmp_path / "created.cdb"

    WinboxCdbWriter().write_entries(
        out,
        [
            RouterEntry(
                name="CSV Router",
                address="192.168.88.1",
                username="admin",
                password="safe-password-placeholder",
                group="Lab",
            )
        ],
    )

    raw = WinboxCdbReader().read(out).records[0].raw
    assert b"\x01\x00\x00\x21\x0c192.168.88.1" in raw
    assert b"\x02\x00\x00\x21\x05admin" in raw
    assert b"\x03\x00\x00\x21\x19safe-password-placeholder" in raw
    assert b"\x04\x00\x00\x21\x0aCSV Router" in raw
    assert b"\x09\x00\x00\x21\x0aCSV Router" in raw
    assert b"\x08\x00\x00\x21\x03Lab" in raw
    assert b"\x06\x00\x00\x21\x05<own>" in raw
    assert b"\x01\x00\x0c192.168.88.1" not in raw


def test_writer_backs_up_existing_destination_before_entry_write(tmp_path):
    out = tmp_path / "Addresses.cdb"
    out.write_bytes(b"previous")

    backup = WinboxCdbWriter(
        backup_service=BackupService(clock=lambda: "20260524-130000")
    ).write_entries(out, [RouterEntry(name="Core", address="10.0.0.1")])

    assert backup == tmp_path / "Addresses.cdb.20260524-130000.bak"
    assert backup.read_bytes() == b"previous"
    assert WinboxCdbReader().read(out).entries[0].address == "10.0.0.1"


def test_reader_warns_for_non_m2_records(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(MAGIC + raw_record(b"ZZ\x01\x00\x04test"))

    result = WinboxCdbReader().read(path)

    assert result.records[0].raw.startswith(b"ZZ")
    assert result.warnings == ["Unsupported CDB record at offset 4: expected M2 marker"]


def test_reader_preserves_non_m2_records_without_router_entries(tmp_path):
    path = tmp_path / "Addresses.cdb"
    body = b"ZZ" + b"\x01\x00\x08" + b"10.0.0.1" + b"\x04\x00\x04" + b"Edge"
    original = MAGIC + raw_record(body)
    path.write_bytes(original)
    out = tmp_path / "out.cdb"

    result = WinboxCdbReader().read(path)
    WinboxCdbWriter().write_roundtrip(out, result)

    assert result.entries == []
    assert result.records[0].fields == {}
    assert result.warnings == ["Unsupported CDB record at offset 4: expected M2 marker"]
    assert out.read_bytes() == original


def test_reader_warns_when_m2_record_has_no_recognized_router_fields(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(MAGIC + raw_record(b"M2\x34\x12\x0a" + b"diagnostic"))

    result = WinboxCdbReader().read(path)

    assert result.entries == []
    assert result.records[0].fields == {0x1234: "diagnostic"}
    assert any("Unknown CDB field 0x1234" in warning for warning in result.warnings)
    assert any("has no recognized router fields" in warning for warning in result.warnings)


def test_reader_warns_for_unknown_field_without_leaking_value(tmp_path):
    path = tmp_path / "Addresses.cdb"
    unknown_value = "safe-secret-placeholder"
    path.write_bytes(MAGIC + record((0x0001, "router.example.test"), (0x1234, unknown_value)))

    result = WinboxCdbReader().read(path)

    assert any("Unknown CDB field 0x1234" in warning for warning in result.warnings)
    assert all(unknown_value not in warning for warning in result.warnings)
    assert result.records[0].raw.startswith(b"M2")


def test_reader_warns_once_per_unknown_field_id(tmp_path):
    path = tmp_path / "Addresses.cdb"
    path.write_bytes(
        MAGIC
        + record((0x0001, "router-a.example.test"), (0x1234, "metadata-a"))
        + record((0x0001, "router-b.example.test"), (0x1234, "metadata-b"))
    )

    result = WinboxCdbReader().read(path)

    unknown_warnings = [
        warning
        for warning in result.warnings
        if "Unknown CDB field 0x1234" in warning
    ]
    assert len(unknown_warnings) == 1


@pytest.mark.parametrize("trailing", [b"x", b"xy", b"xyz"])
def test_reader_preserves_short_trailing_bytes_for_roundtrip(tmp_path, trailing):
    path = tmp_path / "Addresses.cdb"
    complete_record = record((0x0001, "router.example.test"), (0x0004, "Edge"))
    original = MAGIC + complete_record + trailing
    path.write_bytes(original)

    parsed = WinboxCdbReader().read(path)
    out = tmp_path / "out.cdb"

    assert len(parsed.records) == 1
    assert parsed.trailing_bytes == trailing
    assert parsed.warnings == [f"Trailing bytes at offset {len(MAGIC) + len(complete_record)}"]

    WinboxCdbWriter().write_roundtrip(out, parsed)

    assert out.read_bytes() == original


def test_reader_preserves_oversized_record_tail_for_roundtrip(tmp_path):
    path = tmp_path / "Addresses.cdb"
    complete_record = record((0x0001, "router.example.test"), (0x0004, "Edge"))
    malformed_tail = struct.pack("<I", 12) + b"abc"
    original = MAGIC + complete_record + malformed_tail
    path.write_bytes(original)

    parsed = WinboxCdbReader().read(path)
    out = tmp_path / "out.cdb"

    assert len(parsed.records) == 1
    assert parsed.trailing_bytes == malformed_tail
    assert parsed.warnings == [
        (
            "Truncated record at offset "
            f"{len(MAGIC) + len(complete_record)}: declared 12 bytes, available 3"
        )
    ]

    WinboxCdbWriter().write_roundtrip(out, parsed)

    assert out.read_bytes() == original


def test_real_ix_pctest_cdb_imports_without_printing_secrets():
    real_file = Path("/Users/mark/Downloads/ix-pctest.cdb")
    if not real_file.exists():
        pytest.skip("local real CDB sample is not present")

    result = WinboxCdbReader().read(real_file)

    assert len(result.records) > 0
    assert len(result.entries) > 0
    assert all(entry.source_file == real_file for entry in result.entries)
