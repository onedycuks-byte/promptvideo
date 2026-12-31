import json
import unittest
from collections import Counter
from pathlib import Path


class KnowledgeScriptBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "data" / "knowledge_scripts.json"
        with path.open(encoding="utf-8") as handle:
            cls.bank = json.load(handle)["scripts"]

    def test_has_240_unique_scripts(self):
        self.assertEqual(len(self.bank), 240)
        self.assertEqual(len({item["id"] for item in self.bank}), 240)
        self.assertEqual(len({item["title"] for item in self.bank}), 240)

    def test_twelve_categories_with_twenty_scripts_each(self):
        counts = Counter(item["category"] for item in self.bank)
        self.assertEqual(len(counts), 12)
        self.assertTrue(all(count == 20 for count in counts.values()))

    def test_each_script_has_required_content(self):
        for item in self.bank:
            with self.subTest(script=item["id"]):
                self.assertTrue(item["title"].strip())
                self.assertGreaterEqual(len(item["narration"].split()), 5)
                self.assertEqual(len(item["captions"]), 4)
                self.assertTrue(all(caption.strip() for caption in item["captions"]))

    def test_four_slots_per_day_cover_unique_scripts(self):
        for day in range(60):
            indices = [(day * 4 + slot) % len(self.bank) for slot in range(4)]
            self.assertEqual(len(set(indices)), 4)
            if day < 59:
                next_indices = [((day + 1) * 4 + slot) % len(self.bank) for slot in range(4)]
                self.assertTrue(set(indices).isdisjoint(next_indices))


if __name__ == "__main__":
    unittest.main()
