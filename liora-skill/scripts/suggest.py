"""Rank liora-skill guides locally from a short English description on stdin."""
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import zlib


def prepare(patterns):
    return [[re.compile(p, re.ASCII) for p in row] for row in patterns.values()]


def scope(text):
    text = text.strip()
    # Count UTF-16 code units like the browser. Only classification is bounded.
    if len(text) > 2048:
        b = text.encode("utf-16-le", "surrogatepass")
        if len(b) > 8192:
            text = (b[:6144] + b" \0" + b[-2048:]).decode("utf-16-le", "replace")
    return re.sub(r"\s+", " ", text.lower())


@lru_cache(maxsize=256)
def _rule(expr):
    return re.compile(expr, re.ASCII)


class _Index:
    """A rule is skipped only if none of its necessary trigrams occur."""
    def __init__(self, patterns, path):
        self.rows = [("@" + str(i) + "." + str(j), p)
                     for i, row in enumerate(patterns.values()) for j, p in enumerate(row)]
        raw = json.loads(path.read_text(encoding="utf-8"))
        fingerprint = zlib.crc32("\0".join(p for _, p in self.rows).encode())
        if raw["code"] != fingerprint:
            raise ValueError("Index no longer matches patterns")
        self.always, self.terms = raw["always"], raw["terms"]
        cap = 1 << len(self.rows)
        if not isinstance(self.terms, dict) or any(
                type(bits) is not int or not 0 <= bits < cap
                for bits in [self.always, *self.terms.values()]):
            raise ValueError("Invalid rule mask")

    def matches(self, text):
        mask = self.always
        lookup = self.terms.get
        for n in range(len(text) - 2):
            mask |= lookup(text[n:n+3], 0)
        while mask:
            bit = mask & -mask
            key, pattern = self.rows[bit.bit_length() - 1]
            if _rule(pattern).search(text):
                yield key
            mask ^= bit


def features(text, patterns):
    """One value per phrase signal, plus reusable word and word-pair features."""
    text = scope(text)
    if isinstance(patterns, _Index):
        active = dict.fromkeys(patterns.matches(text), 1)
    else:
        active = {}
        for i, row in enumerate(patterns):
            for j, pattern in enumerate(row):
                if pattern.search(text):
                    active["@" + str(i) + "." + str(j)] = 1
    tokens = [x[:5] for x in re.findall("[a-z]+", text)]
    for i, token in enumerate(tokens):
        if len(token) >= 3:
            active[token] = 1
        if i:
            active[tokens[i - 1] + "_" + token] = 1
    return active


class Router:
    def __init__(self, model=None):
        self.patterns = None
        if model is None:
            path = Path(__file__).resolve().parents[1] / "assets" / "guide-model.json"
            model = json.loads(path.read_text(encoding="utf-8"))
            try:
                self.patterns = _Index(model["patterns"], path.with_name("selector-index.json"))
            except (OSError, KeyError, ValueError, TypeError):
                pass
        self.labels = list(model["patterns"])
        if self.patterns is None:
            self.patterns = prepare(model["patterns"])
        self.weights = model["weights"]
        self.floor = model["floor"]

    def rank(self, text):
        scores = [0] * len(self.labels)
        for key in features(text, self.patterns):
            if key in self.weights:
                for i, weight in enumerate(self.weights[key]):
                    scores[i] += weight
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return [self.labels[i] for i in order[:2] if scores[i] >= self.floor]


@lru_cache(maxsize=1)
def default_router():
    """Share the default weights and compiled rules. No requests are cached."""
    return Router()


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--batch", action="store_true",
                        help="Read one English request per line and emit one JSON object per line")
    args = parser.parse_args()
    router = default_router()
    if args.batch:
        for line in sys.stdin:
            print(json.dumps({"guides": router.rank(line)}), flush=True)
    else:
        print(json.dumps({"guides": router.rank(sys.stdin.read())}))


if __name__ == "__main__":
    main()
