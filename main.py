"""main.py - menu for the Pet Adoption Record System (run this file)."""
import pet_logic
import pet_storage

MENU = ("1.Add  2.View  3.Search  4.Adopt  5.Update  6.Delete  7.Summary  8.Exit")


def ask(prompt, validator):
    """Keep asking until validator(input) succeeds; return the validated value."""
    while True:
        try:
            return validator(input(prompt))
        except ValueError as err:
            print(f"  Error: {err}")


def validate_id(text):
    """Return text as an int ID, or raise ValueError."""
    try:
        return int(text)
    except ValueError:
        raise ValueError("ID must be a whole number.") from None


def ask_id(prompt="Enter pet ID: "):
    """Ask for a whole-number ID."""
    return ask(prompt, validate_id)


def save(pets):
    """Save to disk. A failed save is reported, but the program keeps running."""
    try:
        pet_storage.save_pets(pets)
    except pet_storage.StorageError as err:
        print(f"  Warning: {err}. Your changes are still in memory.")


def print_table(pets):
    if not pets:
        print("  No records to show.")
        return
    print(f"{'ID':<4}{'Name':<14}{'Species':<9}{'Age':<5}{'Fee':<10}Status")
    for pet in sorted(pets, key=lambda p: p["id"]):
        status = f"Adopted by {pet['adopter']}" if pet["adopter"] else "Available"
        print(f"{pet['id']:<4}{pet['name']:<14}{pet['species']:<9}{pet['age']:<5}"
              f"{pet['fee']:<10.2f}{status}")


def choose_pet(pets):
    """Ask for an ID and return that pet, or None (with a message) if not found."""
    pet = pet_logic.find_pet(pets, ask_id())
    if pet is None:
        print("  Error: no pet found with that ID.")
    return pet


def add_pet(pets):
    name = ask("Pet name: ", pet_logic.validate_name)
    species = ask("Species (dog/cat/other): ", pet_logic.validate_species)
    age = ask(f"Age in years (0-{pet_logic.MAX_AGE}): ", pet_logic.validate_age)
    pet = pet_logic.make_pet(pet_logic.next_id(pets), name, species, age)
    pets.append(pet)
    save(pets)
    print(f"  Saved {name} (ID {pet['id']}), fee PHP {pet['fee']:.2f}")


def search(pets):
    text = input("Search name: ")
    print_table(pet_logic.search_pets(pets, text))


def adopt(pets):
    pet = choose_pet(pets)
    if pet is None:
        return
    try:
        pet_logic.adopt_pet(pet, input("Adopter name: "))
    except ValueError as err:
        print(f"  Error: {err}")
        return
    save(pets)
    print(f"  {pet['name']} adopted by {pet['adopter']}. Fee: PHP {pet['fee']:.2f}")


def update(pets):
    pet = choose_pet(pets)
    if pet is None:
        return
    if pet["adopter"]:
        print("  Error: adopted pets cannot be edited.")
        return
    name = ask(f"New name [{pet['name']}]: ", lambda t: pet_logic.validate_name(t or pet["name"]))
    species = ask(f"New species [{pet['species']}]: ",
                  lambda t: pet_logic.validate_species(t or pet["species"]))
    age = ask(f"New age [{pet['age']}]: ",
              lambda t: pet_logic.validate_age(t or str(pet["age"])))
    pet_logic.update_pet(pet, name, species, age)
    save(pets)
    print(f"  Updated {name}; new fee PHP {pet['fee']:.2f}")


def delete(pets):
    try:
        pet_logic.delete_pet(pets, ask_id())
    except ValueError as err:
        print(f"  Error: {err}")
        return
    save(pets)
    print("  Pet record deleted.")


def show_summary(pets):
    total, available, adopted, fees = pet_logic.summarize(pets)
    print(f"  Total: {total} | Available: {available} | Adopted: {adopted} | "
          f"Fees collected: PHP {fees:.2f}")


def load_or_exit():
    """Load records; stop (without touching the file) if it is unreadable."""
    try:
        pets, skipped = pet_storage.load_pets()
        pet_storage.save_skipped(skipped)
    except pet_storage.StorageError as err:
        print(f"Cannot start: {err}")
        return None
    print(f"Loaded {len(pets)} record(s).")
    if skipped:
        print(f"Warning: {len(skipped)} malformed row(s) were skipped and copied to "
              f"{pet_storage.skipped_file_for(pet_storage.DATA_FILE)}.")
    return pets


def main():
    pets = load_or_exit()
    if pets is None:
        return
    actions = {"1": add_pet, "3": search, "4": adopt, "5": update, "6": delete,
               "7": show_summary}                        # dict: menu choice -> function
    while True:
        print("\n" + MENU)
        choice = input("Choose: ").strip()
        if choice == "8":
            print("Goodbye!")
            break
        if choice == "2":
            print_table(pets)
        elif choice in actions:
            actions[choice](pets)
        else:
            print("  Invalid choice. Enter 1-8.")


if __name__ == "__main__":
    main()
