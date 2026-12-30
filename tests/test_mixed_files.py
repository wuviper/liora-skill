"""Exercise mixed manifests with and without optional local tools."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "liora-skill" / "scripts" / "check_set.py"


class MixedChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "samples"
        shutil.copytree(ROOT / "examples", self.base)
        self.manifest = self.base / "mixed-checks.json"
        self.jobs = json.loads(self.manifest.read_text())

    def run_batch(self, code, *flags, **env):
        self.manifest.write_text(json.dumps(self.jobs))
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.manifest), *flags],
                                cwd=self.base.parent, capture_output=True, text=True,
                                env={**os.environ, **env}, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["ok"], code == 0)
        self.assertEqual(output["total"], len(self.jobs))
        self.assertEqual(output["passed"], sum(row["ok"] for row in output["results"]))
        return output["results"]

    def test_default_no_probes(self):
        rows = self.run_batch(1)
        self.assertEqual([r["file"] for r in rows if not r["ok"]], ["poster.pdf", "clip.webm"])
        self.assertEqual(rows[5]["checks"]["pages"], "unverified")
        self.assertEqual(rows[6]["checks"]["kind"], "unverified")
        self.assertEqual(rows[5]["warnings"], [])
        for row in rows[5:7]:
            self.assertEqual(row["evidence"], [])
            self.assertEqual(row["status"], "unverified")
            self.assertIn("unverified", row["error"])

    def test_local_success_and_mismatch(self):
        self.jobs[5].pop("rules")
        self.jobs.pop(6)
        with zipfile.ZipFile(self.base / "files.zip", "w") as archive:
            archive.writestr("a.txt", "ok")
        self.jobs.append(dict(file="files.zip", kind="zip", rules={"members": ["a.txt"]}))
        self.run_batch(0)
        self.jobs[3]["rules"]["height"] = 511
        self.jobs[4]["rules"]["duration"] = 2.1
        self.jobs[5]["kind"] = "image"
        rows = self.run_batch(1)
        for row, key in zip(rows[3:6], ("height", "duration", "kind")):
            self.assertFalse(row["ok"])
            self.assertEqual(row["checks"][key], "fail")
        self.assertTrue(rows[-1]["ok"])

    def test_strict_jobs(self):
        self.jobs = [dict(file="clip.webm", kind="video", rules=rules) for rules in (
            {"probe": "ffprobe"}, {"gstreamer": True}, {"kind": "image"}, {"pages": 1},
            {"height": True}, {"channels": 1.0}, {"sample_rate": -1}, {"require_audio": 1},
            {"duration": "2"}, {"duration": False}, {"duration": 2, "tolerance": -1},
            {"tolerance": 0.05}, None)]
        outside = self.base.parent / "outside.png"
        shutil.copyfile(self.base / "poster.png", outside)
        self.jobs.extend([dict(file="poster.png", kind="image", probe="ffprobe"),
                          dict(file="../outside.png", kind="image"),
                          dict(file=str(self.base / "poster.png"), kind="image"),
                          dict(file="poster.png", kind="image")])
        rows = self.run_batch(1)
        for row in rows[:-1]:
            self.assertIn("error", row)
            self.assertNotIn("evidence", row)
        self.assertTrue(rows[-1]["ok"])

    def test_missing_tools(self):
        for tool, binary in (("ffprobe", "ffprobe"), ("gstreamer", "gst-discoverer-1.0")):
            rows = self.run_batch(1, "--probe", tool, PATH=str(self.base))
            for row, name in zip(rows[5:7], ("pdfinfo", binary)):
                self.assertFalse(row["ok"])
                self.assertEqual(row["status"], "unverified")
                self.assertIn(name + " unavailable", row["warnings"])
            self.assertTrue(rows[-1]["ok"])

    @unittest.skipUnless(shutil.which("gst-discoverer-1.0") and shutil.which("pdfinfo"),
                         "Requires GStreamer discovery and pdfinfo")
    def test_trusted_gstreamer(self):
        rows = self.run_batch(0, "--probe", "gstreamer")
        self.assertIn("pdfinfo", rows[5]["evidence"])
        self.assertIn("gst-discoverer-1.0", rows[6]["evidence"])
        self.jobs[6]["rules"]["width"] = 161
        rows = self.run_batch(1, "--probe", "gstreamer")
        self.assertEqual(rows[6]["checks"]["width"], "fail")
        self.assertTrue(rows[7]["ok"])


if __name__ == "__main__":
    unittest.main()
