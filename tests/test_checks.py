"""Run with python3 tests/test_checks.py from an extracted release."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

CHECKER = Path(__file__).resolve().parents[1] / "liora-skill" / "scripts" / "check.py"


class CheckFiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.doc = Path(tmp.name) / "example"

    def run_check(self, code, mode, *args):
        before = self.doc.read_bytes()
        result = subprocess.run([sys.executable, str(CHECKER), mode, str(self.doc), *args],
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        parsed = json.loads(result.stdout)
        self.assertEqual(parsed["ok"], code == 0)
        self.assertEqual(before, self.doc.read_bytes())
        return parsed

    def test_words(self):
        self.doc.write_bytes(b"Hello, Friday!\r\nAll set.\r\n")
        result = self.run_check(0, "text", "--max-words", "4", "--lines", "2",
                                "--contains", "Friday", "--exclude", "Sunday")
        self.assertEqual(result["words"], 4)
        self.run_check(1, "text", "--max-words", "3")
        self.run_check(1, "text", "--contains", "friday")
        self.run_check(1, "text", "--exclude", "FRIDAY")
        self.run_check(1, "text", "--lines", "1")

    def test_large_words_and_phrases(self):
        for boundary in ("AB", " \t", "\nC", "A\u2003", "\u00a0B", "\U0001F600D"):
            text = "z" * 65535 + boundary + "q" * 131073 + "\r\nStra\u00dfe\n"
            self.doc.write_bytes(text.encode("utf-8"))
            result = self.run_check(0, "text", "--exclude", "one", "--exclude", "two")
            self.assertEqual(result["words"], len(text.split()))
            self.assertEqual(result["lines"], len(text.splitlines()))
            self.assertEqual(result["longest_line"], max(map(len, text.splitlines())))
        self.assertIn("phrase 2", self.run_check(1, "text", "--exclude", "absent",
                                                "--exclude", "STRASSE")["error"])

    def test_empty_and_mixed_line_breaks(self):
        for text in ("", "\n", " a \n\n", "\x1c\r\nX\u2028Y\rZ", "\t" * 200000):
            self.doc.write_bytes(text.encode("utf-8"))
            result = self.run_check(0, "text")
            self.assertEqual(result["words"], len(text.split()))
            self.assertEqual(result["characters"], len(text))
            self.assertEqual(result["lines"], len(text.splitlines()))
            self.assertEqual(result["longest_line"], max(map(len,text.splitlines()), default=0))

    def test_json(self):
        self.doc.write_bytes(b'{"id":"0007","open":true}\n')
        self.run_check(0, "json", "--keys", "open", "id", "--one-line")
        self.run_check(1, "json", "--keys", "id")
        self.run_check(1, "json", "--keys", "open", "id", "id")
        for raw in [b'{"a":{"b":0,"b":1}}', b'NaN', b'1e1000', b'[] []', b'[\n1]', b'\xff']:
            self.doc.write_bytes(raw)
            self.run_check(1, "json", "--one-line")

    def test_csv(self):
        self.doc.write_bytes(b'\xef\xbb\xbfid,group,note\r\n01,A,"one,\ntwo"\r\n1,A,a\r\n01,B,b\r\n')
        self.run_check(0, "csv", "--header", "id", "group", "note", "--rows", "3",
                       "--unique", "id", "group")
        self.run_check(1, "csv", "--unique", "id")
        self.run_check(1, "csv", "--rows", "4")
        self.run_check(1, "csv", "--header", "group", "id", "note")
        for raw in [b"", b"id,id\n", b"id,note\n1\n", b"id,note\n ,bad\n", b'id,note\n1,"bad']:
            self.doc.write_bytes(raw)
            self.run_check(1, "csv", "--unique", "id")

    def test_zip(self):
        with zipfile.ZipFile(self.doc, "w") as z:
            z.writestr("note.txt", "Hello")
            z.writestr("data/one.csv", "n\n1\n")
        self.run_check(0, "zip", "--members", "data/one.csv", "note.txt")
        self.run_check(1, "zip", "--members", "note.txt")
        self.doc.write_bytes(self.doc.read_bytes().replace(b"Hello", b"Hallo"))
        self.run_check(1, "zip")
        with zipfile.ZipFile(self.doc, "w") as z:
            z.writestr("Hello", "A")
            z.writestr("hello", "B")
        self.run_check(1, "zip")
        self.doc.write_bytes(b"empty")
        self.run_check(1, "zip")


if __name__ == "__main__":
    unittest.main(verbosity=2)
