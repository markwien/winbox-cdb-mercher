from winbox_cdb_merger.models import RouterEntry
from winbox_cdb_merger.services.duplicate_detector import DuplicateDetector
from winbox_cdb_merger.services.merge_service import MergeDecision, MergeService


def test_duplicate_detector_groups_by_address_name_and_address_username():
    entries = [
        RouterEntry(name="Core", address="192.168.088.001", username="admin"),
        RouterEntry(name="core", address="192.168.88.1", username="other"),
        RouterEntry(name="Edge", address="router.example.test", username="mark"),
        RouterEntry(name="Edge Copy", address="ROUTER.EXAMPLE.TEST", username="mark"),
    ]

    groups = DuplicateDetector().find_duplicates(entries)
    keys = {group.reason for group in groups}

    assert "address" in keys
    assert "name" in keys
    assert "address_username" in keys


def test_merge_service_reports_conflicts_and_merges_non_empty_fields():
    base = RouterEntry(name="Core", address="192.168.88.1", group=None, comment="old")
    incoming = RouterEntry(
        name="Core Lab",
        address="192.168.88.1",
        group="Lab",
        comment="new",
    )

    result = MergeService().merge(
        base,
        incoming,
        MergeDecision(prefer="base", overwrite_fields=set()),
    )

    assert result.entry.group == "Lab"
    assert result.entry.comment == "old"
    assert result.conflicts == {
        "name": ("Core", "Core Lab"),
        "comment": ("old", "new"),
    }
