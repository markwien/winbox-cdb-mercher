from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


MAGIC = bytes.fromhex("0df01dc0")


class UnsupportedCdbError(ValueError):
    pass


@dataclass(frozen=True, repr=False)
class CdbRecord:
    raw: bytes
    fields: dict[int, str]


@dataclass(frozen=True)
class FieldParseResult:
    fields: dict[int, str]
    warnings: list[str]


@dataclass(frozen=True)
class CdbReadResult:
    source: Path
    entries: list[RouterEntry]
    records: list[CdbRecord]
    warnings: list[str]
    trailing_bytes: bytes = b""


class WinboxCdbReader:
    FIELD_ADDRESS = 0x0001
    FIELD_USERNAME = 0x0002
    FIELD_PASSWORD = 0x0003
    FIELD_NAME = 0x0004
    FIELD_INTERNAL_GROUP = 0x0006
    FIELD_GROUP = 0x0008
    FIELD_COMMENT = 0x000C
    ROUTER_FIELD_IDS = {
        FIELD_ADDRESS,
        FIELD_USERNAME,
        FIELD_PASSWORD,
        FIELD_NAME,
        FIELD_INTERNAL_GROUP,
        FIELD_GROUP,
        FIELD_COMMENT,
    }

    def read(self, path: Path) -> CdbReadResult:
        data = path.read_bytes()
        if not data.startswith(MAGIC):
            raise UnsupportedCdbError("Unsupported Winbox CDB magic header")

        offset = len(MAGIC)
        records: list[CdbRecord] = []
        entries: list[RouterEntry] = []
        warnings: list[str] = []
        warned_unknown_fields: set[int] = set()
        trailing_bytes = b""

        while offset < len(data):
            record_start = offset
            if offset + 4 > len(data):
                trailing_bytes = data[offset:]
                warnings.append(f"Trailing bytes at offset {offset}")
                break
            size = struct.unpack_from("<I", data, offset)[0]
            offset += 4
            available = len(data) - offset
            if size > available:
                trailing_bytes = data[record_start:]
                warnings.append(
                    f"Truncated record at offset {record_start}: declared {size} bytes, available {available}"
                )
                break
            raw = data[offset : offset + size]
            offset += size
            if not raw.startswith(b"M2"):
                warnings.append(
                    f"Unsupported CDB record at offset {record_start}: expected M2 marker"
                )
                records.append(CdbRecord(raw=raw, fields={}))
                continue
            parsed_fields = self._parse_fields(
                raw,
                record_start,
                warned_unknown_fields,
            )
            fields = parsed_fields.fields
            warnings.extend(parsed_fields.warnings)
            if not any(field_id in self.ROUTER_FIELD_IDS for field_id in fields):
                warnings.append(
                    f"CDB record at offset {record_start} has no recognized router fields"
                )
            records.append(CdbRecord(raw=raw, fields=fields))
            entry = RouterEntry(
                name=fields.get(self.FIELD_NAME, ""),
                address=fields.get(self.FIELD_ADDRESS, ""),
                username=fields.get(self.FIELD_USERNAME),
                password=fields.get(self.FIELD_PASSWORD),
                group=self._display_group(fields),
                comment=self._display_comment(fields),
                source_file=path,
            )
            if entry.name or entry.address:
                entries.append(entry)

        return CdbReadResult(
            source=path,
            entries=entries,
            records=records,
            warnings=warnings,
            trailing_bytes=trailing_bytes,
        )

    def _parse_fields(
        self,
        raw: bytes,
        record_offset: int,
        warned_unknown_fields: set[int],
    ) -> FieldParseResult:
        fields: dict[int, str] = {}
        warnings: list[str] = []
        index = 2 if raw.startswith(b"M2") else 0
        while index + 3 <= len(raw):
            field_id = int.from_bytes(raw[index : index + 2], "little")

            if index + 5 <= len(raw) and raw[index + 2 : index + 4] in (
                b"\x00!",
                b"\xfe!",
            ):
                length = raw[index + 4]
                start = index + 5
                end = start + length
                if end <= len(raw) and self._is_printable(value_bytes := raw[start:end]):
                    self._warn_unknown_field(
                        field_id,
                        record_offset,
                        index,
                        warnings,
                        warned_unknown_fields,
                    )
                    fields[field_id] = value_bytes.decode("utf-8", errors="replace")
                    index = end
                    continue

            length = raw[index + 2]
            start = index + 3
            end = start + length
            if end > len(raw):
                index += 1
                continue
            value_bytes = raw[start:end]
            if self._is_printable(value_bytes):
                self._warn_unknown_field(
                    field_id,
                    record_offset,
                    index,
                    warnings,
                    warned_unknown_fields,
                )
                fields[field_id] = value_bytes.decode("utf-8", errors="replace")
                index = end
            else:
                index += 1
        return FieldParseResult(fields=fields, warnings=warnings)

    def _warn_unknown_field(
        self,
        field_id: int,
        record_offset: int,
        field_offset: int,
        warnings: list[str],
        warned_unknown_fields: set[int],
    ) -> None:
        if field_id in self.ROUTER_FIELD_IDS or field_id in warned_unknown_fields:
            return
        warned_unknown_fields.add(field_id)
        warnings.append(
            f"Unknown CDB field 0x{field_id:04x} at record offset {record_offset}, byte {field_offset}"
        )

    def _display_group(self, fields: dict[int, str]) -> str | None:
        group = fields.get(self.FIELD_GROUP) or fields.get(self.FIELD_INTERNAL_GROUP)
        if group == "<own>":
            return None
        return group

    def _display_comment(self, fields: dict[int, str]) -> str | None:
        comment = fields.get(self.FIELD_COMMENT)
        if comment in (None, "<own>"):
            return None
        return comment

    def _is_printable(self, value: bytes) -> bool:
        return bool(value) and all(32 <= byte <= 126 for byte in value)
