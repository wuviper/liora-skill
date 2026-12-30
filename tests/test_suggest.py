"""Local guide selection, user intent and abstention."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "liora-skill/scripts/suggest.py"
SPEC = importlib.util.spec_from_file_location("suggest", SCRIPT)
suggest = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(suggest)


class GuideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.router = suggest.Router()

    def test_empty_and_unsupported(self):
        for text in ("", "   ", "Hello!", "Can you help me?", "1234", "\u2600" * 6000):
            self.assertEqual(self.router.rank(text), [], text[:16])

    def test_outcome_over_subject(self):
        pairs = [
            ("Write an email about the video.", "communication"),
            ("Create a video about writing an email.", "production"),
            ("Write a script to send emails.", "engineering"),
            ("Write an email explaining the total cost.", "communication"),
            ("Calculate shipping costs.", "analysis"),
            ("Generate a PDF of the project plan.", "delivery"),
            ("Show me a fair comparison of two designs.", "experiments"),
            ("Debug my Python function.", "engineering"),
            ("Unit tests", "verification"),
            ("Catch up", "continuity"),
            ("Who owns the approval process across teams?", "coordination"),
            ("Help me choose a train time.", "decisions"),
            ("Fact-check the conflicting reports.", "evidence")
        ]
        for text, label in pairs:
            with self.subTest(text=text):
                self.assertEqual(self.router.rank(text)[:1], [label])

    def test_options(self):
        self.assertEqual(self.router.rank("Write an email about the video."),
                         ["communication", "production"])
        self.assertEqual(self.router.rank("video"), ["production"])

    def test_repeated_words(self):
        self.assertEqual(self.router.rank("benchmark " * 900), ["experiments"])

    def test_bounds(self):
        message = "video " + "\U0001f308" * 1800 + " calculate " + "z" * 1500 + " video"
        short = suggest.scope(message)
        self.assertLessEqual(len(short.encode("utf-16-le")), 8194)
        self.assertNotIn("calculate", short)
        self.assertTrue(short.endswith(" video"))
        self.assertEqual(self.router.rank(message)[:1], ["production"])

    def test_from_another_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = subprocess.run(
                [sys.executable, "-B", str(SCRIPT)], input="Video. Ref 38910482",
                text=True, capture_output=True, check=True, cwd=tmp)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            self.assertFalse(res.stderr)
            self.assertNotIn("38910482", res.stdout)
            self.assertEqual(json.loads(res.stdout)["guides"][:1], ["production"])

    def test_model_matches_page_and_references(self):
        model = json.loads((ROOT / "liora-skill/assets/guide-model.json").read_text())
        line = next(s for s in (ROOT / "liora-skill.html").read_text().splitlines()
                    if s.startswith("const guideModel="))
        other = json.loads(line.split("=", 1)[1][:-1])
        self.assertEqual(model, other)
        self.assertEqual(list(other["patterns"]), self.router.labels)
        self.assertEqual(len(self.router.labels), 11)
        for label in self.router.labels:
            self.assertTrue((ROOT / "liora-skill/references" / (label + ".md")).is_file())
        for row in self.router.weights.values():
            self.assertEqual(len(row), len(self.router.labels))
            self.assertTrue(all(isinstance(x, int) for x in row))


if __name__ == "__main__":
    unittest.main()
