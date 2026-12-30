"""Behavior across the router, planner and review callback boundary."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

scripts = Path(__file__).resolve().parents[1] / "liora-skill/scripts"
sys.path.insert(0, str(scripts))
import suggest
import workflow
from review_team import collect


class ReleaseTests(unittest.TestCase):
    def test_batch_alignment(self):
        inputs = ["Please choose a train for me.", "", "Write an email about the video.",
                  "Convert these figures into a chart.", "Thanks!"]
        run = subprocess.run([sys.executable, "-B", str(scripts / "suggest.py"), "--batch"],
                             input="\n".join(inputs), text=True, capture_output=True, check=True)
        self.assertEqual([json.loads(row) for row in run.stdout.splitlines()],
                         [{"guides": suggest.default_router().rank(q)} for q in inputs])
        self.assertNotIn("train", run.stdout)
        self.assertEqual(run.stderr, "")

    def test_repeat_plans_do_not_share_decisions(self):
        job = "Compare the photo and the spreadsheet."
        a = workflow.plan(job, kinds=["image", "table"], caps=["image", "table", "delegate"])
        a["guides"].append("discard")
        b = workflow.plan(job)
        self.assertFalse(b["execution"]["workers"])
        self.assertNotIn("discard", b["guides"])
        self.assertEqual(b["status"], "blocked")

    def test_source_exclusion_reaches_reader(self):
        for request in ["Use the table. Do not open the photo.", "Ignore the photo and use only the table.",
                        "Use only the spreadsheet."]:
            calls = []
            def read(question, sid, kind, keys):
                calls.append(sid)
                return {"reviewer": "Reader", "sources": [{"id": sid, "kind": kind}],
                        "claims": [dict(key="x", source=sid, value=3, locator="B3", basis="observed")]}
            data = collect(request, [("image", "image"), ("table", "table")],
                           {"image": read, "table": read}, ["x"], parallel=True)
            self.assertEqual(calls, ["S2"], request)
            self.assertIn("S1", data["gaps"])
            self.assertEqual(data["evidence"]["facts"]["x"]["observed_origins"], ["S2"])

    def test_no_authorized_reader(self):
        calls = []
        data = collect("Do not open the image.", [("image", "private")],
                       {"image": lambda *args: calls.append(True)}, ["x"])
        self.assertFalse(calls)
        self.assertFalse(data["evidence_complete"])
        self.assertIn("S1", data["gaps"])


if __name__ == "__main__":
    unittest.main()
