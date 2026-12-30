#!/usr/bin/env python3
"""Run independent read-only checks for files under a local manifest directory."""

import argparse
import csv
import json
from pathlib import Path
import sys
import zipfile
import zlib

sys.dont_write_bytecode = True
import media
from check import LIMIT, distinct, finite, inspect_csv, inspect_json, inspect_text, inspect_zip, require, text_body

TOOLS = {
    "text": (inspect_text, {"max_words": None, "lines": None, "max_chars": None,
                            "max_width": None, "contains": [], "exclude": []}),
    "csv": (inspect_csv, {"header": None, "rows": None, "unique": []}),
    "json": (inspect_json, {"keys": None, "one_line": False}),
    "zip": (inspect_zip, {"members": None}),
}
AV_RULES = {"channels", "sample_rate", "duration", "tolerance", "require_audio"}
MEDIA_RULES = {
    "image": {"width", "height"},
    "audio": AV_RULES,
    "video": AV_RULES | {"width", "height"},
    "document": {"pages"},
    "table": {"rows"},
}
ERRORS = (ValueError, OSError, RuntimeError, csv.Error, zipfile.BadZipFile,
          EOFError, OverflowError, zlib.error)


def options_for(kind, provided):
    inspect, defaults = TOOLS[kind]
    require(isinstance(provided, dict), "Rules must be an object")
    require(set(provided) <= set(defaults), "Unknown rule for this file type")
    for key, value in provided.items():
        if key == "one_line":
            require(type(value) is bool, "one_line must be a boolean")
        elif key in {"max_words", "lines", "max_chars", "max_width", "rows"}:
            require(type(value) is int and value >= 0, f"{key} must be a nonnegative integer")
        else:
            require(isinstance(value, list) and all(isinstance(v, str) and v for v in value),
                    f"{key} must be a list of nonempty strings")
    return inspect, argparse.Namespace(**{**defaults, **provided})


def media_options(kind, rules):
    require(isinstance(rules, dict), "Rules must be an object")
    require(set(rules) <= MEDIA_RULES[kind], "Unknown rule for this file type")
    require("tolerance" not in rules or "duration" in rules, "tolerance requires duration")
    for key, value in rules.items():
        if key == "require_audio":
            require(type(value) is bool, "require_audio must be a boolean")
        elif key in {"duration", "tolerance"}:
            require(type(value) in (int, float) and finite(value) >= 0,
                    f"{key} must be a finite nonnegative number")
        else:
            require(type(value) is int and value >= 0, f"{key} must be a nonnegative integer")
    options = argparse.Namespace(kind=kind, width=None, height=None, channels=None,
                                 sample_rate=None, duration=None, tolerance=0.05,
                                 require_audio=False, pages=None, rows=None)
    vars(options).update(rules)
    return options


def verify(base, item, probe=None):
    require(isinstance(item, dict) and set(item) <= {"file", "kind", "rules"}, "Unexpected check format")
    name, kind = item.get("file"), item.get("kind")
    require(isinstance(name, str) and name and not Path(name).is_absolute(), "Use a relative file name")
    require(isinstance(kind, str) and (kind in TOOLS or kind in MEDIA_RULES),
            "Choose one of " + ", ".join([*TOOLS, *MEDIA_RULES]))
    rules = item.get("rules", {})
    path = (base/name).resolve()
    require(base in path.parents and path.is_file(), "Missing file or path outside the manifest directory")
    require(path.stat().st_size <= LIMIT, "File exceeds 16 MiB")
    if kind in MEDIA_RULES:
        options = media_options(kind, rules)
        facts = media.inspect_file(path, probe=probe in ("ffprobe", "gstreamer"),
                                   gstreamer=probe == "gstreamer")
        media.verify(facts, options)
        if facts["status"] != "pass":
            issues = [key + " " + state for key, state in facts["checks"].items() if state != "pass"]
            facts["error"] = "; ".join(facts["errors"] + issues)
        return facts
    inspect, options = options_for(kind, rules)
    return inspect(path if kind == "zip" else text_body(path), options)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--probe", choices=("ffprobe", "gstreamer"),
                        help="Enable the selected media tool and pdfinfo for trusted local files")
    args = parser.parse_args()
    try:
        path = args.manifest.resolve()
        require(path.is_file() and path.stat().st_size <= LIMIT, "Expected a small manifest")
        jobs = json.loads(text_body(path), object_pairs_hook=distinct, parse_constant=finite, parse_float=finite)
        require(isinstance(jobs, list) and 0 < len(jobs) <= 256, "Provide between 1 and 256 checks")
    except ERRORS as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    results = []
    for index, item in enumerate(jobs, 1):
        row = {"check": index}
        if isinstance(item, dict) and isinstance(item.get("file"), str):
            row["file"] = item["file"]
        try:
            facts = verify(path.parent, item, args.probe)
            row.update(ok="error" not in facts, **facts)
        except ERRORS as exc:
            row.update(ok=False, error=str(exc))
        results.append(row)
    passed = sum(r["ok"] for r in results)
    print(json.dumps({"ok": passed == len(results), "passed": passed, "total": len(results),
                      "results": results}, indent=2))
    return int(passed != len(results))


if __name__ == "__main__":
    sys.exit(main())
