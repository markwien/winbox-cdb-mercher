from __future__ import annotations

import json
from pathlib import Path

from winbox_cdb_merger.models import RouterEntry


class JsonProjectExporter:
    SCHEMA_VERSION = 1

    def save(self, path: Path, entries: list[RouterEntry]) -> None:
        payload = {
            "schema_version": self.SCHEMA_VERSION,
            "entries": [entry.to_dict() for entry in entries],
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self, path: Path) -> list[RouterEntry]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != self.SCHEMA_VERSION:
            raise ValueError(f"Unsupported project schema: {payload.get('schema_version')}")
        return [RouterEntry.from_dict(item) for item in payload.get("entries", [])]
