# Pet Adoption Record System – Technical Documentation (OOP, SQLite, PyQt)

## 1. Project Information

| Item | Details |
|---|---|
| **Project title** | Pet Adoption Record System |
| **Students** | Raymond Brylle Apurada, Samdria Calagos |
| **Course / Section** | CS 26 – Software Development Fundamentals / CS26L (3573) |
| **Examination** | Exam 3 (Weeks 6–7): Technical Documentation |
| **Submission date** | November 26, 2026 |
| **Python version** | Python 3.15.0 |
| **PyQt version** | PyQt6 6.12.1 |
| **Source file** | `pet_adoption_gui.py` (the whole application); `test_pet_system.py` (automated tests); `pets.db` (database, created on first run) |

---

## 2. System Overview and Objectives

### 2.1 Problem and users

A small animal shelter needs to keep track of the animals it houses, who adopted them, and how much each adoption fee was. On paper, records get lost, fees are computed by hand, and the same pet can be given away twice. The intended users are shelter staff and volunteers who are comfortable with a simple desktop form but not with databases.

### 2.2 Purpose

The application replaces the paper logbook with a desktop program. Staff add and edit pet records, search them, and record adoptions. Everything is stored in an SQLite database so it is kept between sessions.

### 2.3 Objectives

1. Model pets with Python classes (a base class and subclasses) so that fee rules and validation live in one place.
2. Store pets, adopters, and adoptions in an SQLite database with constraints, and provide create, read, update, and delete operations.
3. Record an adoption as a single all-or-nothing transaction that updates three tables.
4. Provide a PyQt window with a form, a table, and buttons, which shows clear messages for invalid input.
5. Verify the OOP and database logic with repeatable automated tests.

### 2.4 Input–Process–Output

| Input | Process | Output |
|---|---|---|
| Name, species, age typed in the form; adopter name and contact; button clicks; search text | Validate (in the `Pet` class), compute the fee, run SQL statements, update the status | Updated table, status-bar and pop-up messages, adoption receipt, adoption history, summary line |

### 2.5 Functional requirements and status

| ID | Requirement | Status |
|---|---|---|
| FR1 | Add a pet with an automatically computed fee | Implemented |
| FR2 | Show all pets in a table, filtered by a name search | Implemented |
| FR3 | Update the details of an available pet; the fee is recomputed | Implemented |
| FR4 | Delete a pet record that has no adoption | Implemented |
| FR5 | Adopt an available pet, recording the adopter, fee paid, and date | Implemented |
| FR6 | Refuse to adopt a pet twice | Implemented |
| FR7 | Show adoption history (pet, adopter, fee, date) | Implemented |
| FR8 | Show a summary: total, available, adopted, fees collected | Implemented |
| FR9 | Validate all input and show a message instead of crashing | Implemented |

**Planned enhancements (not implemented):** photos for each pet, printing the receipt, user login, exporting reports to CSV.

---

## 3. Functional Requirements and Workflow

### 3.1 Major functions

| Function / method | Where | What it does |
|---|---|---|
| `create_pet()` | OOP part | Chooses `Dog`, `Cat`, or `Pet` from the species text and builds the object (validates it). |
| `PetDatabase.add_pet / get_pets / get_pet / update_pet / delete_pet` | Database part | The CRUD operations. |
| `PetDatabase.adopt_pet()` | Database part | The adoption transaction. |
| `PetDatabase.get_adoptions()` / `summary()` | Database part | Join query for history; aggregate query for totals. |
| `MainWindow.on_add / on_update / on_delete / on_adopt / on_select` | GUI part | Event handlers (slots) connected to the buttons and table. |
| `MainWindow.refresh_table()` | GUI part | Reloads both tables and the summary from the database. |

### 3.2 Complete transaction: adopting a pet

1. The user clicks a row in the table. `on_select` reads the ID from column 0, loads the pet with `db.get_pet()`, fills the form, and shows the care tip.
2. The user types the adopter's name and contact and clicks **Adopt**. This triggers `on_adopt`.
3. `on_adopt` checks that a pet is selected; if not, it shows a warning.
4. `on_adopt` calls `db.adopt_pet(pet_id, name, contact)`.
5. `adopt_pet` checks that the name and contact are not empty, that the pet exists, and that its status is not already `Adopted`.
6. It looks for an adopter with the same contact; if none exists, it inserts a new row in `adopters`.
7. It inserts a row in `adoptions` (pet, adopter, fee paid, today's date).
8. It updates the pet's `status` to `Adopted`.
9. `commit()` saves the three changes together. If anything fails, `rollback()` undoes all of them and a `PetError` is raised.
10. Back in the GUI, a receipt pop-up is shown, the status bar confirms the adoption, the form is cleared, and `refresh_table()` updates the pet table, the history tab, and the summary line.

### 3.3 Validation and error presentation

All validation is done in the classes and the database layer, not scattered in the GUI. The GUI catches `ValueError` (bad input) and `PetError` (rule or database problem) and shows the message in a `QMessageBox.warning` pop-up. The program does not crash and the form keeps what the user typed so it can be corrected.

---

## 4. OOP Design

### 4.1 Classes, attributes, and methods

```text
            +----------------------------------+
            |  Pet  (base class, 'other')      |
            |  - _name, _age   (private)       |
            |  + pet_id, status                |
            |  + name, age  (validated props)  |
            |  + base_fee(), care_tip()        |
            |  + compute_fee()                 |
            +----------------+-----------------+
                  ^                    ^
         inherits |                    | inherits
          +-------+-----+      +-------+-----+
          |    Dog      |      |    Cat      |
          | base_fee()  |      | base_fee()  |
          | care_tip()  |      | care_tip()  |
          +-------------+      +-------------+

   PetDatabase  --creates/returns-->  Pet objects (via create_pet)
   MainWindow   --uses-->  PetDatabase, create_pet, PetError
```

| Class | Responsibility | Key attributes | Key methods |
|---|---|---|---|
| `Pet` | Represents any pet; validates its own data; computes the fee | `pet_id`, `status`, `_name`, `_age`, constants `SENIOR_AGE`, `SENIOR_DISCOUNT`, `MAX_AGE` | `name` and `age` properties, `base_fee()`, `care_tip()`, `compute_fee()`, `__str__()` |
| `Dog(Pet)` | A dog with its own fee and care tip | `SPECIES = "dog"` | overrides `base_fee()` and `care_tip()` |
| `Cat(Pet)` | A cat with its own fee and care tip | `SPECIES = "cat"` | overrides `base_fee()` and `care_tip()` |
| `PetError(Exception)` | Signals rule violations and database errors | – | – |
| `PetDatabase` | The only class that talks to SQLite | `conn` | `add_pet`, `get_pets`, `get_pet`, `update_pet`, `delete_pet`, `adopt_pet`, `get_adoptions`, `summary`, `close` |
| `MainWindow(QMainWindow)` | The window; connects widgets to the logic | `db`, `selected_id`, the input widgets and tables | `build_ui`, `on_add`, `on_update`, `on_delete`, `on_adopt`, `on_select`, `clear_form`, `refresh_table` |

`MainWindow` also uses the standard PyQt widget classes (`QLineEdit`, `QTableWidget`, and so on) as building blocks.

### 4.2 Objects and constructors

An **object** is one pet in memory. The constructor `__init__` stores the values through the validated properties, so an invalid object can never be created:

```python
def __init__(self, name, age, pet_id=None, status="Available"):
    self.pet_id = pet_id
    self.name = name        # goes through the property setter (validation)
    self.age = age          # goes through the property setter (validation)
    self.status = status
```

Objects are created by a small factory function so the GUI and database do not need to know which subclass to use:

```python
PET_CLASSES = {"dog": Dog, "cat": Cat, "other": Pet}

def create_pet(species, name, age, pet_id=None, status="Available"):
    try:
        pet_class = PET_CLASSES[str(species).strip().lower()]
    except KeyError:
        raise ValueError("Species must be dog, cat, or other.") from None
    return pet_class(name, age, pet_id, status)
```

### 4.3 Encapsulation, inheritance, and polymorphism

**Encapsulation.** The age is stored in the private-by-convention attribute `_age`. Outside code uses the `age` property, whose setter rejects bad values. This keeps the rule "0 to 30, whole number" in exactly one place.

```python
@age.setter
def age(self, value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError("Age must be a whole number.") from None
    if not 0 <= number <= self.MAX_AGE:
        raise ValueError(f"Age must be between 0 and {self.MAX_AGE}.")
    self._age = number
```

**Inheritance.** `Dog` and `Cat` inherit everything from `Pet` (the validation, `compute_fee`, `__str__`) and only supply what is different:

```python
class Dog(Pet):
    SPECIES = "dog"

    def base_fee(self):
        return 2000.0

    def care_tip(self):
        return "Needs daily walks and basic training."
```

**Polymorphism.** `compute_fee()` is written once in `Pet` and calls `self.base_fee()`. Which `base_fee()` runs depends on the object's real class. The GUI also calls `pet.care_tip()` on whatever pet is selected without checking its type:

```python
def compute_fee(self):
    fee = self.base_fee()
    if self._age >= self.SENIOR_AGE:
        fee -= fee * self.SENIOR_DISCOUNT
    return fee
```

```python
self.tip_label.setText(f"Care tip: {pet.care_tip()}")   # polymorphic call
```

Test T4 in Section 8 shows a `Dog`, a `Cat`, and a plain `Pet` giving different fees and tips through the same method calls.

### 4.4 How the classes collaborate (adding a pet)

`MainWindow.on_add` → `create_pet()` builds a `Dog`/`Cat`/`Pet` (validation happens here) → `PetDatabase.add_pet(pet)` asks the object for `pet.compute_fee()` and inserts the row → the window refreshes its table from `PetDatabase.get_pets()`, which turns each database row back into a `Pet` object.

---

## 5. SQLite Database Design

### 5.1 Tables and relationships

The database file is `pets.db`, created automatically in the program's folder.

```text
 pets (1) ───────────< adoptions >─────────── (1) adopters
  id PK               pet_id  FK → pets.id (UNIQUE)   id PK
  name                adopter_id FK → adopters.id      name
  species             fee_paid                         contact (UNIQUE)
  age                 adopted_on
  fee                 id PK
  status
```

A pet can be adopted at most once (`adoptions.pet_id` is `UNIQUE`). An adopter can adopt many pets, so one adopter row can appear in many `adoptions` rows.

```sql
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
```

| Table | Column | Type | Constraint / purpose |
|---|---|---|---|
| `pets` | `id` | INTEGER | Primary key, auto-numbered |
| | `name` | TEXT | Required |
| | `species` | TEXT | Must be `dog`, `cat`, or `other` |
| | `age` | INTEGER | 0 to 30 |
| | `fee` | REAL | Not negative; stored at the time of saving |
| | `status` | TEXT | `Available` (default) or `Adopted` |
| `adopters` | `id` | INTEGER | Primary key |
| | `name` | TEXT | Required |
| | `contact` | TEXT | Required and unique, so the same person is reused |
| `adoptions` | `id` | INTEGER | Primary key |
| | `pet_id` | INTEGER | Foreign key to `pets`; unique |
| | `adopter_id` | INTEGER | Foreign key to `adopters` |
| | `fee_paid` | REAL | Fee at the time of adoption |
| | `adopted_on` | TEXT | ISO date, for example `2026-11-26` |

The database enforces the same rules as the Python classes (species, age range, status values). This is deliberate: even if a bug or a different program writes to the file, bad data is still rejected.

### 5.2 CRUD operations and transactions

**Connection management.** `PetDatabase.__init__` opens one connection for the life of the window, runs `PRAGMA foreign_keys = ON` (SQLite leaves foreign-key checking **off** by default), and creates the tables if they do not exist. `close()` closes it. All SQL uses `?` placeholders, so user text is never joined into the SQL string.

| Operation | Method | SQL statement |
|---|---|---|
| **Create** | `add_pet(pet)` | `INSERT INTO pets (name, species, age, fee, status) VALUES (?, ?, ?, ?, ?)` |
| **Read** (list/search) | `get_pets(search)` | `SELECT id, name, species, age, status FROM pets WHERE name LIKE ? ORDER BY id` |
| **Read** (one) | `get_pet(id)` | `SELECT id, name, species, age, status FROM pets WHERE id = ?` |
| **Read** (join) | `get_adoptions()` | `SELECT p.name, a.name, a.contact, d.fee_paid, d.adopted_on FROM adoptions d JOIN pets p ON p.id = d.pet_id JOIN adopters a ON a.id = d.adopter_id` |
| **Update** | `update_pet(pet)` | `UPDATE pets SET name = ?, species = ?, age = ?, fee = ? WHERE id = ? AND status = 'Available'` |
| **Delete** | `delete_pet(id)` | `DELETE FROM pets WHERE id = ?` |

The simple operations use `with self.conn:`, which commits when the block succeeds and rolls back if an exception occurs:

```python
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
```

**Adoption transaction.** `adopt_pet` writes to three tables and must succeed or fail as a whole, so it calls `commit()` and `rollback()` explicitly:

```python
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
```

**Error handling.** `sqlite3.Error` is caught and converted into a `PetError` with a readable message. For `delete_pet`, `sqlite3.IntegrityError` is handled separately and reported as "Cannot delete: this pet has an adoption record." This is how the foreign key protects the history. Tests T8 and T9 check the delete rule and the rollback.

---

## 6. PyQt GUI Design and Integration

### 6.1 Screens

| Screen | Purpose |
|---|---|
| **Main window → "Pets" tab** | Add, update, delete, search, and adopt pets; view the table and the summary line. |
| **Main window → "Adoption History" tab** | Read-only table of all adoptions (a join of three tables). |
| **Message boxes** | Warnings for invalid input, a delete confirmation, and the adoption receipt. |

### 6.2 Controls and layout

| Control | Name in code | Purpose |
|---|---|---|
| `QLineEdit` | `search_input` | Live filtering of the table by name |
| `QLineEdit` | `name_input`, `age_input` | Pet name and age (text, validated by the `Pet` class) |
| `QComboBox` | `species_combo` | Choose `dog`, `cat`, or `other` (prevents a typo in species) |
| `QPushButton` | Add, Update, Delete, Clear, Adopt | Start each operation |
| `QTableWidget` | `table`, `history_table` | Display records; `table` is read-only and selects whole rows |
| `QLineEdit` | `adopter_input`, `contact_input` | Adopter details |
| `QLabel` | `tip_label`, `summary_label` | Care tip and shelter totals |
| `QTabWidget` | – | Separates the pets screen from the history screen |

Layouts are `QVBoxLayout` for the page, `QHBoxLayout` for rows of controls, and `QFormLayout` for the labeled form fields, so the window resizes sensibly.

### 6.3 Signals and slots

```python
self.search_input.textChanged.connect(self.refresh_table)
button.clicked.connect(slot)                  # Add, Update, Delete, Clear
adopt_button.clicked.connect(self.on_adopt)
self.table.itemSelectionChanged.connect(self.on_select)
```

| Signal | Slot (event handler) | Result |
|---|---|---|
| `search_input.textChanged` | `refresh_table` | Table is filtered as the user types |
| Add `clicked` | `on_add` | Creates and saves a pet |
| Update `clicked` | `on_update` | Saves changes to the selected pet |
| Delete `clicked` | `on_delete` | Deletes the selected pet after confirmation |
| Adopt `clicked` | `on_adopt` | Runs the adoption transaction |
| Clear `clicked` | `clear_form` | Empties the form and the selection |
| `table.itemSelectionChanged` | `on_select` | Loads the selected pet into the form |

### 6.4 Flow: user action → handler → logic → SQLite → feedback

```python
def on_add(self):
    try:
        pet = self.read_pet_from_form()       # business logic: create_pet() validates
        pet.pet_id = None
        self.db.add_pet(pet)                  # SQLite INSERT
    except (ValueError, PetError) as err:
        self.warn("Cannot add pet", str(err)) # GUI feedback for errors
        return
    self.notify(f"Saved {pet.name} (ID {pet.pet_id}), fee PHP {pet.compute_fee():.2f}")
    self.clear_form()                         # also refreshes the table
```

The handlers never contain SQL, and the database class never touches widgets. This separation makes the logic testable without opening a window (Section 8).

### 6.5 Input validation in the GUI

- Species comes from a drop-down, so only valid values can be chosen.
- Name and age are checked by the `Pet` properties; the resulting message is shown in a warning pop-up.
- Update, Delete, and Adopt show "Select a pet in the table first." if no row is selected.
- Delete asks for confirmation before removing a record.

### 6.6 Screenshots

The labeled screenshots are compiled in the separate PDF `CS26_Exam3_Apurada_Calagos.pdf` (Figures 1 to 14), taken from the running application and the terminal.

| Figure | What it shows | Related test |
|---|---|---|
| Fig. 1 | Pets tab on first launch (no records) | – |
| Fig. 2 | Adoption History tab on first launch | – |
| Fig. 3 | Three pets added; fees shown; status-bar confirmation; summary line | G1 |
| Fig. 4 | Warning pop-up for the invalid age `abc` | G2 |
| Fig. 5 | Row selected: form filled and care tip shown | G3 |
| Fig. 6 | Adopter name and contact entered for Buddy | G4 |
| Fig. 7 | Adoption receipt pop-up | G4 |
| Fig. 8 | After adoption: status Adopted and updated summary | G4 |
| Fig. 9 | Adoption History tab with the new record | G4 |
| Fig. 10 | Delete confirmation for an adopted pet | G5 |
| Fig. 11 | Delete refused: pet has an adoption record | G5 |
| Fig. 12 | Search box filtering the table | G6 |
| Fig. 13 | Terminal output of `test_pet_system.py -v`: 11 tests, OK | T1–T11 |
| Fig. 14 | Python and PyQt6 versions used | – |

---

## 7. Implemented Functions

Section 3.1 lists the functions and where they are. In short:

- **OOP layer** (`Pet`, `Dog`, `Cat`, `create_pet`): validation, fee rules, care tips.
- **Database layer** (`PetDatabase`): all SQL, transactions, error conversion.
- **GUI layer** (`MainWindow`): widgets and event handlers only.

The program is organized into these three layers within one file. The database layer uses the OOP layer, and the GUI layer uses both, but the OOP layer knows nothing about SQLite or PyQt.

---

## 8. Testing, Debugging, and Results

### 8.1 How the tests were run

The OOP and database tests are in `test_pet_system.py` (Python `unittest`). They use a temporary database file, so the real `pets.db` is never touched, and they call the same `PetDatabase` and `Pet` methods that the GUI handlers call. Run them with `python test_pet_system.py -v`. The results below are the output of that run on our own computer (Python 3.15.0, PyQt6 6.12.1): **11 tests ran, all passed** (Fig. 13).

The GUI tests (G1 to G6) were performed by hand on a Windows desktop by running `pet_adoption_gui.py`. The results in Section 8.3 are what was observed on screen, and the screenshots in the PDF are the evidence.

### 8.2 Automated tests (OOP and SQLite)

| ID | Feature | Input / precondition | Expected result | Actual result (observed) | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Create and read (objects, CRUD) | `create_pet("dog", "Buddy", "3")`, `add_pet`, then `get_pet` | Saved with ID 1; fee 2000.0; object is a `Dog` | `Buddy (dog, 3 yr)`, id=1, fee=2000.0, status Available | Pass | `test_pet_system.py` output |
| T2 | Encapsulation / invalid input | Ages `abc`, `2.5`, `31`, `-1`, empty; name of spaces; species `bird` | `ValueError` each time | "Age must be a whole number." for `abc`, `2.5`, empty; "Age must be between 0 and 30." for `31`, `-1`; empty name and bad species also rejected | Pass | Fig. 13 |
| T3 | Boundary ages and fee | Cat aged 0, 6, 7, 30 | 1500.0, 1500.0, 1125.0, 1125.0 | `{0: 1500.0, 6: 1500.0, 7: 1125.0, 30: 1125.0}` | Pass | Fig. 13 |
| T4 | Polymorphism | `Dog`, `Cat`, `Pet`, all age 2 | Fees 2000, 1500, 1000; three different care tips | Fees 2000.0, 1500.0, 1000.0; three different tips | Pass | Fig. 13 |
| T5 | Update | Cat "Milo", age 6 → change to "Milo Jr", age 8 | Row updated; fee recomputed to 1125.0 | `('Milo Jr', 8, 1125.0)` | Pass | Fig. 13 |
| T6 | Adoption transaction | Adopt a 3-year-old dog to "Ana Reyes" | Fee 2000.0; status Adopted; 1 adopter row and 1 adoption row; summary (1, 1, 2000.0) | Fee 2000.0; Adopted; counts [1, 1]; summary (1, 1, 2000.0); history row has today's date | Pass | Fig. 13 |
| T7 | Adopt twice | Adopt the same pet again with a different adopter | `PetError`; no extra rows | "This pet is already adopted."; counts still [1, 1] | Pass | Fig. 13 |
| T8 | Delete rules / foreign key | Delete an available pet; delete an adopted pet; delete ID 999 | First succeeds; second blocked by the foreign key; third "not found" | `PRAGMA foreign_keys` = 1; "Cannot delete: this pet has an adoption record."; "Pet not found."; only the adopted pet remains | Pass | Fig. 13 |
| T9 | Rollback | Drop the `adoptions` table, then try to adopt | `PetError`; the new adopter row is undone; pet stays Available | "Database error: no such table: adoptions"; adopters rows: 0; status: Available | Pass | Fig. 13 |
| T10 | Persistence and search | Add two pets, close and reopen the database file, search `mi` | Both pets still there; search returns only Mimi | `['Buddy', 'Mimi']` and `['Mimi']` | Pass | Fig. 13 |
| T11 | Parameterized SQL | Search for `x' OR '1'='1`; search `O'N` for a pet named `O'Neil` | No matches for the injection text; apostrophe name found; no data damaged | 0 matches; `["O'Neil"]`; both pets still in the table | Pass | Fig. 13 |

### 8.3 GUI tests (manual, on the running window)

| ID | Feature | Input / precondition | Expected result | Actual result (observed) | Status | Evidence |
|---|---|---|---|---|---|---|
| G1 | Add pet via the form | Add `Buddy` (dog, 3), `Mimi` (cat, 1), `Tom` (cat, 8) with **Add** | Rows appear with fees 2000.00, 1500.00, 1125.00; status bar confirms; summary updates | Three rows appeared with those fees, all Available; status bar showed "Saved Tom (ID 3), fee PHP 1125.00"; summary "Total: 3 \| Available: 3 \| Adopted: 0 \| Fees collected: PHP 0.00" | Pass | Fig. 3 |
| G2 | Invalid age | Name `Rex`, species dog, age `abc`, click **Add** | Warning pop-up; no row added; no crash | Pop-up "Cannot add pet: Age must be a whole number."; table still had 3 rows; the program kept running. (The value `31` was not captured in a screenshot.) | Pass | Fig. 4 |
| G3 | Select row | Click the row for `Tom` | Form fields filled; care tip shown | Form showed Tom, cat, 8; label "Care tip: Needs a litter box and scratching post." | Pass | Fig. 5 |
| G4 | Adopt via the form | Select Buddy; adopter `Ana Reyes`; contact `0900-000-0000`; click **Adopt** | Receipt pop-up; status Adopted; History tab has a new row; summary updates | Receipt "Ana Reyes adopted pet ID 1. Fee paid: PHP 2000.00"; Buddy's status became Adopted; summary "Available: 2 \| Adopted: 1 \| Fees collected: PHP 2000.00"; History row Buddy / Ana Reyes / 0900-000-0000 / 2000.00 / 2026-11-26; form cleared | Pass | Figs. 6–9 |
| G5 | Delete an adopted pet | Select Buddy, click **Delete**, answer **Yes** | Confirmation first; then a warning that the record cannot be deleted; record remains | Confirmation "Delete the selected pet record?" appeared; after Yes, warning "Cannot delete: this pet has an adoption record."; Buddy remained in the table as Adopted | Pass | Figs. 10, 11 |
| G6 | Search filter | Type `mi` in the search box | Only names containing "mi" are listed | Only `Mimi` (ID 2) was listed; the summary line still showed the totals for all pets | Pass | Fig. 12 |

### 8.4 Debugging and verification

**Investigation: is the foreign key really enforced?** SQLite does not enforce foreign keys unless `PRAGMA foreign_keys = ON` is run on every new connection. If that line were missing, deleting an adopted pet would silently succeed and leave an adoption record pointing at nothing, and nothing in the program would show an error.

What we checked: the test T8 reads back `PRAGMA foreign_keys` (it returned 1), deletes a pet that has an adoption record, and confirms that the delete is refused and the pet remains in the table.

What the evidence showed: with the pragma on, the delete is blocked by an `IntegrityError`, which `delete_pet` turns into the message "Cannot delete: this pet has an adoption record."

No defect was found by the 11 automated tests, so there is no failing automated test to report and no fix to retest. We are not claiming a bug that did not occur.

**Observation from the manual GUI run.** In test G6 (Fig. 12) the search box filtered the table to `Mimi`, but the form on top still showed the earlier values (`Buddy`, dog, 3) and the old care tip. The cause is in `refresh_table()`: it rebuilds the table, which clears the row selection, but it does not clear the form fields. The same thing shows in Fig. 11, where the form keeps `Buddy` after a refused delete (that one is intended, so the user can see which record was involved). Because `selected_id` is reset to `None` when the table is rebuilt, pressing **Update** or **Adopt** in that state shows "Select a pet in the table first." instead of changing the wrong record, so no data can be damaged. We did not change the code; this is recorded as a limitation (Section 9). A possible fix is to clear the form inside the search handler.

**Second verification: rollback.** T9 deliberately breaks the transaction half-way (the `adopters` insert succeeds, the `adoptions` insert fails) and then checks that the adopter row was undone and the pet stayed `Available`. This confirms that `rollback()` works as intended and that no partial adoption is left in the database.

---

## 9. Conclusion and Limitations

**Achieved.** The application uses classes with encapsulation, inheritance, and polymorphism; stores its data in a three-table SQLite database with constraints; supports create, read, update, and delete; records adoptions as an all-or-nothing transaction; and presents everything in a PyQt window that reports errors in messages instead of crashing. The OOP and database layers were tested automatically (11 tests passed).

**Limitations.**

- The GUI itself was tested by hand (G1 to G6); there are no automated tests for the window.
- Adopted pets are locked from editing by the SQL condition `status = 'Available'`; this rule is implemented, but no automated test covers it yet.
- Fees and species are fixed in the code, not editable by the user.
- There is no way to undo an adoption, and no login.
- Search filters by name only, and after a search the form can still show the values of a previously selected pet (see Section 8.4).

**Future enhancements (not yet implemented):** undo adoption, search by species and status, CSV export, pet photos, user accounts.

## 10. References

- Python Software Foundation. *sqlite3 – DB-API 2.0 interface for SQLite databases*. https://docs.python.org/3/library/sqlite3.html
- Python Software Foundation. *unittest – Unit testing framework*. https://docs.python.org/3/library/unittest.html
- Riverbank Computing. *PyQt documentation*. https://www.riverbankcomputing.com/static/Docs/PyQt6/
- SQLite. *Foreign Key Support*. https://www.sqlite.org/foreignkeys.html
- Course materials for CS 26 (Weeks 6–7).
