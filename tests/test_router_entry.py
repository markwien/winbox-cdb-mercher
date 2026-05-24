from pathlib import Path

from winbox_cdb_merger.models.router_entry import RouterEntry


def test_router_entry_serializes_to_plain_dict():
    source_file = Path("/tmp/Addresses.cdb")
    entry = RouterEntry(
        name="Core",
        address="192.168.88.1",
        port=8291,
        username="admin",
        password="safe-password-placeholder",
        group="Lab",
        comment="main router",
        source_file=source_file,
    )

    assert entry.to_dict() == {
        "name": "Core",
        "address": "192.168.88.1",
        "port": 8291,
        "username": "admin",
        "password": "safe-password-placeholder",
        "group": "Lab",
        "comment": "main router",
        "source_file": str(source_file),
    }


def test_router_entry_restores_from_plain_dict():
    entry = RouterEntry.from_dict(
        {
            "name": "Core",
            "address": "router.example.test",
            "port": None,
            "username": "mark",
            "password": "safe-password-placeholder",
            "group": "WAN",
            "comment": None,
            "source_file": "/tmp/source.csv",
        }
    )

    assert entry.name == "Core"
    assert entry.address == "router.example.test"
    assert entry.password == "safe-password-placeholder"
    assert entry.source_file == Path("/tmp/source.csv")
