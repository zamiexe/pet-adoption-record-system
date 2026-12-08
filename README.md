# Pet Adoption Record System

**Authors:** Raymond Brylle Apurada and Samdria Calagos  
**Course / Section:** CS 26 – Software Development Fundamentals / CS26L (3573)  
**Examination:** Exam 3 (Weeks 6–7): Technical Documentation

A desktop application for animal shelter staff and volunteers that manages pet records, computes adoption fees, records adopter details, and preserves adoption history using **Python OOP, SQLite, and PyQt6**.

## Installation and execution

Open the project folder in VS Code and run these commands in a terminal with a compatible Python installation:

```powershell
python -m pip install -r requirements.txt
python pet_adoption_gui.py
```

For Windows users with uv (including installations where `python` and `py` are not on PATH):

```powershell
uv venv --python 3.13
uv pip install -r requirements.txt
.\.venv\Scripts\python.exe pet_adoption_gui.py
```

If an existing compatible `.venv` is already set up, skip the creation step. The Exam 3 documentation reports Python 3.15.0 and PyQt6 6.12.1 as the versions used during the original demonstration. The commands above use Python 3.13 as a compatibility option.

Run the program from the project directory. `pets.db` is created automatically in the working directory on first launch. No external database server is required.

## Features

| Feature | Description |
|---|---|
| Add pet | Register name, species, and age; automatically calculate fee and ID |
| View and search | Display pets in a table with live name filtering |
| Update | Edit available pet records and recompute fees |
| Delete | Remove an unadopted pet after confirmation |
| Adopt | Record adopter name, contact, fee paid, and adoption date |
| Adoption history | View pet, adopter, contact, fee and date |
| Summary | Total, available, adopted and collected fees |
| Validation | Reject invalid inputs, duplicate adoptions and changes to protected records |

### Adoption fee rules

| Species | Regular fee | Senior fee (age 7 or older) |
|---|---:|---:|
| Dog | PHP 2,000.00 | PHP 1,500.00 |
| Cat | PHP 1,500.00 | PHP 1,125.00 |
| Other | PHP 1,000.00 | PHP 750.00 |

Ages must be whole numbers from 0 to 30. Senior pets receive a 25% discount.

## Project structure

```text
pet-adoption-record-system/
├── pet_adoption_gui.py                # OOP, SQLite and PyQt application
├── test_pet_system.py                 # 11 automated OOP/database tests
├── requirements.txt                   # PyQt6 dependency
├── CS26_Exam3_Apurada_Calagos.md        # Technical documentation
├── README.md
├── .gitignore
└── pets.db                            # Generated locally; not committed
```

The Exam 3 GUI uses SQLite, not the CSV storage from Exam 2. Any older console files retained in the GitHub repository are legacy Exam 2 files and are not used by `pet_adoption_gui.py`. Existing CSV records are not automatically migrated to SQLite.

## OOP design

| Class / function | Responsibility |
|---|---|
| `Pet` | Base class with validated `name` and `age` properties, fee calculation, care tip |
| `Dog(Pet)` | Overrides base fee and care tip for dogs |
| `Cat(Pet)` | Overrides base fee and care tip for cats |
| `create_pet()` | Factory that creates the appropriate pet object |
| `PetError` | Custom exception for business and database errors |
| `PetDatabase` | SQLite CRUD operations, adoption transactions, search, summary and history |
| `MainWindow(QMainWindow)` | PyQt interface and event handlers |

**Encapsulation:** `name` and `age` use validated properties.  
**Inheritance:** `Dog` and `Cat` inherit shared behavior from `Pet`.  
**Polymorphism:** `compute_fee()` calls the appropriate `base_fee()` implementation; the GUI displays the appropriate `care_tip()`.

## SQLite database

| Table | Main fields |
|---|---|
| `pets` | `id`, `name`, `species`, `age`, `fee`, `status` |
| `adopters` | `id`, `name`, `contact` (unique) |
| `adoptions` | `id`, `pet_id` (unique foreign key), `adopter_id` (foreign key), `fee_paid`, `adopted_on` |

The adoption table links a pet to an adopter. A pet may be adopted only once; an adopter may adopt multiple pets. Foreign key enforcement is enabled through `PRAGMA foreign_keys = ON`. SQL statements use parameterized queries.

An adoption is an all-or-nothing transaction: the adopter is found or created, an adoption record is inserted, and the pet status is updated. On failure, the transaction rolls back.

## Graphical interface

- **Pets tab:** pet form, live search, record table, Add / Update / Delete / Clear buttons, care tip, adopter name and contact, Adopt button, and summary.
- **Adoption History tab:** read-only history of adoptions.
- **Message boxes:** input warnings, delete confirmation and adoption receipt.

## Demonstration

Use a fresh local database if you want the same starting conditions as the documented demonstration. Do not delete an existing database that contains important records.

| Step | Action | Expected result |
|---|---|---|
| 1 | Add Buddy (dog, 3), Mimi (cat, 1), Tom (cat, 8) | Fees: 2000, 1500, 1125; all available |
| 2 | Add Rex with age `abc` | Validation warning; no new record |
| 3 | Select Tom | Form fills in and displays the cat care tip |
| 4 | Select Buddy; enter Ana Reyes and `0900-000-0000`; click Adopt | Receipt, adopted status, history row with date |
| 5 | Try to delete Buddy and confirm | Deletion refused; adoption history protected |
| 6 | Search `mi` | Mimi is the matching row; summary still shows all records |
| 7 | Restart the application | Saved records persist |

## Automated testing

```powershell
python test_pet_system.py -v
```

Or with the Windows virtual environment:

```powershell
.\.venv\Scripts\python.exe test_pet_system.py -v
```

The tests use temporary SQLite databases, not the live `pets.db`.

| Test | Scenario |
|---|---|
| T1 | Create and read a dog |
| T2 | Encapsulation and invalid inputs |
| T3 | Boundary ages and senior fee |
| T4 | Inheritance and polymorphism |
| T5 | Update and recompute fee |
| T6 | Successful adoption transaction |
| T7 | Duplicate adoption prevention |
| T8 | Delete rules and foreign keys |
| T9 | Rollback on database failure |
| T10 | Persistence and search |
| T11 | Parameterized SQL and apostrophes in names |

The Exam 3 technical documentation reports **11 automated tests passed** and six manual GUI tests (G1–G6). The GUI tests are described in the technical documentation; the separate screenshot PDF is not included in this package.

## Limitations and future improvements

- Fixed species and fee rules.
- No undo adoption or user login.
- Search by name only; a previous form value may remain visible after filtering.
- No automated Qt window tests; the 11 automated tests cover the OOP and database layers.
- Planned enhancements include photos, receipt printing, CSV export and additional filters.

## Technical documentation

See [CS26_Exam3_Apurada_Calagos.md](CS26_Exam3_Apurada_Calagos.md) for the detailed system design, class diagram, database schema, workflows, test cases, debugging observations and limitations.

## References

- [Python sqlite3 documentation](https://docs.python.org/3/library/sqlite3.html)
- [Python unittest documentation](https://docs.python.org/3/library/unittest.html)
- [PyQt6 documentation](https://www.riverbankcomputing.com/static/Docs/PyQt6/)
- [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html)
- CS 26 course materials (Weeks 6–7)
