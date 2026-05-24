from __future__ import annotations

from dataclasses import dataclass, replace

from winbox_cdb_merger.models import RouterEntry


@dataclass(frozen=True)
class MergeDecision:
    prefer: str
    overwrite_fields: set[str]


@dataclass(frozen=True)
class MergeResult:
    entry: RouterEntry
    conflicts: dict[str, tuple[object, object]]


class MergeService:
    FIELDS = ("name", "address", "port", "username", "password", "group", "comment")

    def merge(
        self,
        base: RouterEntry,
        incoming: RouterEntry,
        decision: MergeDecision,
    ) -> MergeResult:
        values = base.to_dict()
        conflicts: dict[str, tuple[object, object]] = {}

        for field in self.FIELDS:
            base_value = getattr(base, field)
            incoming_value = getattr(incoming, field)
            if self._is_empty(base_value) and not self._is_empty(incoming_value):
                values[field] = incoming_value
            elif (
                not self._is_empty(base_value)
                and not self._is_empty(incoming_value)
                and base_value != incoming_value
            ):
                conflicts[field] = (base_value, incoming_value)
                if field in decision.overwrite_fields or decision.prefer == "incoming":
                    values[field] = incoming_value

        merged = replace(base, **{field: values[field] for field in self.FIELDS})
        return MergeResult(entry=merged, conflicts=conflicts)

    def _is_empty(self, value: object) -> bool:
        return value is None or value == ""
