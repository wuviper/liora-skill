"""End-to-end acceptance and negative controls for the bundled examples."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Barrier
import unittest

KIT = Path(__file__).resolve().parents[1]
EX = KIT / "examples"
CODE = KIT / "liora-skill" / "scripts"
sys.path[:0] = [str(CODE), str(EX)]
import check_cues
import review_team
import workflow


class Integration(unittest.TestCase):
    def cli(self, name, expected, *args, task=""):
        p = subprocess.run([sys.executable, "-B", str(CODE / name), *map(str, args)],
                           capture_output=True, text=True, input=task)
        self.assertEqual(p.returncode, expected, (p.stdout, p.stderr))
        return json.loads(p.stdout)

    def test_profile_matrix(self):
        for host in ("codex", "claude", "gemini", "grok"):
            args = ["--host", host, "--file", EX / "poster.png", "--file", EX / "schedule.csv"]
            task = "Compare the poster and the schedule. Flag conflicting times."
            limited = self.cli("workflow.py", 0, *args, task=task)
            self.assertEqual(limited["status"], "blocked")
            full = self.cli("workflow.py", 0, *args, "--cap", "image", "--cap", "table",
                            "--cap", "delegate", task=task)
            self.assertEqual((full["host"], full["status"]), (host, "ready"))
            self.assertEqual([w["input"] for w in full["execution"]["workers"]], ["S1", "S2"])

    def test_real_inputs(self):
        paths = [EX / n for n in ("sign.txt", "poster.png", "markers.wav", "clip.webm",
                                  "poster.pdf", "schedule.csv")]
        facts = self.cli("media.py", 3, "inspect", "--no-probe", *paths)
        self.assertTrue(facts[3]["kind_inferred"])
        self.assertEqual([r["kind"] for r in facts],
                         ["text", "image", "audio", "video", "document", "table"])
        self.cli("media.py", 0, "verify", paths[1], "--width", 750, "--height", 510)
        self.cli("media.py", 1, "verify", paths[1], "--width", 749)
        self.cli("media.py", 0, "verify", paths[2], "--duration", 2, "--sample-rate", 8000)
        self.cli("media.py", 1, "verify", paths[2], "--duration", 2.2)
        self.cli("media.py", 3, "verify", "--no-probe", paths[3], "--require-audio")
        self.cli("media.py", 3, "verify", "--no-probe", paths[4], "--pages", 1)
        self.cli("media.py", 0, "verify", paths[5], "--rows", 2)

    def test_conflicting_reviews(self):
        notes = [EX / f"S{i}-notes.json" for i in (1, 2)]
        report = self.cli("reconcile.py", 1, *notes)
        self.assertEqual(report["issues"], {"start_local": ["value_conflict"]})
        self.assertEqual(report["facts"]["capacity_seats"]["observed_origins"], ["S1", "S2"])
        self.assertEqual(report, self.cli("reconcile.py", 1, *reversed(notes)))

    def test_unavailable_inputs(self):
        for task in ("Create a new poster from this image.", "Convert this video to an MP3.",
                     "Review the supplied audio and video.", "Draft a PDF report from this image."):
            with self.subTest(task=task):
                self.assertEqual(workflow.plan(task, caps=["generate", "review"])["status"], "blocked")

    def test_limits(self):
        caps = ["image", "table", "delegate", "search", "browse"]
        p = workflow.plan("Work alone. Compare the photo with the table. Do not search the web.",
                          kinds=["image", "table"], caps=caps)
        self.assertEqual(p["execution"]["mode"], "sequential")
        self.assertEqual(len(p["observations"]), 2)
        p = workflow.plan("Do not browse. What are the latest prices?", caps=caps)
        self.assertEqual(p["status"], "blocked")
        self.assertIsNone(p["observations"][0]["tool"])

    def test_cue_alignment_and_mutation(self):
        a = check_cues.compare()
        b = check_cues.compare(parallel=False)
        self.assertTrue(a["evidence_complete"])
        self.assertEqual((a["mode"], b["mode"]), ("parallel", "sequential"))
        self.assertEqual(a["evidence"], b["evidence"])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "change.csv"
            path.write_text("cue,time_ms\nfirst,500\nlast,1501\n", encoding="utf-8")
            changed = check_cues.compare(path)
            self.assertFalse(changed["evidence_complete"])
            self.assertEqual(changed["evidence"]["issues"], {"last": ["value_conflict"]})

    def test_concurrent_readers(self):
        gate = Barrier(2, timeout=5)

        def read(question, sid, text, keys):
            gate.wait()
            return check_cues.observations(sid, "text", [("n", int(text), "m", "line 1")])

        r = review_team.collect("Check the lengths.", [("text", "5"), ("text", "5")],
                                {"text": read}, ["n"], parallel=True)
        self.assertTrue(r["evidence_complete"], r["gaps"])

    def test_reader_failure_or_spoof(self):
        def fail(*args):
            raise ValueError("private details")

        def wrong(*args):
            return check_cues.observations("S1", "audio", [("last", 1.5, "s", "x")])

        for callback in (fail, wrong, None):
            r = review_team.collect("Check cues.", [("table", EX / "cues.csv"), ("audio", 1)],
                                    {"audio": callback, "table": check_cues.sheet}, ["first", "last"],
                                    parallel=True)
            self.assertIn("S2", r["gaps"])
            self.assertNotIn("private details", json.dumps(r))
            self.assertFalse(r["evidence_complete"])
            self.assertIn("first", r["evidence"]["facts"])


if __name__ == "__main__":
    unittest.main()
