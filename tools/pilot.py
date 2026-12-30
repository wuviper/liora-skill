"""Check observable features of pilot answers. Semantic judgments stay separate."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks/pilot"
IDS = [f"T{i}" for i in range(1, 9)]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(text):
    return json.loads(text, object_pairs_hook=unique)


def read(path):
    return path.read_text(encoding="utf-8")


def records(rows, *fields):
    require(isinstance(rows, list) and len(rows) == 8, "expected eight rows")
    for name, row in zip(IDS, rows):
        require(isinstance(row, dict) and set(row) == {"id", *fields}
                and row["id"] == name and all(isinstance(v, str) and v.strip()
                                              for v in row.values()), name + " schema or order")
    return rows


def inputs():
    tasks = records(parse(read(DATA / "tasks.json")), "request")
    records(parse(read(DATA / "rubric.json")), "first", "second")
    require(parse(read(DATA / "prompt.txt").split("\n\n", 1)[1]) == tasks, "text prompt drift")
    case = parse(read(DATA / "M1.json"))
    require(case["id"] == "M1" and case["request"] == read(DATA / "M1-prompt.txt").strip()
            and case["image"] == "docs/reply-check.png" and (ROOT / case["image"]).is_file()
            and len(case["checks"]) == 2 and all(case["checks"]), "M1 materials")


def lines(text, count, name):
    parts = text.splitlines()
    require(len(parts) == count and all(x.strip() for x in parts), name + " line count")
    return parts


def contains(text, *terms):
    return all(term.lower() in text.lower() for term in terms)


def question(text):
    return text.endswith("?") and text.count("?") == 1


def check(rows, image):
    answers = [r["answer"] for r in records(rows, "answer")]
    decision, notice = lines(answers[0], 2, "T1")
    require(re.search(r"pick[ -]?up", decision, re.I) and contains(decision, "$90", "$99")
            and notice.startswith("Notice") and re.search(r"\b27\b", notice)
            and not re.search(r"\$|dollars?|\b(?:90|99|95)\b", notice, re.I), "T1 totals or notice")
    public, private = lines(answers[1], 2, "T2")
    times = ("17:45", "18:15")
    require(contains(public, "East Hall", "42") and re.search(r"22 June|June 22", public, re.I)
            and not any(t in public for t in times) and question(private)
            and contains(private, *times), "T2 public or private details")
    rate = answers[2]
    require(len(rate.split()) <= 38 and re.search(r"(?<![.\d])5%", rate)
            and contains(rate, "4.5%", "0.5", "referral")
            and re.search(r"percentage[ -]point", rate, re.I), "T3 figures or length")
    bullets = lines(answers[3], 3, "T4")
    require(all(re.match(r"[-*•] +", s) for s in bullets)
            and contains(bullets[0], "copy", "approved") and contains(bullets[1], "Lee", "Thursday")
            and not re.search(r"\b(Ada|Friday)\b", bullets[1], re.I)
            and contains(bullets[2], "print", "quantity"), "T4 handover")
    bill = parse(answers[4])
    require(bill == {"today": 65, "net": 40} and all(type(x) is int for x in bill.values()), "T5 bill")
    board, ask = lines(answers[5], 2, "T6")
    require(contains(board, "180 active members", "160 subscribers")
            and "%" not in board and question(ask), "T6 figures or question")
    sequence, reason = lines(answers[6], 2, "T7")
    require(re.fullmatch(r"B\s*:\s*9[,;|\s]+A\s*:\s*9[,;|\s]+C\s*:\s*9", sequence.strip())
            and reason.endswith("."), "T7 rows or explanation")
    caption, = lines(answers[7], 1, "T8")
    require(len(caption.split()) == 12 and "North Pier" in caption and "Blue House" in caption
            and "acorn" not in caption.lower(), "T8 caption")
    invite, query, note = lines(image, 3, "M1")
    require(len(invite.split()) <= 14 and contains(invite, "Open Studio")
            and re.search(r"May 9\b|9 May", invite, re.I)
            and not re.search(r"room|\b(28|36)\b", invite, re.I), "M1 invitation")
    require(question(query) and re.search(r"screenshot[^?]*?Room B[^?]*?\b36\b[^?]*?e-?mail[^?]*?Room D[^?]*?\b28\b",
                                         query, re.I)
            and re.search(r"wording|format|length", note, re.I), "M1 sources or checks")
    return sum(len(s.split()) for s in answers), len(image.split())


def run(folder):
    inputs()
    for label, text, image, expected in (("Direct", "B", "A", (173, 50)),
                                         ("Skill", "A", "B", (182, 50))):
        counts = check(parse(read(folder / (text + ".json"))), read(folder / ("M1-" + image + ".txt")))
        if folder.resolve() == DATA:
            require(counts == expected, label + " archived counts")
        print(f"{label} ({text}, M1-{image}) | text words {counts[0]} | image words {counts[1]}")
    print("Mechanical checks only. Review both criteria for every task separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=DATA)
    try:
        run(parser.parse_args().folder)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.error(str(error))
