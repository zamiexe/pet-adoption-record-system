"""pet_logic.py - business rules for the Pet Adoption Record System.

Contains no input() or print() calls and does no file access, so every
function here can be tested on its own.
"""

SPECIES = ("dog", "cat", "other")                            # tuple: fixed choices
BASE_FEES = {"dog": 2000.0, "cat": 1500.0, "other": 1000.0}  # dict: species -> fee (PHP)
SENIOR_AGE = 7           # pets this old or older get a discount
SENIOR_DISCOUNT = 0.25   # 25% off
MAX_AGE = 30


# ---------- validation (each raises ValueError with a readable message) ----------
def validate_name(text):
    """Return the stripped name; the name cannot be empty."""
    name = text.strip()
    if not name:
        raise ValueError("this field cannot be empty.")
    return name


def validate_species(text):
    """Return the lower-case species if it is one of SPECIES."""
    species = text.strip().lower()
    if species not in SPECIES:
        raise ValueError("species must be dog, cat, or other.")
    return species


def validate_age(text):
    """Return the age as an int from 0 to MAX_AGE."""
    try:
        age = int(text)
    except ValueError:
        raise ValueError("age must be a whole number.") from None
    if not 0 <= age <= MAX_AGE:
        raise ValueError(f"age must be between 0 and {MAX_AGE}.")
    return age


# ---------- records ----------
def compute_fee(species, age):
    """Return the adoption fee: base fee, minus 25% for senior pets."""
    fee = BASE_FEES[species]
    if age >= SENIOR_AGE:
        fee -= fee * SENIOR_DISCOUNT
    return fee


def next_id(pets):
    """Return the next unused ID (highest existing ID + 1)."""
    return max((pet["id"] for pet in pets), default=0) + 1


def make_pet(pet_id, name, species, age):
    """Build one pet record (a dictionary). An empty adopter means available."""
    return {"id": pet_id, "name": name, "species": species,
            "age": age, "fee": compute_fee(species, age), "adopter": ""}


def find_pet(pets, pet_id):
    """Return the pet with this ID, or None."""
    for pet in pets:
        if pet["id"] == pet_id:
            return pet
    return None


def search_pets(pets, text):
    """Return a new list of pets whose name contains text (case-insensitive)."""
    needle = text.strip().lower()
    return [pet for pet in pets if needle in pet["name"].lower()]


def adopt_pet(pet, adopter_name):
    """Mark an available pet as adopted. Raises ValueError if not allowed."""
    if pet["adopter"]:
        raise ValueError(f"{pet['name']} was already adopted.")
    pet["adopter"] = validate_name(adopter_name)


def update_pet(pet, name, species, age):
    """Change an available pet's details and recompute its fee."""
    if pet["adopter"]:
        raise ValueError("adopted pets cannot be edited.")
    pet["name"] = name
    pet["species"] = species
    pet["age"] = age
    pet["fee"] = compute_fee(species, age)


def delete_pet(pets, pet_id):
    """Remove an available pet from the list. Raises ValueError if not allowed."""
    pet = find_pet(pets, pet_id)
    if pet is None:
        raise ValueError("no pet found with that ID.")
    if pet["adopter"]:
        raise ValueError("adopted pets cannot be deleted (they are part of the history).")
    pets.remove(pet)


def summarize(pets):
    """Return a tuple: (total, available, adopted, fees_collected)."""
    adopted = [pet for pet in pets if pet["adopter"]]
    fees = sum(pet["fee"] for pet in adopted)
    return len(pets), len(pets) - len(adopted), len(adopted), fees
