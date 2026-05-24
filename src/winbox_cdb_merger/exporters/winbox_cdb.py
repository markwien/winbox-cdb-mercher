from __future__ import annotations

import struct
from pathlib import Path

from winbox_cdb_merger.importers.winbox_cdb import (
    MAGIC,
    CdbReadResult,
    WinboxCdbReader,
)
from winbox_cdb_merger.services.backup_service import BackupService


class ExperimentalCdbWriteError(RuntimeError):
    pass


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

    def write_entries(self, path: Path, parsed: CdbReadResult) -> None:
        raise ExperimentalCdbWriteError("Creating new Winbox CDB records is experimental and disabled in v1.")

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
