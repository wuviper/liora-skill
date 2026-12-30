"""Offline acceptance tests using generated local fixtures."""

import base64
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "liora-skill" / "scripts"))
import media


def png():
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    header = struct.pack(">IIBBBBB", 2, 1, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(bytes(7))) + chunk(b"IEND", b""))


class MediaTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return path

    def cli(self, expected, *args):
        run = subprocess.run([sys.executable, "-B", media.__file__, *args],
                             capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        self.assertNotIn("secret", run.stdout + run.stderr)
        return json.loads(run.stdout)

    def test_png_and_mismatch(self):
        path = self.write("wrong.jpg", png())
        result = self.cli(0, "verify", path, "--kind", "image", "--width", "2", "--height", "1")
        self.assertEqual(result["format"], "png")
        self.assertTrue(result["warnings"])
        self.assertIn("png_crc_and_inflated_scanlines", result["evidence"])
        self.cli(1, "verify", path, "--width", "1")
        self.cli(3, "verify", path, "--duration", "2")
        self.cli(3, "verify", path)

    def test_corrupt(self):
        for data in (png()[:-1], png()[:-2] + bytes(2), b"\xff\xd8\xff", b"GIF89a",
                     b"RIFF\x00\x00\x00\x00WEBP", b"%PDF-1.4", b"PK\x03\x04", b""):
            self.assertTrue(media.inspect_file(self.write("bad", data))["errors"])
        self.cli(1, "inspect", self.root, self.root / "missing")
        self.cli(3, "inspect", self.write("alien", b"\x01\x02\x05"))

    def test_gif_and_webp(self):
        for fmt, encoded in (("gif", "R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="),
                             ("webp", "UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==")):
            result = media.inspect_file(self.write("pixel." + fmt, base64.b64decode(encoded)))
            self.assertFalse(result["errors"])
            self.assertEqual((result["width"], result["height"]), (1, 1))

    def test_wave(self):
        path = self.root / "tone.wav"
        with wave.open(str(path), "wb") as out:
            out.setparams((2, 2, 8000, 0, "NONE", "NONE"))
            out.writeframes(bytes(3200))
        result = self.cli(0, "verify", path, "--duration", "0.11", "--tolerance", "0.02",
                          "--require-audio", "--channels", "2", "--sample-rate", "8000")
        self.assertEqual(result["duration"], 0.1)
        self.cli(1, "verify", path, "--duration", "0.2")
        self.assertTrue(media.inspect_file(self.write("short.wav", path.read_bytes()[:-2]))["errors"])

    def test_text_and_tables(self):
        note = self.write("note.txt", b"secret")
        table = self.write("data.csv", b'a,b\r\n1,"secret\nvalue"\r\n')
        records = self.cli(0, "inspect", note, table)
        self.assertEqual([r["kind"] for r in records], ["text", "table"])
        self.assertEqual(records[1]["rows"], 2)
        self.cli(1, "inspect", self.write("bad.csv", b"a,b\nsecret"))

    def test_office(self):
        for fmt, main in (("docx", "word/document.xml"), ("xlsx", "xl/workbook.xml"),
                          ("pptx", "ppt/presentation.xml")):
            path = self.root / ("file." + fmt)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("[Content_Types].xml", "<Types/>")
                archive.writestr(main, "<test/>")
            self.assertEqual(media.inspect_file(path)["format"], fmt)

    def test_optional_probes(self):
        movie = self.write("movie.mp4", b"\0\0\0\x18ftypisom")
        pdf = self.write("file.pdf", b"%PDF-1.4\n%%EOF")
        with patch.object(media.shutil, "which", return_value=None):
            self.assertTrue(media.inspect_file(movie)["kind_inferred"])
            self.assertNotIn("pages", media.inspect_file(pdf))
        webm = self.write("clip.webm", b"\x1aE\xdf\xa3webm")
        with patch.object(media, "local_probe", side_effect=AssertionError):
            self.assertEqual(media.inspect_file(webm, probe=False)["kind"], "video")
        for path in (webm, movie):
            self.cli(3, "verify", "--no-probe", path, "--kind", "video", "--require-audio")
        streams = [{"codec_type": "video", "width": 1280, "height": 720},
                   {"codec_type": "audio", "sample_rate": "48000", "channels": 2}]
        response = json.dumps(dict(streams=streams, format=dict(duration="3.2"))).encode()
        with patch.object(media, "local_probe", side_effect=[response, b"Pages:  2\n"]):
            result = media.inspect_file(movie)
            self.assertEqual((result["kind"], result["sample_rate"], result["duration"]), ("video", 48000, 3.2))
            self.assertEqual(media.inspect_file(pdf)["pages"], 2)

    def test_gstreamer_requires_opt_in(self):
        clip = self.write("clip.webm", b"\x1aE\xdf\xa3webm")
        with patch.object(media, "gst_probe", side_effect=AssertionError), patch.object(media, "local_probe", return_value=None):
            self.assertTrue(media.inspect_file(clip)["kind_inferred"])
            self.assertTrue(media.inspect_file(clip, probe=False, gstreamer=True)["kind_inferred"])
        self.cli(3, "verify", "--no-probe", "--gstreamer", clip, "--require-audio")
        with patch.object(media.shutil, "which", return_value=None):
            self.assertTrue(media.inspect_file(clip, gstreamer=True)["kind_inferred"])
        self.assertIsNone(media.gst_metadata(b"Title: video #2: VP8\n  Width: 42\n"))

    @unittest.skipUnless(media.shutil.which("gst-discoverer-1.0"), "GStreamer discovery unavailable")
    def test_gstreamer_example(self):
        clip = Path(__file__).resolve().parents[1] / "examples" / "clip.webm"
        result = self.cli(0, "verify", "--gstreamer", clip, "--kind", "video", "--width", "160",
                          "--height", "90", "--duration", "2", "--tolerance", "0", "--require-audio")
        self.assertIn("gst-discoverer-1.0", result["evidence"])
        self.assertEqual(result["streams"].count("audio"), 1)
        wrong = self.cli(1, "verify", "--gstreamer", clip, "--width", "161")
        self.assertEqual(wrong["checks"]["width"], "fail")

    @unittest.skipUnless(media.shutil.which("pdfinfo"), "pdfinfo unavailable")
    def test_pdf_page_count(self):
        document = bytearray(b"%PDF-1.4\n")
        offsets = []
        for body in ("/Type /Catalog /Pages 2 0 R", "/Type /Pages /Kids [3 0 R] /Count 1",
                     "/Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Resources << >>"):
            offsets.append(len(document))
            document.extend(f"{len(offsets)} 0 obj\n<< {body} >>\nendobj\n".encode())
        start = len(document)
        document.extend(b"xref\n0 4\n0000000000 65535 f \n")
        for offset in offsets:
            document.extend(f"{offset:010d} 00000 n \n".encode())
        document.extend(f"trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
        path = self.write("blank.pdf", document)
        self.cli(0, "verify", path, "--pages", "1")
        self.cli(3, "verify", "--no-probe", path, "--pages", "1")


if __name__ == "__main__":
    unittest.main()
