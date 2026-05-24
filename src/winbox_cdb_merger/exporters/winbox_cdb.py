from __future__ import annotations

import struct
from pathlib import Path

from winbox_cdb_merger.importers.winbox_cdb import MAGIC, CdbReadResult


class ExperimentalCdbWriteError(RuntimeError):
    pass


class WinboxCdbWriter:
    def write_roundtrip(self, path: Path, parsed: CdbReadResult) -> None:
        payload = bytearray(MAGIC)
        for record in parsed.records:
            payload.extend(struct.pack("<I", len(record.raw)))
            payload.extend(record.raw)
        payload.extend(parsed.trailing_bytes)
        path.write_bytes(bytes(payload))

    def write_entries(self, path: Path, parsed: CdbReadResult) -> None:
        raise ExperimentalCdbWriteError("Creating new Winbox CDB records is experimental and disabled in v1.")
