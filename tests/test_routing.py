"""Regression coverage and independent parity checks for task selection."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "liora-skill/scripts"))
try:
    import suggest
finally:
    sys.path.pop(0)


def cases(name):
    return json.loads((ROOT / "tests/browser" / (name + ".json")).read_text(encoding="utf-8"))


class OutcomeRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fast = suggest.Router()
        path = ROOT / "liora-skill/assets/guide-model.json"
        cls.scan = suggest.Router(json.loads(path.read_text(encoding="utf-8")))

    def test_regression_first_choice(self):
        count = 0
        for name in ("regression", "holdout", "transfer", "sealed-a", "sealed-b"):
            for i, row in enumerate(cases(name), 1):
                with self.subTest(group=name, row=i):
                    first = (self.fast.rank(row["request"]) or ["none"])[0]
                    self.assertEqual(first, row["expected"])
                count += 1
        self.assertEqual(count, 1044)

    def test_new_case_features(self):
        self.assertIsInstance(self.fast.patterns, suggest._Index)
        for name, n in (("targeted", 44), ("blind-general", 144), ("blind-pairs", 110)):
            data = cases(name)
            self.assertEqual(len(data), n)
            for row in data:
                msg = row["request"]
                self.assertEqual(suggest.features(msg, self.fast.patterns),
                                 suggest.features(msg, self.scan.patterns), msg)

    def test_similar_subjects(self):
        for label, msg in [
                ("engineering", "Update our importer to keep all nested arrays when converting records."),
                ("verification", "Verify that nested arrays survived the import."),
                ("delivery", "Create a blank workbook template and freeze the top row."),
                ("engineering", "My editor freezes on startup. Fix it.")]:
            self.assertEqual(self.fast.rank(msg)[:1], [label], msg)

    def test_advice_boundary(self):
        row = "I only want you to reflect back what I said. Please do not advise."
        self.assertEqual(self.fast.rank(row)[:1], ["evidence"])
        page = (ROOT / "liora-skill.html").read_text(encoding="utf-8")
        self.assertIn("stop before advice, diagnosis or questions", page)


if __name__ == "__main__":
    unittest.main()
