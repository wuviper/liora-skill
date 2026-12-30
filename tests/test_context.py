"""Runtime invariants for local contextual ranking."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "liora-skill"
sys.path.insert(0, str(SKILL / "scripts"))
import suggest


class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.router = suggest.Router()

    def test_token_bounds(self):
        vocab = self.router.fusion["vocab"]
        seq = suggest._tokens("cloud " * 120 + " print", vocab)
        self.assertEqual(len(seq), 64)
        self.assertEqual(seq[0], 101)
        self.assertEqual(seq[-2:], [vocab["print"], 102])

    def test_context_responds_to_order(self):
        vocab = self.router.fusion["vocab"]
        first = suggest._tokens("review the plan then assign the tasks", vocab)
        second = suggest._tokens("assign the tasks then review the plan", vocab)
        a = suggest._infer(first)
        b = suggest._infer(second)
        self.assertEqual(len(a), 11)
        self.assertNotEqual(a, b)
        self.assertEqual(a, suggest._infer(first))

    def test_single_and_batch(self):
        tasks = ["Who will take over the front desk while we unload the van?",
                 "Which account is backed up by a dated picture of the truck?",
                 "Good night!", "", "Make the stock history into a table I can print."]
        result = subprocess.run([sys.executable, "-B", str(SKILL / "scripts/suggest.py"), "--batch"],
                                text=True, input="\n".join(tasks) + "\n", check=True, capture_output=True)
        self.assertEqual([json.loads(s)["guides"] for s in result.stdout.splitlines()],
                         [self.router.rank(t) for t in tasks])
