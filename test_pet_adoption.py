"""Automated tests. Run:  python test_pet_adoption.py -v

Covers the rules (pet_logic), the file handling (pet_storage) and the whole
program through its menu (main.py, run as a separate process).
"""
import os
import subprocess
import sys
import tempfile
import unittest

import pet_logic
import pet_storage

HERE = os.path.dirname(os.path.abspath(__file__))
HEADER = "id,name,species,age,fee,adopter\n"


def run_program(inputs, data_file):
    """Run main.py with the given menu inputs; return its printed output."""
    env = dict(os.environ, PET_DATA_FILE=data_file)
    result = subprocess.run([sys.executable, os.path.join(HERE, "main.py")],
                            input="\n".join(inputs) + "\n", capture_output=True,
                            text=True, env=env, cwd=HERE)
    return result.stdout, result.stderr


class LogicTests(unittest.TestCase):
    def test_t01_normal_fee(self):
        pet = pet_logic.make_pet(1, "Buddy", "dog", 3)
        print("\nT01:", pet)
        self.assertEqual(pet["fee"], 2000.0)

    def test_t02_boundary_senior_discount(self):
        fees = {age: pet_logic.compute_fee("cat", age) for age in (0, 6, 7, 30)}
        print("\nT02:", fees)
        self.assertEqual(fees, {0: 1500.0, 6: 1500.0, 7: 1125.0, 30: 1125.0})

    def test_t03_invalid_inputs(self):
        errors = []
        for bad in ("abc", "2.5", "", "31", "-1"):
            with self.assertRaises(ValueError) as ctx:
                pet_logic.validate_age(bad)
            errors.append((bad, str(ctx.exception)))
        with self.assertRaises(ValueError):
            pet_logic.validate_species("bird")
        with self.assertRaises(ValueError):
            pet_logic.validate_name("   ")
        print("\nT03:", errors)

    def test_t04_adopt_rules(self):
        pets = [pet_logic.make_pet(1, "Milo", "cat", 2)]
        pet_logic.adopt_pet(pets[0], "Ana")
        with self.assertRaises(ValueError) as ctx:
            pet_logic.adopt_pet(pets[0], "Ben")
        summary = pet_logic.summarize(pets)
        print("\nT04:", ctx.exception, summary)
        self.assertEqual(summary, (1, 0, 1, 1500.0))

    def test_t05_update_delete_search(self):
        pets = [pet_logic.make_pet(1, "Milo", "cat", 6), pet_logic.make_pet(2, "Mimi", "cat", 1)]
        pet_logic.update_pet(pets[0], "Milo Jr", "cat", 8)
        found = [p["name"] for p in pet_logic.search_pets(pets, "MI")]
        pet_logic.adopt_pet(pets[1], "Ana")
        with self.assertRaises(ValueError):
            pet_logic.delete_pet(pets, 2)          # adopted: blocked
        with self.assertRaises(ValueError):
            pet_logic.delete_pet(pets, 99)         # missing
        pet_logic.delete_pet(pets, 1)              # available: allowed
        print("\nT05:", found, pets)
        self.assertEqual(found, ["Milo Jr", "Mimi"])
        self.assertEqual([p["id"] for p in pets], [2])

    def test_t06_next_id_after_gap(self):
        pets = [pet_logic.make_pet(1, "A", "dog", 1), pet_logic.make_pet(5, "B", "dog", 1)]
        print("\nT06:", pet_logic.next_id(pets), pet_logic.next_id([]))
        self.assertEqual((pet_logic.next_id(pets), pet_logic.next_id([])), (6, 1))


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "pets.csv")

    def test_t07_missing_file(self):
        result = pet_storage.load_pets(self.path)
        print("\nT07:", result)
        self.assertEqual(result, ([], []))

    def test_t08_save_and_reload(self):
        pets = [pet_logic.make_pet(1, "Buddy", "dog", 3), pet_logic.make_pet(2, "Mimi", "cat", 1)]
        pet_logic.adopt_pet(pets[0], "Ana Reyes")
        pet_storage.save_pets(pets, self.path)
        loaded, skipped = pet_storage.load_pets(self.path)
        print("\nT08:", loaded, skipped, "temp file left:", os.path.exists(self.path + ".tmp"))
        self.assertEqual(loaded, pets)
        self.assertFalse(os.path.exists(self.path + ".tmp"))

    def test_t09_malformed_rows_are_kept_not_lost(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(HEADER + "1,Ok,cat,2,1500.0,\nBAD,Row\n2,Zed,dog,notanumber,2000.0,\n"
                    "3,Bob,bird,2,1000.0,\n1,Dup,cat,2,1500.0,\n")
        loaded, skipped = pet_storage.load_pets(self.path)
        pet_storage.save_skipped(skipped, self.path)
        with open(pet_storage.skipped_file_for(self.path), encoding="utf-8") as f:
            kept = f.read().splitlines()
        print("\nT09:", [p["name"] for p in loaded], "skipped:", len(skipped), "kept:", kept)
        self.assertEqual([p["name"] for p in loaded], ["Ok"])
        self.assertEqual(len(skipped), 4)
        self.assertEqual(len(kept), 4)

    def test_t10_bad_header_and_empty_file(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("a,b,c\n1,2,3\n")
        with self.assertRaises(pet_storage.StorageError) as ctx:
            pet_storage.load_pets(self.path)
        open(self.path, "w").close()
        empty = pet_storage.load_pets(self.path)
        print("\nT10:", ctx.exception, "| empty file ->", empty)
        self.assertEqual(empty, ([], []))

    def test_t11_save_failure_is_reported(self):
        bad_path = os.path.join(self.dir, "no_such_folder", "pets.csv")
        with self.assertRaises(pet_storage.StorageError) as ctx:
            pet_storage.save_pets([], bad_path)
        print("\nT11:", ctx.exception)


class ProgramTests(unittest.TestCase):
    """End-to-end: type into the real menu, then inspect the output and the file."""
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "pets.csv")

    def test_t12_full_session_and_persistence(self):
        out1, err1 = run_program(["1", "Buddy", "dog", "3", "1", "Old Tom", "cat", "7",
                                  "4", "1", "Ana", "7", "8"], self.path)
        out2, err2 = run_program(["2", "3", "tom", "8"], self.path)
        print("\nT12 (run 1):\n" + "\n".join(l for l in out1.splitlines() if l.strip() and not l.startswith("1.Add")))
        print("T12 (run 2, new process):\n" + "\n".join(l for l in out2.splitlines() if l.strip() and not l.startswith("1.Add")))
        self.assertEqual((err1, err2), ("", ""))
        self.assertIn("Saved Old Tom (ID 2), fee PHP 1125.00", out1)
        self.assertIn("Buddy adopted by Ana", out1)
        self.assertIn("Loaded 2 record(s).", out2)
        self.assertIn("Adopted by Ana", out2)

    def test_t13_invalid_menu_and_prompts_do_not_crash(self):
        out, err = run_program(["9", "x", "1", "", "Rex", "bird", "dog", "abc", "31", "4", "4",
                                "abc", "99", "8"], self.path)
        print("\nT13 errors:", [l.strip() for l in out.splitlines() if "Error" in l or "Invalid" in l])
        self.assertEqual(err, "")
        self.assertEqual(out.count("Invalid choice"), 2)
        self.assertIn("Saved Rex (ID 1)", out)
        self.assertIn("ID must be a whole number.", out)
        self.assertIn("no pet found with that ID.", out)

    def test_t14_unreadable_file_stops_without_overwriting(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("wrong,header\n1,2\n")
        out, err = run_program(["1", "A", "dog", "1", "8"], self.path)
        with open(self.path, encoding="utf-8") as f:
            content = f.read()
        print("\nT14:", out.strip(), "| file unchanged:", content == "wrong,header\n1,2\n")
        self.assertIn("Cannot start", out)
        self.assertEqual(content, "wrong,header\n1,2\n")

    def test_t15_malformed_rows_preserved_after_save(self):
        """Regression test for the data-loss bug found in the first version."""
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(HEADER + "1,Ok,cat,2,1500.0,\nBAD,Row\n")
        out, err = run_program(["1", "New", "cat", "1", "8"], self.path)
        with open(pet_storage.skipped_file_for(self.path), encoding="utf-8") as f:
            kept = f.read().strip()
        with open(self.path, encoding="utf-8") as f:
            main_file = f.read()
        print("\nT15:", [l for l in out.splitlines() if "Warning" in l], "| skipped file:", repr(kept))
        self.assertEqual(kept, "BAD,Row")
        self.assertNotIn("BAD", main_file)
        self.assertIn("1 malformed row(s)", out)

    def test_t16_update_and_delete_through_menu(self):
        out, err = run_program(["1", "Milo", "cat", "6",            # ID 1, fee 1500
                                "1", "Zed", "dog", "2",              # ID 2
                                "5", "1", "Milo Jr", "", "8",        # keep species, age 8 -> 1125
                                "6", "2",                            # delete Zed
                                "5", "99", "6", "99", "2", "8"], self.path)
        with open(self.path, encoding="utf-8") as f:
            saved = f.read().splitlines()
        print("\nT16:", [l.strip() for l in out.splitlines() if "Updated" in l or "deleted" in l or "Error" in l], "| file:", saved)
        self.assertEqual(err, "")
        self.assertIn("Updated Milo Jr; new fee PHP 1125.00", out)
        self.assertIn("Pet record deleted.", out)
        self.assertEqual(saved, ["id,name,species,age,fee,adopter", "1,Milo Jr,cat,8,1125.0,"])


if __name__ == "__main__":
    unittest.main()
