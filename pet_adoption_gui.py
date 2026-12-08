"""
pet_adoption_gui.py - Pet Adoption Record System (OOP + SQLite + PyQt)
Authors: Raymond Brylle Apurada, Samdria Calagos
Run:     python pet_adoption_gui.py      (creates pets.db on first run)
Needs:   PyQt6 (preferred) or PyQt5:  pip install PyQt6
"""
import sqlite3
import sys
from datetime import date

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


# =====================================================================
# PART 1 - OOP: pet classes
# =====================================================================
class Pet:
    """Base class. Also used directly for species 'other'."""
    SPECIES = "other"
    SENIOR_AGE = 7
    SENIOR_DISCOUNT = 0.25
    MAX_AGE = 30

    def __init__(self, name, age, pet_id=None, status="Available"):
        self.pet_id = pet_id
        self.name = name        # goes through the property setter (validation)
        self.age = age          # goes through the property setter (validation)
        self.status = status

    # --- encapsulation: private attribute + validated property ---
    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Name cannot be empty.")
        self._name = value

    @property
    def age(self):
        return self._age

    @age.setter
    def age(self, value):
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise ValueError("Age must be a whole number.") from None
        if not 0 <= number <= self.MAX_AGE:
            raise ValueError(f"Age must be between 0 and {self.MAX_AGE}.")
        self._age = number

    # --- methods that subclasses override (polymorphism) ---
    def base_fee(self):
        return 1000.0

    def care_tip(self):
        return "Provide fresh water and a safe, clean shelter."

    # --- shared behaviour (inherited as-is) ---
    def compute_fee(self):
        fee = self.base_fee()
        if self._age >= self.SENIOR_AGE:
            fee -= fee * self.SENIOR_DISCOUNT
        return fee

    def __str__(self):
        return f"{self.name} ({self.SPECIES}, {self.age} yr)"


class Dog(Pet):
    SPECIES = "dog"

    def base_fee(self):
        return 2000.0

    def care_tip(self):
        return "Needs daily walks and basic training."


class Cat(Pet):
    SPECIES = "cat"

    def base_fee(self):
        return 1500.0

    def care_tip(self):
        return "Needs a litter box and scratching post."


PET_CLASSES = {"dog": Dog, "cat": Cat, "other": Pet}


def create_pet(species, name, age, pet_id=None, status="Available"):
    """Factory: pick the right class for the species."""
    try:
        pet_class = PET_CLASSES[str(species).strip().lower()]
    except KeyError:
        raise ValueError("Species must be dog, cat, or other.") from None
    return pet_class(name, age, pet_id, status)


# =====================================================================
# PART 2 - SQLite database class
# =====================================================================
class PetError(Exception):
    """Raised for rule violations and database problems."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS pets (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT    NOT NULL,
    species TEXT    NOT NULL CHECK (species IN ('dog', 'cat', 'other')),
    age     INTEGER NOT NULL CHECK (age BETWEEN 0 AND 30),
    fee     REAL    NOT NULL CHECK (fee >= 0),
    status  TEXT    NOT NULL DEFAULT 'Available'
            CHECK (status IN ('Available', 'Adopted'))
);
CREATE TABLE IF NOT EXISTS adopters (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL,
    contact TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS adoptions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id     INTEGER NOT NULL UNIQUE REFERENCES pets(id),
    adopter_id INTEGER NOT NULL REFERENCES adopters(id),
    fee_paid   REAL    NOT NULL,
    adopted_on TEXT    NOT NULL
);
"""


class PetDatabase:
    def __init__(self, path="pets.db"):
        self.conn = sqlite3.connect(path)
        self.conn.execute("PRAGMA foreign_keys = ON")   # off by default in SQLite
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    @staticmethod
    def _to_pet(row):
        pet_id, name, species, age, status = row
        return create_pet(species, name, age, pet_id, status)

    # ---------- CREATE ----------
    def add_pet(self, pet):
        try:
            with self.conn:                      # commits, or rolls back on error
                cur = self.conn.execute(
                    "INSERT INTO pets (name, species, age, fee, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (pet.name, pet.SPECIES, pet.age, pet.compute_fee(), pet.status))
        except sqlite3.Error as err:
            raise PetError(f"Database error: {err}") from err
        pet.pet_id = cur.lastrowid
        return pet.pet_id

    # ---------- READ ----------
    def get_pets(self, search=""):
        rows = self.conn.execute(
            "SELECT id, name, species, age, status FROM pets "
            "WHERE name LIKE ? ORDER BY id", (f"%{search.strip()}%",)).fetchall()
        return [self._to_pet(row) for row in rows]

    def get_pet(self, pet_id):
        row = self.conn.execute(
            "SELECT id, name, species, age, status FROM pets WHERE id = ?",
            (pet_id,)).fetchone()
        return self._to_pet(row) if row else None

    def get_adoptions(self):
        """JOIN across the three tables for the history tab."""
        return self.conn.execute(
            "SELECT p.name, a.name, a.contact, d.fee_paid, d.adopted_on "
            "FROM adoptions d "
            "JOIN pets p ON p.id = d.pet_id "
            "JOIN adopters a ON a.id = d.adopter_id "
            "ORDER BY d.id").fetchall()

    def summary(self):
        """Return (total, adopted, fees_collected)."""
        return self.conn.execute(
            "SELECT COUNT(*), "
            "COALESCE(SUM(status = 'Adopted'), 0), "
            "COALESCE(SUM(CASE WHEN status = 'Adopted' THEN fee ELSE 0 END), 0) "
            "FROM pets").fetchone()

    # ---------- UPDATE ----------
    def update_pet(self, pet):
        try:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE pets SET name = ?, species = ?, age = ?, fee = ? "
                    "WHERE id = ? AND status = 'Available'",
                    (pet.name, pet.SPECIES, pet.age, pet.compute_fee(), pet.pet_id))
        except sqlite3.Error as err:
            raise PetError(f"Database error: {err}") from err
        if cur.rowcount == 0:
            raise PetError("Pet not found, or already adopted and locked.")

    # ---------- DELETE ----------
    def delete_pet(self, pet_id):
        try:
            with self.conn:
                cur = self.conn.execute("DELETE FROM pets WHERE id = ?", (pet_id,))
        except sqlite3.IntegrityError:
            raise PetError("Cannot delete: this pet has an adoption record.") from None
        except sqlite3.Error as err:
            raise PetError(f"Database error: {err}") from err
        if cur.rowcount == 0:
            raise PetError("Pet not found.")

    # ---------- TRANSACTION: adopt (3 tables, all-or-nothing) ----------
    def adopt_pet(self, pet_id, adopter_name, contact):
        adopter_name, contact = adopter_name.strip(), contact.strip()
        if not adopter_name or not contact:
            raise PetError("Adopter name and contact are required.")
        try:
            row = self.conn.execute(
                "SELECT fee, status FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if row is None:
                raise PetError("Pet not found.")
            fee, status = row
            if status == "Adopted":
                raise PetError("This pet is already adopted.")
            found = self.conn.execute(
                "SELECT id FROM adopters WHERE contact = ?", (contact,)).fetchone()
            if found:
                adopter_id = found[0]
            else:
                adopter_id = self.conn.execute(
                    "INSERT INTO adopters (name, contact) VALUES (?, ?)",
                    (adopter_name, contact)).lastrowid
            self.conn.execute(
                "INSERT INTO adoptions (pet_id, adopter_id, fee_paid, adopted_on) "
                "VALUES (?, ?, ?, ?)",
                (pet_id, adopter_id, fee, date.today().isoformat()))
            self.conn.execute(
                "UPDATE pets SET status = 'Adopted' WHERE id = ?", (pet_id,))
            self.conn.commit()
            return fee
        except PetError:
            self.conn.rollback()
            raise
        except sqlite3.Error as err:
            self.conn.rollback()
            raise PetError(f"Database error: {err}") from err


# =====================================================================
# PART 3 - PyQt GUI
# =====================================================================
class MainWindow(QMainWindow):
    def __init__(self, db=None):
        super().__init__()
        self.db = db if db is not None else PetDatabase()
        self.selected_id = None
        self.setWindowTitle("Pet Adoption Record System")
        self.resize(900, 620)
        self.build_ui()
        self.refresh_table()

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
        self.contact_input = QLineEdit()
        self.contact_input.setPlaceholderText("Contact (phone or email)")
        adopt_button = QPushButton("Adopt")
        adopt_button.clicked.connect(self.on_adopt)
        adopt_row.addWidget(self.adopter_input)
        adopt_row.addWidget(self.contact_input)
        adopt_row.addWidget(adopt_button)
        layout.addWidget(adopt_box)

        self.summary_label = QLabel("")
        layout.addWidget(self.summary_label)
        return page

    def build_history_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.history_table = self.make_table(
            ["Pet", "Adopter", "Contact", "Fee Paid (PHP)", "Date"])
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
        """Build a Pet from the form; raises ValueError if the input is invalid."""
        return create_pet(self.species_combo.currentText(), self.name_input.text(),
                          self.age_input.text(), pet_id=self.selected_id)

    # ---------- slots (event handlers) ----------
    def on_add(self):
        try:
            pet = self.read_pet_from_form()
            pet.pet_id = None
            self.db.add_pet(pet)
        except (ValueError, PetError) as err:
            self.warn("Cannot add pet", str(err))
            return
        self.notify(f"Saved {pet.name} (ID {pet.pet_id}), fee PHP {pet.compute_fee():.2f}")
        self.clear_form()

    def on_update(self):
        if self.selected_id is None:
            self.warn("Cannot update", "Select a pet in the table first.")
            return
        try:
            pet = self.read_pet_from_form()
            self.db.update_pet(pet)
        except (ValueError, PetError) as err:
            self.warn("Cannot update pet", str(err))
            return
        self.notify(f"Updated {pet.name}; new fee PHP {pet.compute_fee():.2f}")
        self.clear_form()

    def on_delete(self):
        if self.selected_id is None:
            self.warn("Cannot delete", "Select a pet in the table first.")
            return
        if not self.confirm("Delete the selected pet record?"):
            return
        try:
            self.db.delete_pet(self.selected_id)
        except PetError as err:
            self.warn("Cannot delete pet", str(err))
            return
        self.notify("Pet record deleted.")
        self.clear_form()

    def on_adopt(self):
        if self.selected_id is None:
            self.warn("Cannot adopt", "Select a pet in the table first.")
            return
        try:
            fee = self.db.adopt_pet(self.selected_id, self.adopter_input.text(),
                                    self.contact_input.text())
        except PetError as err:
            self.warn("Cannot adopt pet", str(err))
            return
        QMessageBox.information(
            self, "Adoption receipt",
            f"{self.adopter_input.text().strip()} adopted pet ID {self.selected_id}.\n"
            f"Fee paid: PHP {fee:.2f}")
        self.notify("Adoption recorded.")
        self.adopter_input.clear()
        self.contact_input.clear()
        self.clear_form()

    def on_select(self):
        row = self.table.currentRow()
        if row < 0 or not self.table.selectedItems():
            self.selected_id = None
            return
        self.selected_id = int(self.table.item(row, 0).text())
        pet = self.db.get_pet(self.selected_id)
        if pet is None:
            return
        self.name_input.setText(pet.name)
        self.species_combo.setCurrentText(pet.SPECIES)
        self.age_input.setText(str(pet.age))
        self.tip_label.setText(f"Care tip: {pet.care_tip()}")   # polymorphic call

    def clear_form(self):
        self.name_input.clear()
        self.age_input.clear()
        self.species_combo.setCurrentIndex(0)
        self.tip_label.setText("")
        self.table.clearSelection()
        self.selected_id = None
        self.refresh_table()

    def refresh_table(self, *_):
        pets = self.db.get_pets(self.search_input.text())
        self.table.setRowCount(len(pets))
        for row, pet in enumerate(pets):
            values = (pet.pet_id, pet.name, pet.SPECIES, pet.age,
                      f"{pet.compute_fee():.2f}", pet.status)
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        history = self.db.get_adoptions()
        self.history_table.setRowCount(len(history))
        for row, record in enumerate(history):
            for col, value in enumerate(record):
                text = f"{value:.2f}" if col == 3 else str(value)
                self.history_table.setItem(row, col, QTableWidgetItem(text))
        total, adopted, fees = self.db.summary()
        self.summary_label.setText(
            f"Total: {total} | Available: {total - adopted} | "
            f"Adopted: {adopted} | Fees collected: PHP {fees:.2f}")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
