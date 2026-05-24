from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QTableView, QToolBar

from winbox_cdb_merger.gui.table_model import RouterTableModel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Winbox CDB Merger")
        self.resize(1100, 720)
        self.table_model = RouterTableModel()
        self.table = QTableView()
        self.table.setModel(self.table_model)
        self.setCentralWidget(self.table)

        toolbar = QToolBar("Main")
        self.addToolBar(toolbar)
        for label in [
            "Import CSV",
            "Import CDB",
            "Add",
            "Delete",
            "Duplicates",
            "Save JSON",
            "Load JSON",
            "Export CSV",
            "Export CDB",
        ]:
            toolbar.addAction(label)
