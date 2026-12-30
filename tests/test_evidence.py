"""Regression checks for reader isolation, attribution and coverage."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

CODE = Path(__file__).resolve().parents[1] / "liora-skill/scripts"
sys.path.insert(0, str(CODE))
import reconcile
import review_team


def note(sid, *keys, **extra):
    return dict(reviewer="reader", sources=[dict(id=sid, kind="video", **extra)],
                claims=[dict(key=k, source=sid, locator="frame 1", basis="observed",
                             value=1) for k in keys])


def collect(*notes, keys=("x",), **kwargs):
    return review_team.collect("Compare readings.", [("video", n) for n in notes],
                               {"video": lambda q, sid, n, keys: n}, keys, **kwargs)


class Evidence(unittest.TestCase):
    def test_partial_or_inferred_reader(self):
        for inference in (False, True):
            b = note("S2", "x", "y")
            if inference:
                b["claims"][1]["basis"] = "inferred"
            else:
                b["claims"].pop()
            r = collect(note("S1", "x", "y"), b, keys=("x", "y"))
            self.assertFalse(r["evidence_complete"])
            self.assertIn("y", r["gaps"]["S2"])
            self.assertEqual(r["evidence"]["facts"]["x"]["observed_origins"], ["S1", "S2"])

    def test_invalid_note_does_not_erase_peer(self):
        for extra in [dict(value=None), dict(tolerance=True), dict(at_s=-1),
                      dict(time_tolerance_s=1), dict(locator=" "), dict(unit=[]),
                      dict(value=float("inf")), dict(value=10**1000),
                      dict(at_s=True), dict(basis="private details")]:
            b = note("S2", "x")
            b["claims"][0].update(extra)
            with self.subTest(extra=extra):
                r = collect(note("S1", "x"), b, parallel=True)
                self.assertIn("S2", r["gaps"])
                self.assertNotIn("private details", json.dumps(r))
                self.assertEqual(list(r["evidence"]["sources"]), ["S1"])
                self.assertFalse(r["evidence_complete"])

    def test_dangling_and_cyclic_copies(self):
        for target in ("unknown", "S2", "S3"):
            r = collect(note("S1", "x"), note("S2", "x", same_as=target),
                        note("S3", "x", same_as="S2"))
            self.assertEqual(sorted(r["gaps"]), ["S2", "S3"])
            self.assertEqual(list(r["evidence"]["sources"]), ["S1"])

    def test_origin_threshold(self):
        a, b = note("S1", "x", "x"), note("S2", "x", same_as="S1")
        r = collect(a, b, min_origins=2)
        self.assertFalse(r["evidence_complete"])
        self.assertEqual(r["evidence"]["issues"]["x"], ["insufficient_origins"])
        self.assertTrue(collect(a, note("S2", "x"), min_origins=2)["evidence_complete"])
        for bad in (False, 0, 1.5, "2"):
            with self.assertRaises(ValueError):
                collect(a, min_origins=bad)

    def test_aligned_times_and_copy_chain(self):
        a = note("S1", "x", offset_s=-0.1)
        b = note("S2", "x", same_as="S3")
        c = note("S3", "x", same_as="S1")
        for part, t in zip((a, b, c), (0.3, 0.2, 0.2)):
            part["claims"][0]["at_s"] = t
        result = collect(a, b, c)
        self.assertTrue(result["evidence_complete"])
        rows = result["evidence"]["facts"]["x"]["claims"]
        self.assertEqual([(r["origin"], r["aligned_s"]) for r in rows], [("S1", "1/5")] * 3)
        b["claims"][0]["at_s"] = 0.201
        self.assertEqual(collect(a, b, c)["evidence"]["issues"], {"x": ["time_conflict"]})

    def test_cli_counts_located_observations_by_origin(self):
        part = note("cam", "x")
        part["claims"].append(dict(part["claims"][0], basis="inferred", source="aux"))
        part["sources"].append(dict(id="aux", kind="video"))
        r = reconcile.merge([("note", json.dumps(part))], min_origins=2)
        self.assertEqual(r["issues"], {"x": ["insufficient_origins"]})
        example = CODE.parents[1] / "examples" / "review.json"
        p = subprocess.run([sys.executable, "-B", str(Path(reconcile.__file__)),
                            "--min-origins", "3", str(example)],
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(json.loads(p.stdout)["issues"]["parcel17.width"],
                         ["insufficient_origins"])


if __name__ == "__main__":
    unittest.main()
