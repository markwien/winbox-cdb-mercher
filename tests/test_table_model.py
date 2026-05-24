import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt

from winbox_cdb_merger.gui.table_model import RouterTableModel
from winbox_cdb_merger.models import RouterEntry


def test_table_model_exposes_router_entries(qtbot):
    model = RouterTableModel(
        [RouterEntry(name="Core", address="192.168.88.1", username="admin")]
    )

    assert model.rowCount() == 1
    assert model.columnCount() == 6
    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Core"
    assert model.data(model.index(0, 1), Qt.ItemDataRole.DisplayRole) == "192.168.88.1"
