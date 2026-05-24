from __future__ import annotations

from dataclasses import dataclass
from ipaddress import ip_address

from winbox_cdb_merger.models import RouterEntry


@dataclass(frozen=True)
class DuplicateGroup:
    reason: str
    key: str
    entries: list[RouterEntry]


class DuplicateDetector:
    def find_duplicates(self, entries: list[RouterEntry]) -> list[DuplicateGroup]:
        buckets: dict[tuple[str, str], list[RouterEntry]] = {}
        for entry in entries:
            normalized_address = self._normalize_host(entry.address)
            normalized_username = self._normalize_text(entry.username or "")
            values = {
                "address": normalized_address,
                "name": self._normalize_text(entry.name),
            }
            if normalized_address and normalized_username:
                values["address_username"] = (
                    f"{normalized_address}|{normalized_username}"
                )
            for reason, key in values.items():
                if key.strip("|"):
                    buckets.setdefault((reason, key), []).append(entry)

        return [
            DuplicateGroup(reason=reason, key=key, entries=group)
            for (reason, key), group in buckets.items()
            if len(group) > 1
        ]

    def _normalize_host(self, value: str) -> str:
        stripped = value.strip()
        try:
            return str(ip_address(stripped))
        except ValueError:
            if self._looks_like_ipv4(stripped):
                normalized_ipv4 = ".".join(
                    str(int(part)) for part in stripped.split(".")
                )
                try:
                    return str(ip_address(normalized_ipv4))
                except ValueError:
                    pass
            return stripped.lower()

    def _normalize_text(self, value: str) -> str:
        return value.strip().lower()

    def _looks_like_ipv4(self, value: str) -> bool:
        parts = value.split(".")
        return len(parts) == 4 and all(part.isdigit() for part in parts)
