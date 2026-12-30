"""Combine evidence recorded by reviewers without resolving disputes by vote."""

import argparse
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import sys


KINDS = {"text", "table", "image", "audio", "video", "document"}
UNITS = {
    "mm": ("m", Fraction(1, 1000)), "cm": ("m", Fraction(1, 100)), "km": ("m", 1000),
    "ms": ("s", Fraction(1, 1000)), "min": ("s", 60),
    "g": ("kg", Fraction(1, 1000)), "mg": ("kg", Fraction(1, 1000000)),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"duplicate field {key!r}")
        result[key] = value
    return result


def fields(obj, required, optional=""):
    check(isinstance(obj, dict), "expected an object")
    missing = set(required.split()) - obj.keys()
    extra = obj.keys() - set((required + " " + optional).split())
    check(not missing, f"missing fields {sorted(missing)}")
    check(not extra, f"unknown fields {sorted(extra)}")


def label(value):
    check(isinstance(value, str) and value and value.strip() == value,
          f"expected nonempty text without outer whitespace, got {value!r}")
    return value


def number(value, signed=False):
    check(type(value) in (int, Decimal), "expected a JSON number")
    decimal = Decimal(value)
    check(decimal.is_finite(), "nonfinite number")
    digits = decimal.as_tuple()
    check(abs(digits.exponent) <= 1000 and len(digits.digits) <= 1000,
          "extreme exponent or precision")
    check(signed or value >= 0, "negative tolerance or local time")
    return Fraction(value)


def interval(center, radius):
    return center - radius, center + radius


def disjoint(ranges):
    return bool(ranges) and max(lo for lo, hi in ranges) > min(hi for lo, hi in ranges)


def parse_parts(named_payloads):
    sources, groups = {}, {}
    for path, payload in named_payloads:
        try:
            part = json.loads(payload,
                              object_pairs_hook=unique_fields, parse_float=Decimal,
                              parse_constant=lambda token: check(False, f"invalid number {token}"))
            fields(part, "reviewer sources claims", "required")
            reviewer = label(part["reviewer"])
            for name in ("sources", "claims", "required"):
                check(isinstance(part.get(name, []), list), f"{name} must be an array")
            for key in part.get("required", []):
                groups.setdefault(label(key), [])
            for source in part["sources"]:
                fields(source, "id kind", "same_as offset_s")
                sid, kind = label(source["id"]), label(source["kind"])
                check(kind in KINDS, f"unknown kind {kind}")
                if "same_as" in source:
                    label(source["same_as"])
                if "offset_s" in source:
                    check(kind in ("audio", "video"), "offset requires audio or video")
                    source["offset_s"] = number(source["offset_s"], signed=True)
                check(sources.setdefault(sid, source) == source, f"inconsistent source {sid}")
            for claim in part["claims"]:
                fields(claim, "key value basis", "source locator unit tolerance at_s time_tolerance_s")
                groups.setdefault(label(claim["key"]), []).append(dict(claim, reviewer=reviewer))
        except ValueError as exc:
            raise ValueError(f"{path} {exc}") from exc
    check(groups, "no claims or required facts")
    return sources, groups


def origins(sources, *, strict=True):
    """Resolve copy chains. In tolerant mode mark every broken chain with None."""
    roots = {}
    for sid in sources:
        seen = set()
        while sid not in roots:
            if sid not in sources or sid in seen:
                if strict:
                    raise ValueError(f"unknown or cyclic original source {sid}")
                sid = None
                break
            seen.add(sid)
            if "same_as" not in sources[sid]:
                break
            sid = sources[sid]["same_as"]
        roots.update(dict.fromkeys(seen, roots.get(sid, sid)))
    return roots


def load_parts(named_payloads):
    sources, groups = parse_parts(named_payloads)
    return sources, groups, origins(sources)


def check_minimum(min_origins):
    check(type(min_origins) is int and min_origins >= 1,
          "min_origins must be a positive integer")


def assess(rows, sources, roots, min_origins=1):
    issues, observed = set(), set()
    literals, measurements, times = {}, {}, []
    for row in rows:
        basis = row["basis"]
        check(basis in ("observed", "inferred"), "invalid basis")
        sid = row.get("source")
        for field in ("source", "locator"):
            if field not in row:
                issues.add("missing_" + field)
            else:
                label(row[field])
        if sid is not None:
            check(sid in sources, f"undeclared source {sid}")
            row["origin"] = roots[sid]
            if basis == "observed" and "locator" in row:
                observed.add(roots[sid])

        value = row["value"]
        if isinstance(value, (str, bool)):
            check("unit" not in row and "tolerance" not in row, "units require numbers")
            row["value_type"] = "text" if isinstance(value, str) else "boolean"
            literals.setdefault(row["value_type"], set()).add(
                label(value) if isinstance(value, str) else value)
        else:
            row["value_type"] = "number"
            unit = label(row["unit"]) if "unit" in row else None
            base, factor = UNITS.get(unit, (unit, 1))
            measurements.setdefault(base, []).append(interval(
                number(value, signed=True) * factor, number(row.get("tolerance", 0)) * factor))

        if "at_s" in row:
            check(sid and sources[sid]["kind"] in ("audio", "video"),
                  "at_s requires an audio or video source")
            stamp = number(row["at_s"]) + sources[sid].get("offset_s", 0)
            row["aligned_s"] = str(stamp)
            times.append(interval(stamp, number(row.get("time_tolerance_s", 0))))
        else:
            check("time_tolerance_s" not in row, "time tolerance requires at_s")

    if not observed:
        issues.add("missing_observation")
    elif len(observed) < min_origins:
        issues.add("insufficient_origins")
    if len(literals) + len(measurements) > 1:
        issues.add("incompatible_types_or_units")
    if any(len(group) > 1 for group in literals.values()) or any(map(disjoint, measurements.values())):
        issues.add("value_conflict")
    if disjoint(times):
        issues.add("time_conflict")
    if times and len(times) < len(rows):
        issues.add("missing_time")
    return {"observed_origins": sorted(observed), "claims": sorted(rows, key=encode)}, sorted(issues)


def encode(data):
    return json.dumps(data, sort_keys=True, default=str)


def merge(named_payloads, *, min_origins=1):
    """Compare (label, JSON text) pairs in memory and return a JSON-safe report."""
    check_minimum(min_origins)
    return report(*load_parts(named_payloads), min_origins)


def report(sources, groups, roots, min_origins):
    facts, issues = {}, {}
    for key, rows in sorted(groups.items()):
        try:
            facts[key], problems = assess(rows, sources, roots, min_origins)
        except ValueError as exc:
            raise ValueError(f"fact {key!r} {exc}") from exc
        if problems:
            issues[key] = problems
    return json.loads(encode({"status": "unresolved" if issues else "supported",
                              "min_origins": min_origins, "sources": sources,
                              "facts": facts, "issues": issues}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", nargs="+", help="JSON review files")
    parser.add_argument("--min-origins", type=int, default=1,
                        help="minimum distinct observed origins per key (default 1)")
    args = parser.parse_args()
    try:
        parts = ((p, Path(p).read_text(encoding="utf-8")) for p in args.parts)
        report = merge(parts, min_origins=args.min_origins)
        print(encode(report))
        return int(bool(report["issues"]))
    except (OSError, ValueError, RecursionError, ArithmeticError) as exc:
        print(encode({"status": "invalid", "error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
