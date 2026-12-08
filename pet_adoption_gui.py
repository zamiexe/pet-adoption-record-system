"""Pet Adoption Record System - PyQt interface adapted from Omaigha.
Authors of original projects: Raymond Brylle Apurada, Samdria Calagos.
Run: python pet_adoption_gui.py (install PyQt6 first).
Uses the original CSV records and business logic, not SQLite.
"""
import sys
import pet_storage
from pet_gui_model import PetRecords, CARE_TIPS

try:
    from PyQt6.QtWidgets import (
        QAbstractItemView, QApplication, QComboBox, QFormLayout, QGroupBox,
        QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
        QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
        QWidget)
except ImportError:
    from PyQt5.QtWidgets import (
        QAbstractItemView, QApplication, QComboBox, QFormLayout, QGroupBox,
        QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
        QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
        QWidget)


def qt_enum(cls, group, name):
    """Read an enum value in both PyQt6 (scoped) and PyQt5 (flat) styles."""
    return getattr(cls, name, None) or getattr(getattr(cls, group), name)


class MainWindow(QMainWindow):
    def __init__(self, records):
        super().__init__()
        self.records = records
        self.selected_id = None
        self.setWindowTitle("Pet Adoption Record System")
        self.resize(900, 620)
        self.build_ui()
        self.refresh_table()
        if records.skipped_count:
            self.warn("Skipped records", f"{records.skipped_count} malformed row(s) preserved in the skipped CSV file.")

    # ---------- layout ----------
    def build_ui(self):
        tabs = QTabWidget()
        tabs.addTab(self.build_pets_tab(), "Pets")
        tabs.addTab(self.build_history_tab(), "Adoption History")
        self.setCentralWidget(tabs)

    def make_table(self, headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(qt_enum(QAbstractItemView, "EditTrigger", "NoEditTriggers"))
        table.setSelectionBehavior(qt_enum(QAbstractItemView, "SelectionBehavior", "SelectRows"))
        table.setSelectionMode(qt_enum(QAbstractItemView, "SelectionMode", "SingleSelection"))
        table.horizontalHeader().setSectionResizeMode(qt_enum(QHeaderView, "ResizeMode", "Stretch"))
        return table

    def build_pets_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Search name:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Type to filter the table")
        self.search_input.textChanged.connect(self.refresh_table)
        search_row.addWidget(self.search_input)
        layout.addLayout(search_row)

        form_box = QGroupBox("Pet details")
        form = QFormLayout(form_box)
        self.name_input = QLineEdit()
        self.species_combo = QComboBox()
        self.species_combo.addItems(["dog", "cat", "other"])
        self.age_input = QLineEdit()
        self.age_input.setPlaceholderText("0 to 30")
        form.addRow("Name:", self.name_input)
        form.addRow("Species:", self.species_combo)
        form.addRow("Age (years):", self.age_input)
        button_row = QHBoxLayout()
        for text, slot in (("Add", self.on_add), ("Update", self.on_update),
                           ("Delete", self.on_delete), ("Clear", self.clear_form)):
            button = QPushButton(text)
            button.clicked.connect(slot)
            button_row.addWidget(button)
        form.addRow(button_row)
        layout.addWidget(form_box)

        self.table = self.make_table(["ID", "Name", "Species", "Age", "Fee (PHP)", "Status"])
        self.table.itemSelectionChanged.connect(self.on_select)
        layout.addWidget(self.table)

        self.tip_label = QLabel("")
        layout.addWidget(self.tip_label)

        adopt_box = QGroupBox("Adopt the selected pet")
        adopt_row = QHBoxLayout(adopt_box)
        self.adopter_input = QLineEdit()
        self.adopter_input.setPlaceholderText("Adopter name")
        adopt_button = QPushButton("Adopt")
        adopt_button.clicked.connect(self.on_adopt)
        adopt_row.addWidget(self.adopter_input)
        adopt_row.addWidget(adopt_button)
        layout.addWidget(adopt_box)

        self.summary_label = QLabel("")
        layout.addWidget(self.summary_label)
        return page

    def build_history_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.history_table = self.make_table(
            ["Pet ID", "Pet", "Adopter", "Fee Paid (PHP)"])
        layout.addWidget(self.history_table)
        return page

    # ---------- helpers ----------
    def notify(self, text):
        self.statusBar().showMessage(text, 6000)

    def warn(self, title, text):
        QMessageBox.warning(self, title, text)

    def confirm(self, text):
        yes = qt_enum(QMessageBox, "StandardButton", "Yes")
        no = qt_enum(QMessageBox, "StandardButton", "No")
        return QMessageBox.question(self, "Confirm", text, yes | no, no) == yes

    def read_pet_from_form(self):
        return (self.name_input.text(), self.species_combo.currentText(),
                self.age_input.text())

    # ---------- slots (event handlers) ----------
    def on_add(self):
        try:
            pet = self.records.add_pet(*self.read_pet_from_form())
        except (ValueError, pet_storage.StorageError) as err:
            self.warn("Cannot add pet", str(err))
            return
        self.notify(f"Saved {pet['name']} (ID {pet['id']}), fee PHP {pet['fee']:.2f}")
        self.clear_form()

    def on_update(self):
        if self.selected_id is None:
            self.warn("Cannot update", "Select a pet in the table first.")
            return
        try:
            pet = self.records.update_pet(self.selected_id, *self.read_pet_from_form())
        except (ValueError, pet_storage.StorageError) as err:
            self.warn("Cannot update pet", str(err))
            return
        self.notify(f"Updated {pet['name']}; new fee PHP {pet['fee']:.2f}")
        self.clear_form()

    def on_delete(self):
        if self.selected_id is None:
            self.warn("Cannot delete", "Select a pet in the table first.")
            return
        if not self.confirm("Delete the selected pet record?"):
            return
        try:
            self.records.delete_pet(self.selected_id)
        except (ValueError, pet_storage.StorageError) as err:
            self.warn("Cannot delete pet", str(err))
            return
        self.notify("Pet record deleted.")
        self.clear_form()

    def on_adopt(self):
        if self.selected_id is None:
            self.warn("Cannot adopt", "Select a pet in the table first.")
            return
        try:
            pet = self.records.adopt_pet(self.selected_id, self.adopter_input.text())
        except (ValueError, pet_storage.StorageError) as err:
            self.warn("Cannot adopt pet", str(err))
            return
        QMessageBox.information(self, "Adoption receipt",
            f"{pet['adopter']} adopted {pet['name']} (ID {pet['id']}).\n"
            f"Fee paid: PHP {pet['fee']:.2f}")
        self.notify("Adoption recorded.")
        self.clear_form()

    def on_select(self):
        row = self.table.currentRow()
        if row < 0 or not self.table.selectedItems():
            self.reset_fields()
            return
        self.selected_id = int(self.table.item(row, 0).text())
        pet = self.records.get_pet(self.selected_id)
        self.name_input.setText(pet['name'])
        self.species_combo.setCurrentText(pet['species'])
        self.age_input.setText(str(pet['age']))
        self.tip_label.setText(f"Care tip: {CARE_TIPS[pet['species']]}")
        self.adopter_input.clear()

    def reset_fields(self):
        self.selected_id = None
        self.name_input.clear()
        self.age_input.clear()
        self.species_combo.setCurrentIndex(0)
        self.tip_label.clear()
        self.adopter_input.clear()

    def clear_form(self):
        self.reset_fields()
        self.refresh_table()

    def refresh_table(self, *_):
        # Clear selection on every reload; never operate on a stale row ID.
        self.table.blockSignals(True)
        try:
            self.table.clearSelection()
            self.reset_fields()
            pets = self.records.get_pets(self.search_input.text())
            self.table.setRowCount(len(pets))
            for row, pet in enumerate(pets):
                status = 'Adopted' if pet['adopter'] else 'Available'
                values = (pet['id'], pet['name'], pet['species'], pet['age'],
                          f"{pet['fee']:.2f}", status)
                for col, value in enumerate(values):
                    self.table.setItem(row, col, QTableWidgetItem(str(value)))
        finally:
            self.table.blockSignals(False)
        history = self.records.get_adoptions()
        self.history_table.setRowCount(len(history))
        for row, pet in enumerate(history):
            values = (pet['id'], pet['name'], pet['adopter'], f"{pet['fee']:.2f}")
            for col, value in enumerate(values):
                self.history_table.setItem(row, col, QTableWidgetItem(str(value)))
        total, available, adopted, fees = self.records.summary()
        self.summary_label.setText(
            f"Total: {total} | Available: {available} | "
            f"Adopted: {adopted} | Fees collected: PHP {fees:.2f}")


def main():
    app = QApplication(sys.argv)
    try:
        records = PetRecords()
    except pet_storage.StorageError as err:
        QMessageBox.critical(None, "Cannot start", str(err))
        return 1
    window = MainWindow(records)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
