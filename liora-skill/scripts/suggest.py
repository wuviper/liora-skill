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
        self.layers = raw.get("layers", 1)
        if self.layers not in (1, 3):
            raise ValueError("Unknown index layout")
        limit = self.layers * len(self.rows)
        if self.layers == 3:
            if not isinstance(self.terms,dict) or any(
                    not isinstance(indices,list) or
                    any(type(i) is not int or not 0 <= i < limit for i in indices)
                    for indices in self.terms.values()):
                raise ValueError("Invalid rule positions")
            self.terms = {t:sum(1 << i for i in set(indices))
                          for t,indices in self.terms.items()}
        cap = 1 << limit
        if not isinstance(self.terms, dict) or any(
                type(bits) is not int or not 0 <= bits < cap
                for bits in [self.always, *self.terms.values()]):
            raise ValueError("Invalid rule mask")

    def matches(self, text):
        mask = self.always
        lookup = self.terms.get
        for n in range(len(text) - 2):
            mask |= lookup(text[n:n+3], 0)
        if self.layers == 3:
            width = len(self.rows)
            mask &= (mask >> width) & (mask >> (2 * width))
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


"""The CLI and the page run the same quantized network on local CPU."""
import atexit
import json
import os
from pathlib import Path
import re
import subprocess
import threading

_worker = None
_lock = threading.Lock()


@atexit.register
def _close():
    if _worker is not None:
        _worker.stdin.close()
        _worker.stdout.close()
        _worker.wait()


def _infer(ids):
    global _worker
    with _lock:
        if _worker is None or _worker.poll() is not None:
            env = os.environ.copy()
            env.pop('NODE_OPTIONS', None)
            try:
                _worker = subprocess.Popen(
                    ['node', str(Path(__file__).with_name('encoder.cjs'))],
                    env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            except FileNotFoundError as exc:
                raise RuntimeError("Automatic ranking needs Node.js 18 or newer on PATH") from exc
        print(json.dumps(ids), file=_worker.stdin, flush=True)
        line = _worker.stdout.readline()
        if not line:
            raise RuntimeError("The local ranking engine stopped before returning a score")
        return json.loads(line)


def _tokens(text, vocab):
    seq = [101]
    for word in re.findall(r'[a-z]+|[0-9]+|[^a-z0-9\s]', text):
        i = 0
        while i < len(word):
            for j in range(min(i + 24, len(word)), i, -1):
                token = ('##' if i else '') + word[i:j]
                if token in vocab:
                    seq.append(vocab[token])
                    i = j
                    break
            else:
                seq.append(100)
                break
    return (seq if len(seq) <= 63 else seq[:46] + seq[-17:]) + [102]


def _sparse(text, weights):
    words = re.findall('[a-z]+', text)
    feats = {}
    for i, word in enumerate(words):
        s = word[:5]
        feats['w' + s] = 100
        if i:
            feats['b' + words[i - 1][:5] + '_' + s] = 75
        marked = '^' + word + '$'
        for size in (3, 4, 5):
            for start in range(len(marked) - size + 1):
                feats['c' + marked[start:start + size]] = 22
        if i < 4:
            feats['h' + s] = 115
        if i >= len(words) - 4:
            feats['t' + s] = 57
        if i < 8:
            feats['v' + words[0][:4] + '_' + s] = 75
    z = [0] * 11
    for key, value in feats.items():
        if key in weights:
            for j, w in enumerate(weights[key]):
                z[j] += w * value
    return [v / 25600 for v in z]


def rerank(text, scores, rows, model, floor):
    """Resolve close calls. Keep conflicting evidence visible for review."""
    first, second = sorted(range(11), key=lambda i: -scores[i])[:2]
    best = scores[first]
    words = len(re.findall('[a-z]{2,}', text))
    if words < 4 or best >= 2000 or (words < 7 and best < floor):
        return
    delta = best - max(floor, scores[second])
    signals = [max(0, r[first]) for r in rows] if best >= floor else []
    peak = max(signals, default=0)
    two = scores[second] >= 384
    firm = (delta > 470 or sum(signals) >= 850 or peak >= 500 or best >= 900
            or (two and peak > 0) or words < 7)
    if firm and words >= 28:
        return
    sparse = _sparse(text, model['weights'])
    # This early exit follows directly from the minimum joint margin below.
    if firm and max(sparse) - sparse[first] <= .65:
        return
    neural = _infer(_tokens(text, model['vocab']))
    blend = [(x + y) / 2 for x, y in zip(sparse, neural)]
    winner, runner = sorted(range(11), key=lambda i: -blend[i])[:2]
    gap = blend[winner] - blend[runner]
    support = blend[winner] - blend[first]
    joint = min(sparse[winner] - sparse[first], neural[winner] - neural[first])
    if best < floor:
        promote = gap > .25
    elif firm:
        threshold = 2.15 if peak >= 500 or two or best >= 1200 or words < 7 else 1.2
        promote = gap > threshold and joint > .65
    else:
        credible = joint > .65 or (scores[winner] >= 0 and peak < 300) or gap > 2.15
        promote = credible and (gap + support) / 2 > .25 + delta / 360
    if promote and (winner != first or best < floor):
        scores[winner] = max(best + 1, floor)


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
        self.fusion = model.get("fusion")

    def scores(self, text):
        scores = [0] * len(self.labels)
        active = features(text, self.patterns)
        for key in active:
            if key in self.weights:
                for i, weight in enumerate(self.weights[key]):
                    scores[i] += weight
        if self.fusion:
            rows = (self.weights[k] for k in active if k.startswith('@') and k in self.weights)
            rerank(scope(text), scores, rows, self.fusion, self.floor)
        return scores

    def rank(self, text):
        scores = self.scores(text)
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return [self.labels[i] for i in order[:2] if scores[i] >= self.floor]


def stages(text):
    """Split explicit outputs only. A runner-up alone never creates work."""
    router = default_router()
    steps = []
    task = scope(text.replace('\n',';'))
    action = r'(?:write|draft|calculate|compute|export|build|verify|create|check|compare|summarize|design|make|edit|test|translate|audit|fix|generate|produce|plot|render|analyze|analyse|print|record|review|plan|schedule)\b'
    split = r'[;]+|(?:[,!?\.]|\b(?:and then|then|and|before|after))\s+(?=' + action + ')'
    clauses = re.split(split, task, flags=re.ASCII)
    if len(clauses) == 2 and re.search(r'\bafter\s+' + action, task):
        clauses.reverse()
    for clause in clauses:
        clause = clause.strip(' ,.')
        if not clause or re.match(r"(?:do not|don't|never|no need to|avoid)\b", clause):
            continue
        scores = router.scores(clause)
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        first, second = order[:2]
        if scores[first] < router.floor:
            if len(clauses)>1 and re.match(action,clause):
                steps.append(dict(guide=None, margin=scores[first]-router.floor, review=True))
            continue
        gap = scores[first] - max(router.floor, scores[second])
        steps.append(dict(guide=router.labels[first], margin=gap, review=gap < 64))
    priority = ['continuity','evidence','analysis','experiments','decisions','coordination',
                'engineering','communication','production','delivery','verification']
    if all(s['guide'] for s in steps) and not re.search(r'\b(?:then|first|before|after)\b', task):
        steps.sort(key=lambda s:priority.index(s['guide']))
    for i, step in enumerate(steps):
        step['after'] = [i] if i else []
        step['id'] = i + 1
    return steps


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
