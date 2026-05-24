from __future__ import annotations

import csv
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


class CsvExporter:
    HEADER = ["name", "address", "port", "username", "password", "group", "comment"]

    def export_file(self, path: Path, entries: list[RouterEntry]) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(self.HEADER)
            for entry in entries:
                writer.writerow(
                    [
                        entry.name,
                        entry.address,
                        "" if entry.port is None else str(entry.port),
                        entry.username or "",
                        entry.password or "",
                        entry.group or "",
                        entry.comment or "",
                    ]
                )
