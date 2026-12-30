"""Cases where two requests share a topic and need different checks."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("liora-skill_selection", ROOT / "liora-skill/scripts/suggest.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class Outcomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.router = module.Router()

    def check_pairs(self, tasks):
        for label, request in tasks:
            with self.subTest(text=request):
                self.assertEqual(self.router.rank(request)[:1], [label])

    def test_date_and_provenance(self):
        self.check_pairs([
            ("decisions", "Find the earliest available train for my visit to the gallery."),
            ("evidence", "Find the earliest written mention of the gallery in the archives."),
            ("evidence", "Where did the story of the phantom train come from? How much of it is true?"),
            ("analysis", "How much did the train tickets cost per person?")
        ])

    def test_change_and_check(self):
        self.check_pairs([
            ("engineering", "The booking app keeps freezing when I change the language. Fix it."),
            ("verification", "Verify that every record survived the transfer without missing fields."),
            ("coordination", "Assign duties for the move and tell each team who takes over.")
        ])

    def test_reader_and_decision_maker(self):
        self.check_pairs([
            ("decisions", "Should I buy this adventure book or borrow it?"),
            ("production", "Build a branching adventure where players pick their own route."),
            ("continuity", "Get independent interpretations of the poem and combine their findings."),
            ("experiments", "Design a controlled comparison of the two plans without changing the budget.")
        ])

    def test_limits_and_manual_help(self):
        for vague in ["Can you help me?", "I have a question.", "Hello!"]:
            self.assertEqual(self.router.rank(vague), [])
        data = (ROOT / "liora-skill.html").read_text()
        line = next(line for line in data.splitlines() if line.startswith("const guides="))
        guides = json.loads(line.split("=",1)[1][:-1])
        for label in self.router.labels:
            body = (ROOT / "liora-skill/references" / (label + ".md")).read_text()
            self.assertEqual(body.strip(), guides[label])
        self.assertIn("originally approved", guides["continuity"])
        self.assertIn("opening camera angle", guides["production"])


if __name__ == "__main__":
    unittest.main()
