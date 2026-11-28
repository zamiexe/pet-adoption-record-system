"""pet_storage.py - saves and loads pet records using CSV files.

The only module that touches the disk.
"""
import csv
import os

import pet_logic

# The data file can be changed with an environment variable (used by the tests).
DEFAULT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pets.csv")
DATA_FILE = os.environ.get("PET_DATA_FILE", DEFAULT_FILE)
FIELDS = ["id", "name", "species", "age", "fee", "adopter"]


class StorageError(Exception):
    """Raised when the data file cannot be read or written safely."""


def skipped_file_for(filename):
    """Name of the file that keeps rows which could not be loaded."""
    base, extension = os.path.splitext(filename)
    return base + "_skipped" + extension


def _row_to_pet(row):
    """Convert one CSV row (list of text) to a pet dict. Raises ValueError if bad."""
    pet_id, name, species, age, fee, adopter = row   # ValueError if wrong length
    pet = {"id": int(pet_id),
           "name": pet_logic.validate_name(name),
           "species": pet_logic.validate_species(species),
           "age": pet_logic.validate_age(age),
           "fee": float(fee),
           "adopter": adopter.strip()}
    return pet


def load_pets(filename=DATA_FILE):
    """Return (pets, skipped_rows).

    - Missing file          -> ([], [])  (first run)
    - Row that cannot parse -> skipped, returned in skipped_rows, never lost
    - Wrong header          -> StorageError (the file is left untouched)
    """
    pets, skipped_rows, seen_ids = [], [], set()
    try:
        with open(filename, "r", newline="", encoding="utf-8") as file:
            reader = csv.reader(file)
            header = next(reader, None)
            if header is None:                      # completely empty file
                return pets, skipped_rows
            if header != FIELDS:
                raise StorageError(f"{os.path.basename(filename)} has an unexpected "
                                   f"header: {header}")
            for row in reader:
                if not row:
                    continue                        # ignore blank lines
                try:
                    pet = _row_to_pet(row)
                    if pet["id"] in seen_ids:
                        raise ValueError("duplicate id")
                except (ValueError, TypeError):
                    skipped_rows.append(row)
                    continue
                seen_ids.add(pet["id"])
                pets.append(pet)
    except FileNotFoundError:
        return [], []                               # first run: no file yet
    except (OSError, UnicodeDecodeError, csv.Error) as err:
        raise StorageError(f"could not read {os.path.basename(filename)}: {err}") from err
    return pets, skipped_rows


def save_skipped(rows, filename=DATA_FILE):
    """Append rows that could not be loaded to <name>_skipped.csv so no data is lost."""
    if not rows:
        return
    try:
        with open(skipped_file_for(filename), "a", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)
    except OSError as err:
        raise StorageError(f"could not write the skipped-rows file: {err}") from err


def save_pets(pets, filename=DATA_FILE):
    """Write all records. Writes a temp file first, then replaces the real file,
    so a crash half-way cannot leave a broken data file."""
    temp_name = filename + ".tmp"
    try:
        with open(temp_name, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(pets)
        os.replace(temp_name, filename)
    except OSError as err:
        raise StorageError(f"could not save {os.path.basename(filename)}: {err}") from err
