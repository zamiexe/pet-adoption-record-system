"""Integration tests for the GUI's CSV adapter (no Qt installation required)."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pet_storage
from pet_gui_model import PetRecords

class TestGuiModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'pets.csv'
        self.records = PetRecords(self.path)

    def test_full_flow_and_reload(self):
        buddy = self.records.add_pet('Buddy', 'dog', '3')
        milo = self.records.add_pet('Milo', 'cat', '7')
        luna = self.records.add_pet('Luna', 'other', '2')
        self.assertEqual((buddy['fee'], milo['fee']), (2000, 1125))
        self.assertEqual(self.records.get_pets('MI'), [milo])
        self.assertEqual(self.records.update_pet(luna['id'], 'Luna Jr', 'cat', '8')['fee'], 1125)
        self.records.adopt_pet(buddy['id'], 'Ana Reyes')
        self.records.delete_pet(luna['id'])
        self.assertEqual(self.records.summary(), (2, 1, 1, 2000))
        reopened = PetRecords(self.path)
        self.assertEqual(reopened.get_pets(), self.records.get_pets())
        self.assertEqual(reopened.get_adoptions()[0]['adopter'], 'Ana Reyes')

    def test_validation(self):
        for fields in [('', 'dog', '3'), ('Max', 'bird', '3'), ('Max', 'cat', '31'), ('Max', 'cat', 'abc')]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.records.add_pet(*fields)
        self.assertEqual(self.records.get_pets(), [])
        self.assertFalse(self.path.exists())

    def test_adoption_lock(self):
        pet = self.records.add_pet('Buddy', 'dog', '3')
        i = pet['id']
        with self.assertRaises(ValueError):
            self.records.adopt_pet(i, ' ')
        self.records.adopt_pet(i, 'Ana')
        for action in (lambda: self.records.adopt_pet(i, 'Ben'),
                       lambda: self.records.update_pet(i, 'New', 'dog', '4'),
                       lambda: self.records.delete_pet(i)):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(self.records.get_pet(i)['adopter'], 'Ana')

    def test_save_failure_rolls_back(self):
        self.records.add_pet('Buddy', 'dog', '3')
        with patch('pet_storage.save_pets', side_effect=pet_storage.StorageError('write failed')):
            with self.assertRaises(pet_storage.StorageError):
                self.records.adopt_pet(1, 'Ana')
        self.assertEqual(self.records.get_pet(1)['adopter'], '')
        self.assertEqual(PetRecords(self.path).get_pet(1)['adopter'], '')

    def test_bad_rows_preserved(self):
        self.path.write_text('id,name,species,age,fee,adopter\nBAD,Row\n', encoding='utf-8')
        records = PetRecords(self.path)
        self.assertEqual(records.skipped_count, 1)
        records.add_pet('Buddy', 'dog', '3')
        self.assertIn('BAD,Row', Path(pet_storage.skipped_file_for(str(self.path))).read_text())

    def test_wrong_header_unchanged(self):
        self.path.write_text('wrong,header\n', encoding='utf-8')
        with self.assertRaises(pet_storage.StorageError):
            PetRecords(self.path)
        self.assertEqual(self.path.read_text(), 'wrong,header\n')

if __name__ == '__main__':
    unittest.main()
