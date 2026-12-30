"""Local planning contracts. Run directly with a scripts path to check a skill directory."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "liora-skill/scripts"
COMPARE = __name__ == "__main__" and len(sys.argv) == 2 and not sys.argv[1].startswith("-")
if COMPARE:
    SCRIPTS = Path(sys.argv.pop()).resolve()
sys.path.insert(0, str(SCRIPTS))
try:
    import workflow
finally:
    sys.path.pop(0)


# Fixed requests, supplied kinds, authorized capabilities, ordered products,
# readiness and execution mode. A single product field counts as one output.
CASES = [
    ("Create a poster and a PDF.", "", "generate-image review-image", "generate-image generate-document", "partial"),
    ("Write a summary and an email.", "", "", "generate-text generate-text", "ready"),
    ("Draw a logo, a chart and a thumbnail.", "", "generate review", "generate-image generate-image generate-image", "ready"),
    ("Trim this video then draft a caption.", "video", "video edit-video review-video", "edit-video generate-text", "ready"),
    ("Turn the CSV into a chart and a deck.", "table", "table generate review", "generate-image generate-document", "ready"),
    ("Write an email. Convert this clip to MP3.", "video", "video audio generate review", "generate-text generate-audio", "ready"),
    ("Make a poster from the photo and the spreadsheet.", "image", "image generate review", "generate-image", "partial"),
    ("Read this PDF.", "image", "image", "inspect-text", "partial"),
    ("Compare the two screenshots.", "image", "image", "inspect-text", "partial"),
    ("Review the supplied audio and video.", "audio", "audio", "inspect-text", "partial"),
    ("Rewrite my transcript.", "", "", "edit-text", "blocked"),
    ("Transcribe the recording.", "", "audio", "inspect-text", "blocked"),
    ("Extract audio from this clip.", "video", "video generate review", "generate-audio", "partial"),
    ("Convert this video to MP3.", "video", "video generate review", "generate-audio", "partial"),
    ("Write a brief for an image.", "", "", "generate-text", "ready"),
    ("Create a video script and an image prompt.", "", "", "generate-text generate-text", "ready"),
    ("Create a video about a spreadsheet.", "", "generate-video review-video", "generate-video", "ready"),
    ("How do I crop a photo?", "", "", "inspect-text", "ready"),
    ("Do not generate a video. Write a script.", "", "generate review", "generate-text", "ready"),
    ("Write a summary, not a PDF.", "", "", "generate-text", "ready"),
    ("No search. What are the latest prices?", "", "browse search", "inspect-text", "blocked"),
    ("Don’t look up prices online. Read this table.", "table", "table browse search", "inspect-text", "ready"),
    ("One person only. Compare the image and the CSV.", "image table", "delegate image table", "inspect-text", "ready"),
    ("No subagents. Check both files.", "text text", "delegate", "inspect-text", "ready"),
    ("Compare this photo and the PDF.", "image document", "delegate image document", "inspect-text", "ready", "parallel"),
    ("Trim this clip.", "video", "edit-video review-video", "edit-video", "blocked"),
    ("Write an email about the video.", "video", "video", "generate-text", "ready"),
    ("Crop the image.", "image", "image edit-image", "edit-image", "partial"),
]


def contract(task, kinds, caps, expected, status, mode="sequential"):
    plan = workflow.plan(task, kinds=kinds.split(), caps=caps.split())
    products = plan.get("products", [plan["product"]])
    actual = " ".join(p["action"] + "-" + p["kind"] for p in products)
    web = [r["tool"] for r in plan["observations"] if r["input"] == "web" and r["tool"]]
    return (actual, plan["status"], plan["execution"]["mode"], web), (expected, status, mode, [])


class Planning(unittest.TestCase):
    def test_source_boundaries(self):
        for task in ("What does the image show?", "Convert the video into a transcript.",
                     "Read this PDF and make a chart from the CSV."):
            with self.subTest(task=task):
                result = workflow.plan(task, kinds=["document", "video"],
                                       caps=["document", "video", "generate", "review"])
                self.assertEqual(result["status"], "partial")
        plan = workflow.plan("Read the photo, ignore the CSV.", kinds=["image", "table"],
                             caps=["image", "table", "delegate"])
        self.assertFalse(plan["execution"]["workers"])
        self.assertIsNone(plan["observations"][1]["tool"])
        self.assertNotEqual(plan["status"], "ready")
        self.assertEqual(workflow.plan("Read https://example.org", caps=["search"])["status"], "blocked")

    def test_unverified_video(self):
        plan = workflow.plan("Review this clip.", files=[SCRIPTS.parents[1] / "examples/clip.webm"], caps=["video"])
        self.assertTrue(plan["inputs"][0]["warnings"])
        self.assertEqual(plan["status"], "partial")

    def test_contracts(self):
        for case in CASES:
            with self.subTest(request=case[0]):
                self.assertEqual(*contract(*case))

    def test_explicit_order_and_review(self):
        plan = workflow.plan("Prepare both versions.", outputs=["generate-image", "generate-audio"],
                             caps=["generate", "review-image"])
        self.assertEqual(plan["product"], plan["products"][0])
        self.assertEqual(plan["status"], "partial")
        self.assertIn("audio", plan["next_action"])
        self.assertIn(workflow.CHECKS["audio"], plan["verification"])
        self.assertEqual(workflow.plan("Revise it.", outputs=["edit-text"])["status"], "blocked")
        for invalid in ("generate", "inspect-image", "review-text", "edit-unknown"):
            with self.assertRaises(ValueError):
                workflow.plan("Prepare.", outputs=[invalid])

    def test_cli(self):
        run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "workflow.py"),
                              "--output", "generate-text", "--output", "edit-image"],
                             input="No search. Prepare both.", capture_output=True, text=True, check=True)
        data = json.loads(run.stdout)
        self.assertEqual([p["kind"] for p in data["products"]], ["text", "image"])
        self.assertTrue(data["constraints"])
        self.assertTrue(data["gaps"])


if COMPARE:
    scores = [contract(*case) for case in CASES]
    print("Planning contracts: {}/{}".format(sum(a == b for a, b in scores), len(scores)))
    print("Failed cases:", [i for i, (a, b) in enumerate(scores, 1) if a != b])
elif __name__ == "__main__":
    unittest.main()
