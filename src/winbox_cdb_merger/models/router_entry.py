from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class RouterEntry:
    name: str
    address: str
    port: int | None = None
    username: str | None = None
    password: str | None = None
    group: str | None = None
    comment: str | None = None
    source_file: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "address": self.address,
            "port": self.port,
            "username": self.username,
            "password": self.password,
            "group": self.group,
            "comment": self.comment,
            "source_file": str(self.source_file) if self.source_file else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RouterEntry":
        source = data.get("source_file")
        return cls(
            name=str(data.get("name") or ""),
            address=str(data.get("address") or ""),
            port=data.get("port"),
            username=data.get("username"),
            password=data.get("password"),
            group=data.get("group"),
            comment=data.get("comment"),
            source_file=Path(source) if source else None,
        )
