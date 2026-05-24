from __future__ import annotations

import struct
from pathlib import Path

from winbox_cdb_merger.importers.winbox_cdb import (
    MAGIC,
    CdbReadResult,
    WinboxCdbReader,
)
from winbox_cdb_merger.models import RouterEntry
from winbox_cdb_merger.services.backup_service import BackupService


class CdbRoundtripWriteError(RuntimeError):
    pass


class WinboxCdbWriter:
    def __init__(self, backup_service: BackupService | None = None) -> None:
        self._backup_service = backup_service or BackupService()

    def write_roundtrip(self, path: Path, parsed: CdbReadResult) -> Path | None:
        payload = self._roundtrip_payload(parsed)
        backup_path = self._backup_service.backup_existing(path)
        path.write_bytes(payload)
        self._verify_roundtrip(path, payload)
        return backup_path

    def write_merged_roundtrip(
        self,
        path: Path,
        parsed_results: list[CdbReadResult],
    ) -> Path | None:
        payload = self._merged_roundtrip_payload(parsed_results)
        backup_path = self._backup_service.backup_existing(path)
        path.write_bytes(payload)
        self._verify_roundtrip(path, payload)
        return backup_path

    def write_entries(self, path: Path, entries: list[RouterEntry]) -> Path | None:
        payload = self._entries_payload(entries)
        backup_path = self._backup_service.backup_existing(path)
        path.write_bytes(payload)
        self._verify_roundtrip(path, payload)
        return backup_path

    def _roundtrip_payload(self, parsed: CdbReadResult) -> bytes:
        payload = bytearray(MAGIC)
        for record in parsed.records:
            payload.extend(struct.pack("<I", len(record.raw)))
            payload.extend(record.raw)
        payload.extend(parsed.trailing_bytes)
        return bytes(payload)

    def _merged_roundtrip_payload(self, parsed_results: list[CdbReadResult]) -> bytes:
        payload = bytearray(MAGIC)
        for parsed in parsed_results:
            for record in parsed.records:
                payload.extend(struct.pack("<I", len(record.raw)))
                payload.extend(record.raw)
        return bytes(payload)

    def _entries_payload(self, entries: list[RouterEntry]) -> bytes:
        payload = bytearray(MAGIC)
        for entry in entries:
            raw = self._entry_record(entry)
            payload.extend(struct.pack("<I", len(raw)))
            payload.extend(raw)
        return bytes(payload)

    def _entry_record(self, entry: RouterEntry) -> bytes:
        fields = [
            (0x0009, entry.name),
            (0x0003, entry.password),
            (0x0004, entry.name),
            (0x000B, ""),
            (0x0008, entry.group),
            (0x0006, "<own>"),
            (0x0002, entry.username),
            (0x0001, entry.address),
            (0x000C, entry.comment),
        ]
        body = bytearray(b"M2")
        body.extend(b"\x05\x00\x00\x01\x07\x00\x00\x01\x09\x00\x00\x08\xff\xff\xff\xff")
        for field_id, value in fields:
            if value is None:
                continue
            encoded = str(value).encode("utf-8")
            if len(encoded) > 255:
                encoded = encoded[:255]
            body.extend(field_id.to_bytes(2, "little"))
            body.extend(b"\x00\x21")
            body.append(len(encoded))
            body.extend(encoded)
        return bytes(body)

    def _verify_roundtrip(self, path: Path, intended_payload: bytes) -> None:
        try:
            verified = WinboxCdbReader().read(path)
        except Exception as exc:
            raise CdbRoundtripWriteError(
                f"Written CDB could not be parsed for verification: {exc}"
            ) from exc

        if self._roundtrip_payload(verified) != intended_payload:
            raise CdbRoundtripWriteError(
                "Written CDB roundtrip verification failed: parsed bytes differ from intended payload"
            )
