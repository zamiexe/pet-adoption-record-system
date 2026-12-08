"""Automated tests for the OOP and SQLite layers (no window needed).
Run:  python test_pet_system.py -v
"""
import os
import sqlite3
import tempfile
import unittest

from pet_adoption_gui import (Cat, Dog, Pet, PetDatabase, PetError, create_pet)


class PetSystemTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "test_pets.db")
        self.db = PetDatabase(self.path)

    def tearDown(self):
        self.db.close()

    def test_t1_create_and_read_dog(self):
        pet = create_pet("dog", "Buddy", "3")
        new_id = self.db.add_pet(pet)
        saved = self.db.get_pet(new_id)
        print(f"\nT1: id={new_id}, {saved}, fee={saved.compute_fee()}, status={saved.status}")
        self.assertEqual((saved.name, saved.SPECIES, saved.age), ("Buddy", "dog", 3))
        self.assertEqual(saved.compute_fee(), 2000.0)
        self.assertIsInstance(saved, Dog)

    def test_t2_encapsulation_rejects_invalid(self):
        results = []
        for bad_age in ("abc", "2.5", "31", "-1", ""):
            with self.assertRaises(ValueError) as ctx:
                create_pet("cat", "Mimi", bad_age)
            results.append((bad_age, str(ctx.exception)))
        with self.assertRaises(ValueError):
            create_pet("cat", "   ", "2")
        with self.assertRaises(ValueError):
            create_pet("bird", "Tweety", "2")
        print("\nT2:", results)

    def test_t3_boundary_ages_and_fees(self):
        fees = {age: create_pet("cat", "C", age).compute_fee() for age in (0, 6, 7, 30)}
        print("\nT3:", fees)
        self.assertEqual(fees, {0: 1500.0, 6: 1500.0, 7: 1125.0, 30: 1125.0})

    def test_t4_polymorphism(self):
        pets = [Dog("Rex", 2), Cat("Tom", 2), Pet("Kiko", 2)]
        out = [(type(p).__name__, p.compute_fee(), p.care_tip()) for p in pets]
        print("\nT4:", out)
        self.assertEqual([o[1] for o in out], [2000.0, 1500.0, 1000.0])
        self.assertEqual(len({o[2] for o in out}), 3)

    def test_t5_update_recomputes_fee(self):
        pet_id = self.db.add_pet(create_pet("cat", "Milo", 6))
        self.db.update_pet(create_pet("cat", "Milo Jr", 8, pet_id=pet_id))
        row = self.db.conn.execute("SELECT name, age, fee FROM pets WHERE id=?", (pet_id,)).fetchone()
        print("\nT5:", row)
        self.assertEqual(row, ("Milo Jr", 8, 1125.0))

    def test_t6_adoption_transaction_success(self):
        pet_id = self.db.add_pet(create_pet("dog", "Buddy", 3))
        fee = self.db.adopt_pet(pet_id, "Ana Reyes", "0900-000-0000")
        status = self.db.get_pet(pet_id).status
        counts = [self.db.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("adopters", "adoptions")]
        print("\nT6:", fee, status, counts, self.db.get_adoptions(), self.db.summary())
        self.assertEqual((fee, status, counts), (2000.0, "Adopted", [1, 1]))
        self.assertEqual(self.db.summary(), (1, 1, 2000.0))

    def test_t7_double_adoption_rejected(self):
        pet_id = self.db.add_pet(create_pet("dog", "Buddy", 3))
        self.db.adopt_pet(pet_id, "Ana", "111")
        with self.assertRaises(PetError) as ctx:
            self.db.adopt_pet(pet_id, "Ben", "222")
        counts = [self.db.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("adopters", "adoptions")]
        print("\nT7:", ctx.exception, counts)
        self.assertEqual(counts, [1, 1])

    def test_t8_delete_rules(self):
        free_id = self.db.add_pet(create_pet("cat", "Free", 2))
        adopted_id = self.db.add_pet(create_pet("cat", "Taken", 2))
        self.db.adopt_pet(adopted_id, "Ana", "111")
        fk_flag = self.db.conn.execute("PRAGMA foreign_keys").fetchone()[0]
        self.db.delete_pet(free_id)
        with self.assertRaises(PetError) as ctx:
            self.db.delete_pet(adopted_id)
        with self.assertRaises(PetError) as ctx2:
            self.db.delete_pet(999)
        remaining = [p.name for p in self.db.get_pets()]
        print("\nT8: foreign_keys =", fk_flag, "|", ctx.exception, "|", ctx2.exception, "|", remaining)
        self.assertEqual(fk_flag, 1)
        self.assertEqual(remaining, ["Taken"])

    def test_t9_rollback_on_failure(self):
        pet_id = self.db.add_pet(create_pet("dog", "Buddy", 3))
        self.db.conn.execute("DROP TABLE adoptions")      # force a mid-transaction failure
        with self.assertRaises(PetError) as ctx:
            self.db.adopt_pet(pet_id, "Ana", "111")
        adopters = self.db.conn.execute("SELECT COUNT(*) FROM adopters").fetchone()[0]
        status = self.db.get_pet(pet_id).status
        print("\nT9:", ctx.exception, "| adopters rows:", adopters, "| status:", status)
        self.assertEqual((adopters, status), (0, "Available"))

    def test_t10_persistence_and_search(self):
        self.db.add_pet(create_pet("dog", "Buddy", 3))
        self.db.add_pet(create_pet("cat", "Mimi", 1))
        self.db.close()
        self.db = PetDatabase(self.path)                  # reopen the same file
        names = [p.name for p in self.db.get_pets()]
        found = [p.name for p in self.db.get_pets("mi")]
        print("\nT10:", names, found)
        self.assertEqual((names, found), (["Buddy", "Mimi"], ["Mimi"]))

    def test_t11_parameterized_query_blocks_injection(self):
        self.db.add_pet(create_pet("dog", "Buddy", 3))
        self.db.add_pet(create_pet("dog", "O'Neil", 3))
        hits = self.db.get_pets("x' OR '1'='1")
        apostrophe = [p.name for p in self.db.get_pets("O'N")]
        print("\nT11:", len(hits), apostrophe, self.db.summary()[0])
        self.assertEqual((len(hits), apostrophe), (0, ["O'Neil"]))


if __name__ == "__main__":
    unittest.main()
