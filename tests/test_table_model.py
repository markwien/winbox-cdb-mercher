import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt

from winbox_cdb_merger.gui.table_model import RouterTableModel
from winbox_cdb_merger.models import RouterEntry


def test_table_model_exposes_router_entries(qtbot):
    model = RouterTableModel(
        [
            RouterEntry(
                name="Core",
                address="192.168.88.1",
                username="admin",
                password="safe-password-placeholder",
            )
        ]
    )

    assert model.rowCount() == 1
    assert model.columnCount() == 6
    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Core"
    assert model.data(model.index(0, 1), Qt.ItemDataRole.DisplayRole) == "192.168.88.1"
    assert (
        model.data(model.index(0, 4), Qt.ItemDataRole.DisplayRole)
        == "safe-password-placeholder"
    )


def test_table_model_header_labels(qtbot):
    model = RouterTableModel()

    labels = [
        model.headerData(section, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
        for section in range(model.columnCount())
    ]

    assert labels == [
        "Comment",
        "Address",
        "Port",
        "Username",
        "Password",
        "Group",
    ]


def test_table_model_exposes_winbox_comment_column_value(qtbot):
    model = RouterTableModel(
        [RouterEntry(name="Core", address="192.168.88.1", comment="legacy note")]
    )

    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Core"
    assert model.data(model.createIndex(0, 6), Qt.ItemDataRole.DisplayRole) is None


def test_table_model_edit_role_returns_cell_value(qtbot):
    model = RouterTableModel(
        [RouterEntry(name="Core", address="192.168.88.1", username="admin")]
    )

    assert model.data(model.index(0, 0), Qt.ItemDataRole.EditRole) == "Core"
    assert model.data(model.index(0, 2), Qt.ItemDataRole.EditRole) == ""


def test_table_model_unsupported_roles_return_none(qtbot):
    model = RouterTableModel(
        [RouterEntry(name="Core", address="192.168.88.1", username="admin")]
    )

    assert model.data(model.index(0, 0), Qt.ItemDataRole.ToolTipRole) is None
    assert (
        model.headerData(0, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole)
        is None
    )


def test_table_model_invalid_index_returns_none(qtbot):
    model = RouterTableModel(
        [RouterEntry(name="Core", address="192.168.88.1", username="admin")]
    )

    assert model.data(model.index(-1, -1), Qt.ItemDataRole.DisplayRole) is None


def test_table_model_out_of_range_data_returns_none(qtbot):
    model = RouterTableModel(
        [RouterEntry(name="Core", address="192.168.88.1", username="admin")]
    )

    assert (
        model.data(model.createIndex(1, 0), Qt.ItemDataRole.DisplayRole)
        is None
    )
    assert (
        model.data(
            model.createIndex(0, model.columnCount()),
            Qt.ItemDataRole.DisplayRole,
        )
        is None
    )

    stale_index = model.index(0, 0)
    model.entries.clear()

    assert model.data(stale_index, Qt.ItemDataRole.DisplayRole) is None


def test_table_model_out_of_range_header_returns_none(qtbot):
    model = RouterTableModel()

    assert (
        model.headerData(-1, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
        is None
    )
    assert (
        model.headerData(
            model.columnCount(),
            Qt.Orientation.Horizontal,
            Qt.ItemDataRole.DisplayRole,
        )
        is None
    )
    assert (
        model.headerData(0, Qt.Orientation.Vertical, Qt.ItemDataRole.DisplayRole)
        is None
    )
