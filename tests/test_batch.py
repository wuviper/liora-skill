"""Test an independent batch from a different working directory."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "liora-skill" / "scripts"


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "example"
        shutil.copytree(ROOT / "examples", self.folder)
        self.manifest = self.folder / "checks.json"

    def run_cli(self, status, *args):
        result = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=self.folder.parent,
                                capture_output=True, text=True, timeout=12)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_example_works(self):
        result = self.run_cli(0, TOOLS / "check_set.py", self.manifest)
        self.assertEqual((result["passed"],result["total"]), (3,3))
        self.assertTrue(all(r["ok"] for r in result["results"]))

    def test_multiple_faults(self):
        (self.folder / "sign.txt").write_text("Gallery " + "Z"*40)
        (self.folder / "visits.csv").write_text("day,guests\nTue,3\nTue,4\n")
        result = self.run_cli(1, TOOLS / "check_set.py", self.manifest)
        self.assertEqual([r["ok"] for r in result["results"]], [False,False,True])
        self.assertIn("Longest line", result["results"][0]["error"])
        self.assertIn("Repeated key", result["results"][1]["error"])

    def test_invalid_jobs(self):
        requests = [
            {"file": "sign.txt", "kind":"text", "rules":{"max_length":7}},
            {"file": "none", "kind":"text"},
            {"file": "sign.txt", "kind":"text", "rules":{"lines": True}},
            {"file": "../other", "kind":"text"},
            {"file": "status.json", "kind":"json", "rules":{"one_line":True}},
        ]
        self.manifest.write_text(json.dumps(requests))
        result = self.run_cli(1, TOOLS / "check_set.py", self.manifest)
        self.assertEqual(result["passed"], 1)
        for value in ("[]", '[{"file":"one","file":"two","kind":"csv"}]', "null"):
            self.manifest.write_text(value)
            self.assertFalse(self.run_cli(1, TOOLS / "check_set.py", self.manifest)["ok"])

    def test_width_and_total(self):
        sign = self.folder / "sign.txt"
        sign.write_bytes("Day 1\r\nCaf\u00e9!\r\n".encode("utf8"))
        cmd = (TOOLS / "check.py", "text", sign, "--lines", "2")
        info = self.run_cli(0, *cmd, "--max-width", "5", "--max-chars", "14")
        self.assertEqual((info["characters"],info["longest_line"]), (14,5))
        self.run_cli(1, *cmd, "--max-width", "4")
        self.run_cli(1, *cmd, "--max-chars", "13")


if __name__=="__main__":
    unittest.main(verbosity=2)
