import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "liora-skill/scripts/reconcile.py"


def part(value, reviewer="reader", **extras):
    claim = dict(key="run7.result", source="cam", locator="frame 7",
                 value=value, basis="observed")
    claim.update(extras)
    return dict(reviewer=reviewer, sources=[dict(id="cam", kind="video")], claims=[claim])


class ReviewTests(unittest.TestCase):
    def review(self, expected, *parts):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for index, data in enumerate(parts):
                path = Path(folder) / str(index)
                path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
                paths.append(path)
            proc = subprocess.run([sys.executable, str(SCRIPT), *paths], capture_output=True)
            self.assertEqual(proc.returncode, expected, (proc.stdout, proc.stderr))
            result = json.loads(proc.stdout)
            self.assertEqual(result["status"], ["supported", "unresolved", "invalid"][expected])
            return result

    def test_example(self):
        result = self.review(1, (ROOT / "examples/review.json").read_text(encoding="utf-8"))
        self.assertEqual(result["issues"], {"parcel17.mass": ["missing_observation"],
                                            "parcel17.seal": ["value_conflict"]})
        self.assertEqual(result["facts"]["parcel17.width"]["observed_origins"],
                         ["inspection", "packing-slip"])

    def test_shared_provenance(self):
        a = part(1, unit="min")
        b = part(60000, reviewer="second", unit="ms", source="crop")
        b["sources"] = [dict(id="crop", kind="image", same_as="still"),
                        dict(id="still", kind="image", same_as="cam")]
        result = self.review(0, a, b)
        self.assertEqual(result, self.review(0, b, a))
        fact = result["facts"]["run7.result"]
        self.assertEqual(fact["observed_origins"], ["cam"])
        self.assertEqual(len(fact["claims"]), 2)

    def test_conflicts(self):
        for parts, issue in [
            ([part(1), part(True)], "incompatible_types_or_units"),
            ([part(1), part("1")], "incompatible_types_or_units"),
            ([part(1, unit="m"), part(1, unit="M")], "incompatible_types_or_units"),
            ([part(1, unit="m"), part(1)], "incompatible_types_or_units"),
            ([part("OK"), part("ok", basis="inferred")], "value_conflict"),
            ([part(1), part(2, tolerance=1), part(3)], "value_conflict"),
            ([part(True, at_s=0), part(True, at_s=0.01)], "time_conflict"),
            ([part(True, at_s=0), part(True)], "missing_time"),
        ]:
            with self.subTest(parts=parts):
                self.assertEqual(self.review(1, *parts)["issues"]["run7.result"], [issue])

    def test_missing(self):
        a = part(1)
        del a["claims"][0]["locator"]
        self.assertEqual(self.review(1, a)["issues"]["run7.result"],
                         ["missing_locator", "missing_observation"])
        self.assertEqual(self.review(1, part(1, basis="inferred"))["issues"]["run7.result"],
                         ["missing_observation"])

    def test_invalid(self):
        cycle = part(1)
        cycle["sources"][0]["same_as"] = "cam"
        for data in [cycle, part(1, source="unknown"), part(1, tolerance=-1), part(None),
                     part(float("nan")), part(1, units="m"), '{"a":1,"a":2}', "{"]:
            with self.subTest(data=data):
                self.assertIn("error", self.review(2, data))


if __name__ == "__main__":
    unittest.main()
