"""Read local file metadata and check explicit delivery requirements."""

import argparse
import csv
import io
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from threading import Timer
import wave
import zipfile
import zlib


LIMIT = 16 * 1024 * 1024
KINDS = ("image", "audio", "video", "document", "table", "text", "unknown")
EXT = {
    "png": "png apng", "jpeg": "jpg jpeg jpe", "gif": "gif", "webp": "webp",
    "wav": "wav wave", "pdf": "pdf", "docx": "docx", "pptx": "pptx",
    "xlsx": "xlsx", "csv": "csv", "tsv": "tsv", "text": "txt md json log xml html",
    "mp4": "mp4 m4a m4v mov 3gp", "matroska": "mkv mka webm", "ogg": "ogg oga ogv opus",
    "mp3": "mp3", "flac": "flac", "avi": "avi", "aac": "aac",
}


def check(condition):
    if not condition:
        raise ValueError("Invalid or incomplete structure")


def read_exact(f, n):
    data = f.read(n)
    check(len(data) == n)
    return data


def png(f, result):
    f.seek(8)
    compressed = bytearray()
    first = True
    while True:
        n, tag = struct.unpack(">I4s", read_exact(f, 8))
        check(n <= LIMIT and f.tell() + n + 4 <= result["bytes"])
        data = read_exact(f, n)
        check(zlib.crc32(data, zlib.crc32(tag)) == int.from_bytes(read_exact(f, 4), "big"))
        if first:
            check(tag == b"IHDR" and n == 13)
            w, h, depth, color, compression, filt, interlace = struct.unpack(">IIBBBBB", data)
            depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
            check(w and h and depth in depths.get(color, ()) and not compression and not filt and interlace < 2)
            result.update(width=w, height=h)
            first = False
        elif tag == b"IDAT":
            check(len(compressed) + n <= LIMIT)
            compressed.extend(data)
        elif tag == b"IEND":
            check(n == 0 and compressed)
            break
        elif tag == b"acTL":
            result["warnings"].append("Only the default PNG image is checked")
    stride = 1 + (w * depth * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color] + 7) // 8
    if interlace or stride * h > 4 * LIMIT:
        result["warnings"].append("Interlaced or large PNG scanlines were not checked")
        return
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, stride * h + 1)
    check(decoder.eof and not decoder.unused_data and len(raw) == stride * h)
    check(max(raw[::stride]) <= 4)
    result["evidence"].append("png_crc_and_inflated_scanlines")


def jpeg(f, result):
    f.seek(-2, 2)
    check(f.read() == b"\xff\xd9")
    f.seek(2)
    while f.tell() < LIMIT:
        check(read_exact(f, 1) == b"\xff")
        code = read_exact(f, 1)[0]
        while code == 255 and f.tell() < LIMIT:
            code = read_exact(f, 1)[0]
        size = int.from_bytes(read_exact(f, 2), "big")
        check(size >= 2 and f.tell() + size <= result["bytes"])
        if code in (192, 193, 194, 195, 197, 198, 199, 201, 202, 203, 205, 206, 207):
            _, h, w, components = struct.unpack(">BHHB", read_exact(f, 6))
            check(size == 8 + 3 * components and components and w and h)
            result.update(width=w, height=h)
            f.seek(-6, 1)
        if code == 218:
            check("width" in result and size >= 8 and f.tell() + size < result["bytes"])
            return
        f.seek(size - 2, 1)
    raise ValueError


def webp(b, result):
    n = result["bytes"]
    check(int.from_bytes(b[4:8], "little") + 8 == n)
    chunk = int.from_bytes(b[16:20], "little")
    check(20 + chunk <= n)
    if b[12:16] == b"VP8X":
        check(chunk == 10 and n > 38)
        w, h = (1 + int.from_bytes(b[i:i+3], "little") for i in (24, 27))
    elif b[12:16] == b"VP8L":
        check(chunk > 5 and b[20] == 47)
        size = int.from_bytes(b[21:25], "little")
        w, h = (size & 16383) + 1, ((size >> 14) & 16383) + 1
    else:
        check(chunk > 10 and b[12:16] == b"VP8 " and b[23:26] == b"\x9d\x01\x2a")
        w, h = (v & 16383 for v in struct.unpack("<HH", b[26:30]))
    check(w and h)
    result.update(width=w, height=h)


def wav(f, b, result):
    check(8 + int.from_bytes(b[4:8], "little") <= result["bytes"])
    f.seek(0)
    with wave.open(f, "rb") as data:
        frames = data.getnframes()
        rate, channels = data.getframerate(), data.getnchannels()
        check(frames and rate and channels)
        data.setpos(frames - 1)
        check(len(data.readframes(1)) == channels * data.getsampwidth())
        result.update(sample_rate=rate, channels=channels, duration=frames / rate, streams=["audio"])
        result["evidence"].append("pcm_last_frame")


def local_probe(f, args, result):
    binary = shutil.which(args[0])
    if not binary:
        result["warnings"].append(args[0] + " unavailable")
        return None
    f.seek(0)
    try:
        run = subprocess.run([binary] + args[1:], stdin=f, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=10, env={"LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        result["warnings"].append(args[0] + " unavailable or timed out")
        return None
    if run.returncode:
        result["errors"].append(args[0] + " could not parse this file")
        return None
    result["evidence"].append(args[0])
    return run.stdout


def gst_metadata(output):
    """Read only top-level duration and immediate stream properties."""
    lines = output.decode("utf-8", "replace").splitlines()
    if lines.count("Properties:") != 1:
        return None
    streams = []
    fields = {"Width": "width", "Height": "height", "Channels": "channels", "Sample rate": "sample_rate"}
    container = {}
    indent = None
    for line in lines[lines.index("Properties:") + 1:]:
        clock = re.fullmatch(r"  Duration: (\d{1,6}):([0-5]\d):([0-5]\d(?:\.\d{1,9})?)", line)
        if clock:
            h, m, s = clock.groups()
            container["duration"] = int(h) * 3600 + int(m) * 60 + float(s)
        header = re.fullmatch(r"( {2,12})(\w+) #\d+:.*", line)
        if header:
            indent = None
            if header[2] in ("audio", "video"):
                streams.append({"codec_type": header[2]})
                indent = len(header[1]) + 2
            continue
        field = re.fullmatch(r"( +)(Width|Height|Channels|Sample rate): (\d{1,9})(?: \([^)]*\))?", line)
        if field and len(field[1]) == indent:
            streams[-1][fields[field[2]]] = int(field[3])
    return dict(streams=streams, format=container) if streams else None


def gst_probe(f, result):
    binary = shutil.which("gst-discoverer-1.0")
    if not binary:
        result["warnings"].append("gst-discoverer-1.0 unavailable")
        return None
    path = Path(f.name).resolve(strict=True)
    uri = path.as_uri()
    if not path.is_file() or not uri.startswith("file:///") or uri.startswith("file:////"):
        raise OSError
    try:
        with subprocess.Popen([binary, "-t", "8", uri], stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              env={"LC_ALL": "C", "GST_DEBUG": "0"}) as proc:
            watchdog = Timer(10, proc.kill)
            watchdog.start()
            try:
                output = proc.stdout.read(65537)
                if len(output) > 65536:
                    proc.kill()
                    result["warnings"].append("GStreamer output exceeded 64 KiB")
                    return None
                meta = gst_metadata(output) if proc.wait() == 0 else None
            finally:
                watchdog.cancel()
    except OSError:
        meta = None
    if meta is None:
        result["warnings"].append("GStreamer discovery failed, timed out or returned no usable streams")
    else:
        result["evidence"].append("gst-discoverer-1.0")
    return meta


def av(f, fmt, result, suffix, probe, gstreamer):
    result.update(format=fmt)
    demux = {"mp4": "mov", "matroska": "matroska"}.get(fmt, fmt)
    output = local_probe(f, [
        "ffprobe", "-v", "error", "-protocol_whitelist", "pipe", "-threads", "1",
        "-f", demux, "-show_entries",
        "format=duration:stream=codec_type,width,height,channels,sample_rate,duration:stream_disposition=attached_pic",
        "-of", "json", "pipe:0"], result) if probe and not gstreamer else None
    meta = json.loads(output) if output is not None else None
    if probe and gstreamer:
        meta = gst_probe(f, result)
    if meta is None:
        audio = fmt in ("flac", "aac", "mp3") or suffix in ("mka", "m4a", "oga", "opus", "ogg")
        result.update(kind="audio" if audio else "video", kind_inferred=True)
        result["warnings"].append("Kind inferred from container and suffix only. Streams unverified")
        return
    streams = [s for s in meta.get("streams", []) if not s.get("disposition", {}).get("attached_pic")]
    types = [s.get("codec_type", "unknown") for s in streams]
    check("audio" in types or "video" in types)
    result.update(kind="video" if "video" in types else "audio", streams=types)
    for kind, fields in (("video", ("width", "height")), ("audio", ("channels", "sample_rate"))):
        if kind in types:
            stream = streams[types.index(kind)]
            for field in fields:
                value = int(stream.get(field) or 0)
                if value > 0:
                    result[field] = value
    for source in [meta.get("format", {})] + streams:
        value = source.get("duration")
        if value and value != "N/A" and math.isfinite(float(value)) and float(value) > 0:
            result["duration"] = float(value)
            break


def detect_av(b):
    if b[4:8] == b"ftyp":
        return "mp4"
    if b[:4] == b"RIFF" and b[8:12] == b"AVI ":
        return "avi"
    for prefix, fmt in ((b"OggS", "ogg"), (b"fLaC", "flac"), (b"\x1aE\xdf\xa3", "matroska"), (b"ID3", "mp3")):
        if b.startswith(prefix):
            return fmt
    if len(b) > 1 and b[0] == 255 and b[1] & 224 == 224:
        return "aac" if b[1] & 246 == 240 else "mp3"
    return None


def office(f, result):
    with zipfile.ZipFile(f) as archive:
        names = set(archive.namelist())
        if "[Content_Types].xml" in names:
            for part, fmt in (("word/document.xml", "docx"), ("xl/workbook.xml", "xlsx"),
                              ("ppt/presentation.xml", "pptx")):
                if part in names:
                    check(archive.getinfo(part).file_size > 0)
                    result.update(format=fmt, kind="table" if fmt == "xlsx" else "document")
                    result["evidence"].append("office_member_names")
                    return


def textual(f, suffix, result):
    if result["bytes"] > LIMIT:
        result["warnings"].append("Text inspection exceeds the size limit")
        return
    f.seek(0)
    try:
        content = f.read(LIMIT + 1).decode("utf-8-sig")
    except UnicodeDecodeError:
        return
    if not content.strip() or re.search(r"[\x00-\x08\x0b\x0e-\x1f\x7f]", content):
        return
    result.update(kind="text", format="text")
    result["evidence"].append("utf8")
    if suffix in ("csv", "tsv"):
        result.update(kind="table", format=suffix)
        records = csv.reader(io.StringIO(content, newline=""), delimiter="," if suffix == "csv" else "\t", strict=True)
        rows = 0
        for record in records:
            if not record:
                continue
            if rows == 0:
                columns = len(record)
            check(len(record) == columns)
            rows += 1
        check(rows)
        result.update(rows=rows, columns=columns)
        result["evidence"].append("rectangular_records")


def inspect_stream(f, suffix, result, probe, gstreamer):
    n = f.seek(0, 2)
    result["bytes"] = n
    check(n)
    f.seek(0)
    b = f.read(64)
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        result.update(format="png", kind="image")
        png(f, result)
    elif b.startswith(b"\xff\xd8"):
        result.update(format="jpeg", kind="image")
        jpeg(f, result)
    elif b.startswith((b"GIF87a", b"GIF89a")):
        result.update(format="gif", kind="image")
        w, h = struct.unpack("<HH", b[6:10])
        f.seek(-1, 2)
        check(w and h and n >= 28 and f.read() == b";")
        result.update(width=w, height=h)
    elif b.startswith(b"RIFF") and b[8:12] == b"WEBP":
        result.update(format="webp", kind="image")
        webp(b, result)
    elif b.startswith(b"RIFF") and b[8:12] == b"WAVE":
        result.update(format="wav", kind="audio")
        wav(f, b, result)
    elif b.startswith(b"%PDF-"):
        result.update(format="pdf", kind="document")
        f.seek(max(0, n - 1024))
        check(b"%%EOF" in f.read(1024))
        info = local_probe(f, ["pdfinfo", "-"], result) if probe else None
        if info:
            match = re.search(rb"^Pages:\s+(\d+)", info, re.M)
            if match:
                result["pages"] = int(match[1])
    elif b.startswith(b"PK\x03\x04"):
        office(f, result)
    elif detect_av(b):
        av(f, detect_av(b), result, suffix, probe, gstreamer)
    else:
        textual(f, suffix, result)
    if result["kind"] == "image":
        result["evidence"].append("image_structure")


def inspect_file(path, *, probe=True, gstreamer=False):
    """Return metadata only. Errors and warnings contain no source excerpts."""
    path = Path(path)
    suffix = path.suffix.lower().lstrip(".")
    result = dict(kind="unknown", format="unknown", bytes=None, evidence=[], warnings=[], errors=[])
    try:
        if not path.is_file():
            raise OSError
        with path.open("rb") as f:
            inspect_stream(f, suffix, result, probe, gstreamer)
    except OSError:
        result["errors"].append("Cannot read a regular local file")
    except (ValueError, EOFError, IndexError, struct.error, zlib.error, csv.Error, wave.Error, zipfile.BadZipFile):
        result["errors"].append("Empty, malformed, truncated, unsupported or over a parser limit")
    if result["kind"] == "unknown":
        result["warnings"].append("File kind unverified")
    if result["format"] in EXT and suffix and suffix not in EXT[result["format"]].split():
        result["warnings"].append("Filename extension does not match a recognized suffix for this format")
    return result


def verify(result, args):
    checks = {}
    for field in ("kind", "width", "height", "channels", "sample_rate", "pages", "rows", "duration"):
        target = getattr(args, field)
        if target is None:
            continue
        observed = result.get(field)
        if observed in (None, "unknown") or (field == "kind" and result.get("kind_inferred")):
            checks[field] = "unverified"
        elif field == "duration":
            checks[field] = "pass" if math.isclose(observed, target, rel_tol=0, abs_tol=args.tolerance) else "fail"
        else:
            checks[field] = "pass" if observed == target else "fail"
    if args.require_audio:
        checks["audio"] = ("unverified" if "streams" not in result else
                           "pass" if "audio" in result["streams"] else "fail")
    if result["errors"] or "fail" in checks.values():
        status = "fail"
    elif not checks or "unverified" in checks.values() or result["kind"] == "unknown":
        status = "unverified"
    else:
        status = "pass"
    result.update(checks=checks, status=status)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspector = commands.add_parser("inspect")
    inspector.add_argument("paths", type=Path, nargs="+")
    verifier = commands.add_parser("verify")
    for command in (inspector, verifier):
        command.add_argument("--no-probe", action="store_true", help="Disable optional local subprocesses")
        command.add_argument("--gstreamer", action="store_true", help="Select GStreamer for trusted local media")
    verifier.add_argument("path", type=Path)
    verifier.add_argument("--kind", choices=KINDS[:-1])
    for flag in ("width", "height", "channels", "sample-rate", "pages", "rows"):
        verifier.add_argument("--" + flag, type=int)
    verifier.add_argument("--duration", type=float)
    verifier.add_argument("--tolerance", type=float, default=0.05)
    verifier.add_argument("--require-audio", action="store_true")
    args = parser.parse_args(argv)
    options = dict(probe=not args.no_probe, gstreamer=args.gstreamer)
    if args.command == "inspect":
        output = [dict(path=str(path), **inspect_file(path, **options)) for path in args.paths]
        uncertain = any(r["kind"] == "unknown" or r.get("kind_inferred") for r in output)
        code = 1 if any(r["errors"] for r in output) else 3 if uncertain else 0
    else:
        for name, value in vars(args).items():
            if type(value) in (float, int) and (value < 0 or (type(value) is float and not math.isfinite(value))):
                parser.error(name + " must be finite and nonnegative")
        output = dict(path=str(args.path), **inspect_file(args.path, **options))
        verify(output, args)
        code = {"pass": 0, "fail": 1, "unverified": 3}[output["status"]]
    print(json.dumps(output, indent=2, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
