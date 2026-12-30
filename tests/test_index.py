"""Compare the fast path with the original full pattern scan."""
import json
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "liora-skill" / "scripts"))
import suggest


class IndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model = json.loads((root / "liora-skill/assets/guide-model.json").read_text(encoding="utf-8"))
        cls.fast = suggest.Router()
        cls.full = suggest.Router(model)

    def test_all_sets(self):
        count = 0
        self.assertIsInstance(self.fast.patterns, suggest._Index)
        for key in ("regression", "holdout", "transfer", "sealed-a", "sealed-b"):
            rows = json.loads((root / "tests/browser" / (key + ".json")).read_text(encoding="utf-8"))
            for row in rows:
                text = row["request"]
                self.assertEqual(suggest.features(text, self.fast.patterns),
                                 suggest.features(text, self.full.patterns), text)
                count += 1
        self.assertEqual(count, 1044)

    def test_edits(self):
        rng = random.Random(17)
        rows = json.loads((root / "tests/browser/regression.json").read_text(encoding="utf-8"))
        for _ in range(500):
            a, b = [rng.choice(rows)["request"] for i in range(2)]
            txt = a[:rng.randrange(len(a))] + rng.choice(["_"," ", "\n", "\U0001f4cd", "\u00a0"]) + b.swapcase()
            self.assertEqual(self.fast.rank(txt), self.full.rank(txt))

    def test_missing_index(self):
        with patch.object(suggest, "_Index", side_effect=FileNotFoundError) as make:
            cold = suggest.Router()
            make.assert_called_once()
        self.assertEqual(cold.rank("Create a video."), self.full.rank("Create a video."))


if __name__ == "__main__":
    unittest.main()
