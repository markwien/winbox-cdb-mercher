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
    groups_by_reason_and_key = {
        (group.reason, group.key): group.entries for group in groups
    }

    assert groups_by_reason_and_key[("address", "192.168.88.1")] == entries[:2]
    assert groups_by_reason_and_key[("name", "core")] == entries[:2]
    assert groups_by_reason_and_key[
        ("address_username", "router.example.test|mark")
    ] == entries[2:]


def test_duplicate_detector_ignores_address_username_when_address_is_empty():
    entries = [
        RouterEntry(name="Core", address="", username="admin"),
        RouterEntry(name="Edge", address=" ", username="admin"),
    ]

    groups = DuplicateDetector().find_duplicates(entries)

    assert [(group.reason, group.key, group.entries) for group in groups] == []


def test_duplicate_detector_ignores_address_username_when_username_is_empty():
    entries = [
        RouterEntry(name="Core", address="192.168.88.1", username=""),
        RouterEntry(name="Edge", address="192.168.088.001", username=None),
    ]

    groups = DuplicateDetector().find_duplicates(entries)

    assert [(group.reason, group.key, group.entries) for group in groups] == [
        ("address", "192.168.88.1", entries)
    ]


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


def test_merge_service_overwrites_conflicting_fields_when_requested():
    base = RouterEntry(
        name="Core",
        address="192.168.88.1",
        username="admin",
        comment="old",
    )
    incoming = RouterEntry(
        name="Core Lab",
        address="192.168.88.2",
        username="operator",
        comment="new",
    )

    result = MergeService().merge(
        base,
        incoming,
        MergeDecision(prefer="base", overwrite_fields={"comment", "username"}),
    )

    assert result.entry.name == "Core"
    assert result.entry.address == "192.168.88.1"
    assert result.entry.username == "operator"
    assert result.entry.comment == "new"
    assert result.conflicts == {
        "name": ("Core", "Core Lab"),
        "address": ("192.168.88.1", "192.168.88.2"),
        "username": ("admin", "operator"),
        "comment": ("old", "new"),
    }
