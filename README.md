# Pet Adoption Record System — GUI Edition

**Authors:** Raymond Brylle Apurada, Samdria Calagos

## Start in VS Code (Windows PowerShell)

Extract the ZIP, open the `pet-adoption-record-system` folder, and open Terminal → New Terminal. Run these commands in order:

```powershell
python -m pip install -r requirements.txt
python pet_adoption_gui.py
```

If `python` is not recognized, replace it with `py`. PyQt6 requires a compatible Python version and a desktop environment. The original console version can still be started with `python main.py` (no extra dependency).

The GUI reproduces Omaigha's native PyQt layout: Pets and Adoption History tabs, live name search, pet details form, Add/Update/Delete/Clear buttons, selectable records, care tips, adoption form and receipt, status bar, and summary. Both interfaces share the original `pets.csv`; do not run both at the same time because each loads records into memory. The CSV schema is unchanged, so contact and adoption date from the SQLite-based reference are not included. History is derived from existing adopter names and fees. No SQLite database is needed.

### Demo with separate records

```powershell
$env:PET_DATA_FILE = Join-Path $env:TEMP ("pet-demo-" + [guid]::NewGuid().ToString() + ".csv")
python pet_adoption_gui.py
```

Add Buddy (dog, 3), Milo (cat, 7), and Luna (other, 2). Search `MI`; clear the search, select Luna and update her age to 8; select Buddy, enter Ana Reyes and click Adopt. Check Adoption History and summary. To try a deletion, select an available pet, then click Delete and confirm. Try adopting Buddy again or entering age 31 to demonstrate validation. Close and reopen the GUI using the same terminal to demonstrate persistence.

### Automated tests

```powershell
python -m unittest discover -v
```

Includes the original 16 tests and 6 new integration tests for the GUI's CSV adapter. The Qt window itself requires a local GUI environment and was not launched in the packaging environment. The GUI saves through a copy of the records so a failed write does not change the displayed data.

New files: `pet_adoption_gui.py` (PyQt window), `pet_gui_model.py` (CSV adapter), `test_pet_gui_model.py` (adapter tests), `requirements.txt` (dependency).

---

## Original console project documentation

The following original documentation is retained for the CLI, CSV schema, and original tests.

# Pet Adoption Record System

CS26L – 2nd Laboratory Examination (Software Development)  
**Authors:** Raymond Brylle Apurada, Samdria Calagos

A console program that helps a small animal shelter keep its pet records. Staff can add, view, search, update, and delete pets, record adoptions, and see a summary. Records are saved in a CSV file so they are still there the next time the program runs.

## How to run

Requires Python 3.8 or newer. No extra packages are needed.

```bash
python main.py                  # start the program
python test_pet_adoption.py -v  # run the 16 automated tests
```

On Windows, if `python` is not recognized, use `py` or the full path of your Python.

The data is saved in `pets.csv` next to `main.py` (created on the first save).

## Features

| Menu | Feature |
|---|---|
| 1 | **Add** a pet (name, species, age); the ID and the adoption fee are automatic |
| 2 | **View** all pets in a table |
| 3 | **Search** pets by part of the name (not case-sensitive) |
| 4 | **Adopt** a pet (records the adopter; a pet cannot be adopted twice) |
| 5 | **Update** an available pet (press Enter to keep a value; the fee is recomputed) |
| 6 | **Delete** an available pet (adopted pets are kept as history) |
| 7 | **Summary**: total, available, adopted, fees collected |
| 8 | Exit |

**Fee rule:** dog PHP 2000, cat PHP 1500, other PHP 1000; pets aged 7 or older get 25% off.

## Project structure

```text
pet-adoption-record-system/
├── main.py                # menu and user interaction (the only module with input/print)
├── pet_logic.py           # rules: validation, fees, adopt/update/delete/search, summary
├── pet_storage.py         # file handling: load and save the CSV files
├── test_pet_adoption.py   # automated tests (unittest)
├── README.md
└── .gitignore
```

| Module | Responsibility | Imports |
|---|---|---|
| `main.py` | Shows the menu, reads input, prints results | `pet_logic`, `pet_storage` |
| `pet_logic.py` | All rules; no `input()`, `print()`, or file access, so each function is testable | – |
| `pet_storage.py` | The only code that opens files | `pet_logic` (to validate rows when loading), `csv`, `os` |

## Data structures

| Structure | Where | Why |
|---|---|---|
| **List** | `pets` – all records; also the result of `search_pets` | The number of pets grows, order is kept, and it is easy to loop over |
| **Tuple** | `SPECIES = ("dog", "cat", "other")`; `summarize()` returns `(total, available, adopted, fees)`; `load_pets()` returns `(pets, skipped_rows)` | Fixed choices, and several values returned together that should not change |
| **Dictionary** | Each pet is a dict (`pet["name"]`); `BASE_FEES` maps species to fee; `main()` maps menu choices to functions | Named fields and fast lookup by key |

```python
SPECIES = ("dog", "cat", "other")
BASE_FEES = {"dog": 2000.0, "cat": 1500.0, "other": 1000.0}
pet = {"id": 1, "name": "Buddy", "species": "dog", "age": 3, "fee": 2000.0, "adopter": ""}
```

## Functions

| Module | Function | Purpose | Returns |
|---|---|---|---|
| `pet_logic` | `validate_name / validate_species / validate_age` | Check one input; raise `ValueError` with a readable message | cleaned value |
| `pet_logic` | `compute_fee(species, age)` | Base fee minus 25% for seniors | `float` |
| `pet_logic` | `next_id(pets)`, `make_pet(...)` | Build new records | `int`, `dict` |
| `pet_logic` | `find_pet`, `search_pets` | Look up records | `dict`/`None`, `list` |
| `pet_logic` | `adopt_pet`, `update_pet`, `delete_pet` | Change records, enforcing the rules | `None` (raise `ValueError` if not allowed) |
| `pet_logic` | `summarize(pets)` | Totals | `tuple` |
| `pet_storage` | `load_pets(filename)` | Read the CSV | `(pets, skipped_rows)` |
| `pet_storage` | `save_pets(pets, filename)` | Write the CSV safely | `None` |
| `pet_storage` | `save_skipped(rows, filename)` | Keep unreadable rows | `None` |
| `main` | `ask(prompt, validator)` | One reusable "ask until valid" loop used for every prompt | validated value |
| `main` | `add_pet`, `adopt`, `update`, `delete`, `search`, `show_summary`, `print_table`, `main` | Menu actions | `None` |

## File handling

- **Files:** `pets.csv` (records; header `id,name,species,age,fee,adopter`) and `pets_skipped.csv` (rows that could not be loaded).
- **Modes:** `"r"` to load, `"w"` to save, `"a"` to append to the skipped-rows file. All use `with open(...)`.
- **Safe saving:** `save_pets` writes to `pets.csv.tmp` and then calls `os.replace`, so a failure half-way cannot leave a broken data file.
- **Update:** every add, adopt, update, and delete rewrites the file with the current list, so the file always matches the program.
- **Persistence:** yes, records are kept between runs (test T12).
- **Test setting:** the environment variable `PET_DATA_FILE` changes the data file path. The tests use it so your real data is never touched.

## Error handling

| Problem | Exception | What happens |
|---|---|---|
| Missing `pets.csv` (first run) | `FileNotFoundError` | Starts with an empty list |
| Row with wrong columns, non-number, bad species, duplicate ID | `ValueError` | Row is skipped, copied to `pets_skipped.csv`, and a warning is shown |
| Wrong header, unreadable file | `StorageError` (custom) | Program stops with a message and **does not overwrite** the file |
| Save fails (folder missing, file locked) | `OSError` → `StorageError` | Warning shown; the program keeps running with the data in memory |
| Bad name, species, age, or ID typed by the user | `ValueError` | Message shown and the question is asked again |
| Adopt twice, edit/delete an adopted pet, unknown ID | `ValueError` | Message shown; nothing changes |
| Unknown menu choice | – | "Invalid choice. Enter 1-8." |

Only specific exceptions are caught. There is no bare `except:`, so real programming errors still show a traceback.

## Testing

Run `python test_pet_adoption.py -v`. The results below are from our run of the final code: **16 tests, all passed** (Python 3.12).

| ID | Type | Scenario | Input | Expected | Actual | Status |
|---|---|---|---|---|---|---|
| T01 | Normal | Create a dog | `make_pet(1, "Buddy", "dog", 3)` | Fee 2000.0 | Fee 2000.0 | Pass |
| T02 | Boundary | Senior discount at the limit | Cat aged 0, 6, 7, 30 | 1500, 1500, 1125, 1125 | 1500.0, 1500.0, 1125.0, 1125.0 | Pass |
| T03 | Invalid | Bad age / name / species | `abc`, `2.5`, empty, `31`, `-1`; name of spaces; `bird` | `ValueError` each time | "age must be a whole number." (×3), "age must be between 0 and 30." (×2); name and species also rejected | Pass |
| T04 | Invalid | Adopt twice | Adopt Milo for Ana, then for Ben | Second attempt refused; summary `(1, 0, 1, 1500.0)` | "Milo was already adopted."; `(1, 0, 1, 1500.0)` | Pass |
| T05 | Normal / Invalid | Update, search, delete | Update Milo to age 8; search `MI`; delete an adopted pet, a missing ID, an available pet | Search finds both; first two deletes refused; third works | `['Milo Jr', 'Mimi']`; refused, refused; remaining IDs `[2]` | Pass |
| T06 | Boundary | ID after a gap / empty list | IDs 1 and 5; empty list | 6 and 1 | 6 and 1 | Pass |
| T07 | Failure | Data file missing | `load_pets` on a new path | `([], [])` | `([], [])` | Pass |
| T08 | Normal | Save and reload | Two pets, one adopted | Same data comes back; no `.tmp` file left | Identical records; no `.tmp` file | Pass |
| T09 | Failure | Malformed rows | File with `BAD,Row`, a non-numeric age, species `bird`, and a duplicate ID | Only the good row loads; 4 rows skipped and kept | `['Ok']`; 4 skipped; all 4 present in the skipped file | Pass |
| T10 | Failure | Wrong header / empty file | Header `a,b,c`; an empty file | `StorageError`; empty file gives `([], [])` | "pets.csv has an unexpected header: ['a', 'b', 'c']"; `([], [])` | Pass |
| T11 | Failure | Save to a folder that does not exist | `save_pets([], ".../no_such_folder/pets.csv")` | `StorageError` | "could not save pets.csv: [Errno 2] No such file or directory" | Pass |
| T12 | Normal | Full session, then a new run | Add Buddy and Old Tom, adopt Buddy, summary, exit; restart, view, search `tom` | "Saved Old Tom (ID 2), fee PHP 1125.00"; after restart 2 records, Buddy adopted | Same as expected | Pass |
| T13 | Invalid | Typing wrong things in the real menu | Menu `9`, `x`; empty name; species `bird`; age `abc`, `31`; ID `abc`, `99` | An error message each time; no crash | Eight messages shown; no traceback | Pass |
| T14 | Failure | Unreadable data file at start | File with a wrong header | "Cannot start"; file unchanged | "Cannot start: pets.csv has an unexpected header: ['wrong', 'header']"; file unchanged | Pass |
| T15 | Regression | Bad row followed by a save | `BAD,Row` in the file, add a pet | `BAD,Row` kept in `pets_skipped.csv` | `BAD,Row` kept; warning "1 malformed row(s) were skipped" | Pass |
| T16 | Normal / Invalid | Update and delete through the menu | Update Milo to age 8 (keep species), delete Zed, then use ID 99 for both | Fee 1125.00; file holds only Milo Jr; errors for ID 99 | "Updated Milo Jr; new fee PHP 1125.00"; "Pet record deleted."; two "no pet found" errors; file as expected | Pass |

## Debugging

**Problem found (first version of the program).** While testing a malformed data file, we noticed that the rows skipped at load time were not written back the next time the program saved. The file was rewritten from the list in memory, so the bad rows silently disappeared. We confirmed it by creating a file with a good row and the row `BAD,Row`, adding one pet, and reading the file again: `BAD,Row` was gone. The program did not crash, but data was lost.

**Correction.** `load_pets` now returns the skipped rows themselves, and `save_skipped` appends them to `pets_skipped.csv` before anything is saved. We also made a wrong header stop the program without touching the file, and made `save_pets` write a temporary file first.

**Retest.** Test T15 recreates the same situation and passes: `BAD,Row` is now in `pets_skipped.csv`. T09, T10, and T14 test the related cases. All 16 tests were run again after the change and passed.

## Limitations and possible improvements

- The shelter's fee rules and species list are fixed in `pet_logic.py`.
- Adopted pets cannot be edited, deleted, or un-adopted.
- There is no backup of `pets.csv`, and no import or export.
- Possible improvements: undo an adoption, sort and filter the table, and a simple report file.

## Acknowledgment

An AI assistant (Claude) was used to help write and test this project. We reviewed the code and are responsible for the submission.
