"""Compare a cue sheet with the two impulses in the sample PCM recording."""
import csv
import json
from pathlib import Path
import struct
import sys
import wave

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "liora-skill" / "scripts"))
from review_team import collect


def observations(sid, kind, readings):
    return {"reviewer": kind + " reader", "sources": [{"id": sid, "kind": kind}],
            "claims": [dict(key=k, source=sid, locator=loc, value=v, unit=u, basis="observed")
                       for k, v, u, loc in readings]}


def sheet(question, sid, path, keys):
    with path.open(encoding="utf-8", newline="") as f:
        rows = [(row["cue"], int(row["time_ms"]), "ms", "B" + str(i))
                for i, row in enumerate(csv.DictReader(f), 2)]
    return observations(sid, "table", rows)


def pulses(question, sid, path, keys):
    with wave.open(str(path), "rb") as f:
        if f.getnchannels() != 1 or f.getsampwidth() != 2:
            raise ValueError("Expected mono 16-bit PCM")
        rate = f.getframerate()
        raw = f.readframes(f.getnframes())
    frames = [i for i, (v,) in enumerate(struct.iter_unpack("<h", raw)) if abs(v) > 2000]
    if len(frames) != 2:
        raise ValueError("Expected two isolated impulses")
    return observations(sid, "audio", [(key, i / rate, "s", "PCM sample " + str(i))
                                        for key, i in zip(keys, frames)])


def compare(path=HERE / "cues.csv", parallel=True):
    return collect("Compare the first and last cues with the recording.",
                   [("table", path), ("audio", HERE / "markers.wav")],
                   {"audio": pulses, "table": sheet}, ["first", "last"], parallel=parallel)


if __name__ == "__main__":
    result = compare()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["evidence_complete"] else 1)
