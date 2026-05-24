from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QTableView,
    QToolBar,
)

from winbox_cdb_merger.gui.csv_mapping_dialog import CsvMappingDialog
from winbox_cdb_merger.gui.table_model import RouterTableModel
from winbox_cdb_merger.importers.csv_importer import CsvImporter
from winbox_cdb_merger.importers.winbox_cdb import UnsupportedCdbError, WinboxCdbReader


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
        self.actions = {}
        action_specs = [
            ("Import CSV", self.import_csv),
            ("Import CDB", self.import_cdb),
            ("Add", None),
            ("Delete", None),
            ("Duplicates", None),
            ("Save JSON", None),
            ("Load JSON", None),
            ("Export CSV", None),
            ("Export CDB", None),
        ]
        for label, handler in action_specs:
            action = toolbar.addAction(label)
            self.actions[label] = action
            if handler is not None:
                action.triggered.connect(handler)

    def import_csv(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import CSV",
            "",
            "CSV files (*.csv);;All files (*)",
        )
        if not filename:
            return

        path = Path(filename)
        importer = CsvImporter()
        dialog = CsvMappingDialog(importer.headers(path))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        result = importer.import_file(path, dialog.mapping())
        self.table_model.append_entries(result.entries)
        self._show_warnings("CSV Import", result.warnings)

    def import_cdb(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import Winbox CDB",
            "",
            "Winbox address books (*.cdb);;All files (*)",
        )
        if not filename:
            return

        try:
            result = WinboxCdbReader().read(Path(filename))
        except UnsupportedCdbError as error:
            QMessageBox.critical(self, "CDB Import Failed", str(error))
            return

        self.table_model.append_entries(result.entries)
        self._show_warnings("CDB Import", result.warnings)

    def _show_warnings(self, title: str, warnings: list[str]) -> None:
        if warnings:
            QMessageBox.warning(self, title, "\n".join(warnings))
