import copy
import re
import unittest

from pilot import DATA, ROOT, check, parse, read, run


class PublicFiles(unittest.TestCase):
    def test_archive(self):
        run(DATA)

    def test_negative_controls(self):
        original = parse(read(DATA / "A.json"))
        image = read(DATA / "M1-A.txt")
        for key, old, new in [
            (0, "27", "26"), (1, "East Hall", "East Hall at 17:45"),
            (2, "4.5%", "6%"), (3, "Thursday", "Friday"),
            (4, "65", "65.0"), (4, "65", '66,"today":65'),
            (5, "?", "."), (6, "B:9", "B:7"), (7, "free", "free guided")
        ]:
            rows = copy.deepcopy(original)
            rows[key]["answer"] = rows[key]["answer"].replace(old, new)
            with self.subTest(key=key, new=new), self.assertRaises(ValueError):
                check(rows, image)
        for rows in (original[:-1], original[::-1], original[:7] + original[:1]):
            with self.assertRaises(ValueError):
                check(rows, image)
        for bad in (image.replace("Room B", "Room D"), image.replace("May 9", "May 9 in Room B"),
                    image + "Extra line"):
            with self.assertRaises(ValueError):
                check(original, bad)

    def test_site(self):
        docs = ROOT / "docs"
        for src, dest in [("liora-skill.html", "workspace.html"),
                          ("liora-skill/assets/liora-skill-icon.png", "icon.png")]:
            self.assertEqual((ROOT / src).read_bytes() == (docs / dest).read_bytes(), True, src)
        self.assertTrue((docs / ".nojekyll").exists())
        html = read(docs / "index.html")
        url = "https://wuviper.github.io/liora-skill/"
        self.assertIn('rel="canonical" href="' + url + '"', html)
        self.assertEqual(html.count(url + "liora-social.png"), 2)
        for path in re.findall(r'(?:href|src)="([^"]+)"', html):
            if path.startswith("https://github.com/wuviper/liora-skill/blob/main/"):
                self.assertTrue((ROOT / path.split("/main/")[1]).is_file(), path)
            elif not path.startswith("https://"):
                self.assertTrue((docs / path).exists(), path)
        self.assertTrue((docs / "demo.gif").read_bytes().startswith(b"GIF89a"))

    def test_links(self):
        for path in [*ROOT.glob("*.md"), DATA / "PILOT.md"]:
            body = read(path)
            for link in re.findall(r'\]\(([^)]+)\)|(?:href|src|srcset)="([^"]+)"', body):
                target = "".join(link)
                if target.startswith("#"):
                    self.assertIn("## " + target[1:].replace("-", " "), body.lower())
                elif "://" not in target:
                    self.assertTrue((path.parent / target.split("#")[0]).exists(), target)
