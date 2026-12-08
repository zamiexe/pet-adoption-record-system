"""CSV-backed adapter for the PyQt interface. Reuses the original pet rules."""
from copy import deepcopy
import pet_logic as logic
import pet_storage as storage

CARE_TIPS = {'dog': 'Needs daily walks and basic training.',
             'cat': 'Needs a litter box and scratching post.',
             'other': 'Provide fresh water and a safe, clean shelter.'}

class PetRecords:
    def __init__(self, filename=None):
        self.filename = str(filename if filename is not None else storage.DATA_FILE)
        self.pets, skipped = storage.load_pets(self.filename)
        storage.save_skipped(skipped, self.filename)
        self.skipped_count = len(skipped)

    def get_pets(self, search=''):
        return sorted(logic.search_pets(self.pets, search), key=lambda pet: pet['id'])

    def get_pet(self, pet_id):
        pet = logic.find_pet(self.pets, pet_id)
        if pet is None:
            raise ValueError('no pet found with that ID.')
        return pet

    def get_adoptions(self):
        return [pet for pet in self.get_pets() if pet['adopter']]

    def summary(self):
        return logic.summarize(self.pets)

    def _commit(self, records):
        # Do not change the visible state if writing fails.
        storage.save_pets(records, self.filename)
        self.pets = records

    @staticmethod
    def _validate(name, species, age):
        return (logic.validate_name(name), logic.validate_species(species),
                logic.validate_age(age))

    def add_pet(self, name, species, age):
        name, species, age = self._validate(name, species, age)
        records = deepcopy(self.pets)
        pet = logic.make_pet(logic.next_id(records), name, species, age)
        records.append(pet)
        self._commit(records)
        return pet

    def update_pet(self, pet_id, name, species, age):
        self.get_pet(pet_id)
        name, species, age = self._validate(name, species, age)
        records = deepcopy(self.pets)
        pet = logic.find_pet(records, pet_id)
        logic.update_pet(pet, name, species, age)
        self._commit(records)
        return pet

    def delete_pet(self, pet_id):
        records = deepcopy(self.pets)
        logic.delete_pet(records, pet_id)
        self._commit(records)

    def adopt_pet(self, pet_id, adopter):
        self.get_pet(pet_id)
        records = deepcopy(self.pets)
        pet = logic.find_pet(records, pet_id)
        logic.adopt_pet(pet, adopter)
        self._commit(records)
        return pet
