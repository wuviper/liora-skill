"""Exercise planner decisions using disposable local inputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "liora-skill/scripts"
sys.path.insert(0, str(SCRIPTS))
try:
    import workflow
finally:
    sys.path.pop(0)


class WorkflowTest(unittest.TestCase):
    def test_profiles_do_not_grant_tools(self):
        for host in ("generic", "codex", "claude", "gemini", "grok"):
            result = workflow.plan("Describe this photo.", host, kinds=["image"])
            self.assertEqual(result["status"], "blocked")
            self.assertIsNone(result["observations"][0]["tool"])
            self.assertIn("crop", result["next_action"])

    def test_destination(self):
        for task, action, kind in [
            ("Write an email about the video.", "generate", "text"),
            ("Create a video about writing an email.", "generate", "video"),
            ("Write a video script.", "generate", "text"),
            ("Convert this video to an MP3.", "generate", "audio"),
            ("Inspect the attached video.", "inspect", "text"),
            ("How do I trim the clip?", "inspect", "text"),
            ("Crop this photo.", "edit", "image"),
            ("Turn this image into a spreadsheet.", "generate", "table"),
        ]:
            with self.subTest(task=task):
                product = workflow.plan(task)["product"]
                self.assertEqual((product["action"], product["kind"]), (action, kind))

    def test_distinct_capabilities(self):
        task = "Trim this video."
        caps = ["video", "generate", "edit-image"]
        result = workflow.plan(task, kinds=["video"], caps=caps)
        self.assertIn("fallback", result["product"])
        caps.append("edit-video")
        result = workflow.plan(task, kinds=["video"], caps=caps)
        self.assertEqual(result["status"], "partial")
        self.assertIn("review", result["next_action"])
        caps.append("review-video")
        self.assertEqual(workflow.plan(task, kinds=["video"], caps=caps)["status"], "ready")
        self.assertEqual(workflow.plan(task, caps=caps)["status"], "blocked")

    def test_sound_is_separate(self):
        task = "Compare spoken dialogue with the video."
        result = workflow.plan(task, kinds=["video"], caps=["video"])
        self.assertEqual(result["status"], "partial")
        self.assertIn("transcript", result["next_action"])
        result = workflow.plan(task, kinds=["video"], caps=["video", "audio"])
        self.assertEqual(result["observations"][0]["sound_tool"], "audio")

    def test_scoped_parallel_notes(self):
        kinds = ["document", "audio", "video"]
        caps = ["document", "audio"]
        task = "Compare the accounts."
        result = workflow.plan(task, kinds=kinds, caps=caps)
        self.assertEqual(result["execution"]["mode"], "sequential")
        caps.append("delegate")
        result = workflow.plan(task, kinds=kinds, caps=caps)
        self.assertEqual(result["status"], "partial")
        workers = result["execution"]["workers"]
        self.assertEqual({w["output"] for w in workers}, {"S1-notes", "S2-notes"})
        self.assertIn("time range", workers[1]["brief"])
        result = workflow.plan(task + " Do not delegate.", kinds=kinds, caps=caps)
        self.assertFalse(result["execution"]["workers"])

    def test_file_inspection(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "private.csv"
            f.write_text("id,score\nsecret,22\n", encoding="utf-8")
            result = workflow.plan("Check totals.", files=[f, f, f.with_suffix(".missing")],
                                   caps=["table", "delegate"])
            self.assertEqual([i["kind"] for i in result["inputs"]], ["table", "unknown"])
            self.assertEqual(result["status"], "partial")
            self.assertFalse(result["execution"]["workers"])
            for value in ("secret", "private.csv", tmp):
                self.assertNotIn(value, json.dumps(result))

    def test_no_external_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.pdf"
            path.write_bytes(b"%PDF-1.4\n%%EOF\n")
            with patch("subprocess.Popen", side_effect=AssertionError("External execution")):
                result = workflow.plan("Check this PDF.", files=[path], caps=["document"])
            self.assertEqual(result["inputs"][0]["kind"], "document")

    def test_invalid_and_missing(self):
        for args in ({"text": " "}, {"text": "Test", "caps": ["invented"]}):
            with self.assertRaises(ValueError):
                workflow.plan(**args)
        self.assertEqual(workflow.plan("Read the attached PDF.")["status"], "blocked")
        self.assertEqual(workflow.plan("Look up current prices.")["status"], "blocked")

    def test_cli(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "workflow.py"),
                                 "--host", "gemini", "--kind", "video", "--cap", "video"],
                                input="Write an email about the video.", text=True,
                                capture_output=True, check=True)
        data = json.loads(result.stdout)
        self.assertEqual(data["guides"][0], "communication")
        self.assertEqual(data["status"], "ready")
