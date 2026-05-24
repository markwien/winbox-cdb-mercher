from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


@dataclass
class ImportResult:
    entries: list[RouterEntry]
    warnings: list[str]


class CsvImporter:
    def import_file(self, path: Path, mapping: dict[str, str]) -> ImportResult:
        entries: list[RouterEntry] = []
        warnings: list[str] = []

        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            missing_columns = self._missing_mapped_columns(reader.fieldnames, mapping)
            if missing_columns:
                return ImportResult(
                    entries=[],
                    warnings=[f"Mapped column not found: {column}" for column in missing_columns],
                )

            for row_number, row in enumerate(reader, start=2):
                name = self._value(row, mapping, "name")
                address = self._value(row, mapping, "address")
                if not name and not address:
                    warnings.append(f"Row {row_number} skipped: missing name and address")
                    continue

                port = self._parse_port(self._value(row, mapping, "port"), row_number, warnings)
                entries.append(
                    RouterEntry(
                        name=name,
                        address=address,
                        port=port,
                        username=self._value(row, mapping, "username") or None,
                        password=self._value(row, mapping, "password") or None,
                        group=self._value(row, mapping, "group") or None,
                        comment=self._value(row, mapping, "comment") or None,
                        source_file=path,
                    )
                )

        return ImportResult(entries=entries, warnings=warnings)

    def headers(self, path: Path) -> list[str]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            return next(reader, [])

    def _value(self, row: dict[str, str], mapping: dict[str, str], field: str) -> str:
        column = mapping.get(field)
        if not column:
            return ""
        return (row.get(column) or "").strip()

    def _missing_mapped_columns(self, headers: list[str] | None, mapping: dict[str, str]) -> list[str]:
        known_headers = set(headers or [])
        return [column for column in mapping.values() if column and column not in known_headers]

    def _parse_port(self, value: str, row_number: int, warnings: list[str]) -> int | None:
        if not value:
            return None
        try:
            return int(value)
        except ValueError:
            warnings.append(f"Row {row_number} invalid port: {value}")
            return None
