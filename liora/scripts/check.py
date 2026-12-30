#!/usr/bin/env python3
"""Read-only checks for small local deliverables. No network or extra packages."""

import argparse
import csv
import io
import json
import math
from pathlib import Path, PurePosixPath
import stat
import sys
import zipfile

LIMIT = 16 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def distinct(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def finite(token):
    value = float(token)
    require(math.isfinite(value), "Non-finite or out-of-range JSON number")
    return value


def text_body(path):
    raw = path.read_bytes()
    require(len(raw) <= LIMIT, "File exceeds 16 MiB")
    return raw.decode("utf-8-sig")


def count_words(text):
    step = 65536
    if len(text) <= step:
        return len(text.split())
    count = 0
    for start in range(0, len(text), step):
        count += len(text[start:start + step].split())
        if start and not text[start - 1].isspace() and not text[start].isspace():
            count -= 1
    return count


def inspect_text(text, args):
    # Splitting a large file into individual words can cost more than the file.
    # Keep split() semantics across chunk boundaries, including Unicode spaces.
    words = count_words(text)
    rows = text.splitlines()
    lines = len(rows)
    if args.max_words is not None:
        require(words <= args.max_words, f"Word count {words} exceeds {args.max_words}")
    if args.lines is not None:
        require(lines == args.lines, f"Found {lines} lines, expected {args.lines}")
    longest = max(map(len, rows), default=0)
    del rows
    if args.max_chars is not None:
        require(len(text) <= args.max_chars, f"Found {len(text)} characters, limit {args.max_chars}")
    if args.max_width is not None:
        require(longest <= args.max_width, f"Longest line has {longest} characters, limit {args.max_width}")
    for index, term in enumerate(args.contains, 1):
        require(term in text, f"Required phrase {index} is missing")
    folded = text.casefold() if args.exclude else ""
    for index, term in enumerate(args.exclude, 1):
        require(term.casefold() not in folded, f"Forbidden phrase {index} appears")
    return {"words": words, "lines": lines, "characters": len(text), "longest_line": longest}


def inspect_json(text, args):
    data = json.loads(text, object_pairs_hook=distinct, parse_constant=finite, parse_float=finite)
    if args.keys is not None:
        require(isinstance(data, dict), "Expected a root object")
        require(len(args.keys) == len(set(args.keys)), "Duplicate expected key")
        require(set(data) == set(args.keys), "Root keys differ from expected keys")
    if args.one_line:
        require(len(text.splitlines()) == 1, "Expected one physical line")
    return {"root": type(data).__name__}


def inspect_csv(text, args):
    rows = csv.reader(io.StringIO(text, newline=""), strict=True)
    header = next(rows, [])
    require(header and all(col.strip() for col in header), "Missing or blank CSV header")
    require(len(set(header)) == len(header), "Repeated CSV column")
    if args.header is not None:
        require(header == args.header, "CSV columns or order differ")
    keys = args.unique or []
    require(all(k in header for k in keys), "Unknown key column")
    indexes = [header.index(k) for k in keys]
    seen = set()
    count = 0
    for count, row in enumerate(rows, 1):
        require(len(row) == len(header), f"Wrong field count in record {count}")
        if indexes:
            identity = tuple(row[i] for i in indexes)
            require(all(s.strip() for s in identity), f"Blank key in record {count}")
            require(identity not in seen, f"Repeated key in record {count}")
            seen.add(identity)
    if args.rows is not None:
        require(count == args.rows, f"Found {count} records, expected {args.rows}")
    return {"columns": len(header), "records": count}


def inspect_zip(path, args):
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        require(sum(item.file_size for item in entries) <= LIMIT, "Expanded contents exceed 16 MiB")
        seen, files = set(), []
        for item in entries:
            name = item.filename
            parts = name.rstrip("/").split("/")
            require(name == item.orig_filename and "\\" not in name and ":" not in name
                    and not PurePosixPath(name).is_absolute()
                    and all(part not in ("", ".", "..") for part in parts),
                    "Invalid member path")
            require(not stat.S_ISLNK(item.external_attr >> 16), "Symbolic link in archive")
            key = name.rstrip("/").casefold()
            require(key not in seen, "Duplicate member path")
            seen.add(key)
            if not item.is_dir():
                files.append(name)
        require(files, "No files in archive")
        if args.members is not None:
            require(sorted(files) == sorted(args.members), "File list differs from expected list")
        require(archive.testzip() is None, "Member checksum failed")
        return {"files": len(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    text = modes.add_parser("text", help="Check word count, lines, or phrases")
    text.add_argument("--max-words", type=int)
    text.add_argument("--lines", type=int)
    text.add_argument("--max-chars", type=int, help="Count every Unicode code point including line endings")
    text.add_argument("--max-width", type=int, help="Limit code points per line without line endings")
    text.add_argument("--contains", action="append", default=[])
    text.add_argument("--exclude", action="append", default=[])
    js = modes.add_parser("json", help="Parse JSON and optionally compare root keys")
    js.add_argument("--keys", nargs="+")
    js.add_argument("--one-line", action="store_true")
    table = modes.add_parser("csv", help="Check CSV shape, record count and optional key")
    table.add_argument("--header", nargs="+")
    table.add_argument("--rows", type=int)
    table.add_argument("--unique", nargs="+")
    archive = modes.add_parser("zip", help="Read archive directory and verify checksums")
    archive.add_argument("--members", nargs="+")
    for part in (text, js, table, archive):
        part.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        require(args.file.is_file(), "Expected a regular file")
        require(args.file.stat().st_size <= LIMIT, "File exceeds 16 MiB")
        if args.mode == "zip":
            result = inspect_zip(args.file, args)
        else:
            inspect = {"text": inspect_text, "json": inspect_json, "csv": inspect_csv}[args.mode]
            result = inspect(text_body(args.file), args)
    except (ValueError, OSError, RuntimeError, csv.Error, zipfile.BadZipFile,
            EOFError, OverflowError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1
    print(json.dumps({"ok": True, **result}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
