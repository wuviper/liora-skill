# Local media acceptance

Run the helper from the skill directory. It reads regular local files and returns JSON metadata. Paths appear in CLI output. File contents, tags, document titles and parser diagnostics stay out of the report. Redact private filenames before sharing a report.

```sh
python3 scripts/media.py inspect --no-probe cover.png narration.wav brief.pdf
python3 scripts/media.py verify cover.png --kind image --width 1600 --height 900
python3 scripts/media.py verify narration.wav --channels 1 --sample-rate 48000 --duration 30 --tolerance 0.1
python3 scripts/media.py verify cut.mp4 --kind video --width 1920 --height 1080 --require-audio
python3 scripts/media.py verify brief.pdf --pages 6
python3 scripts/media.py verify inventory.csv --rows 51
```

Use `--no-probe` with either command to keep inspection entirely in Python. For trusted local files the default also uses available `pdfinfo` and `ffprobe` binaries with a ten second timeout per probe. No downloads, viewers, macros or archive extraction are needed. Both probes read standard input. The media probe restricts input to the pipe protocol and selects a demuxer from the file signature. A nonseekable input can hide metadata. Use an isolated environment for hostile or unusually large inputs. The helper is not a security scanner or a sandbox.

### Optional GStreamer fallback

If FFprobe is unavailable or cannot seek in the input, use `--gstreamer` on trusted local audio and video. This selects the installed `gst-discoverer-1.0` for supported media containers. It receives a resolved local file URI and can load local codec plugins. Discovery has a ten second process limit and a 64 KiB output limit. Missing tools or unusable stream information leave the kind inferred and the checks unverified. The Python equivalent is `inspect_file(path, gstreamer=True)`. The `--no-probe` flag or `probe=False` takes precedence.

From the skill directory, check the bundled example with the following command.

```sh
python3 scripts/media.py verify --gstreamer ../examples/clip.webm --kind video --width 160 --height 90 --duration 2 --require-audio
```

## Read the result

`inspect` accepts one or more paths and prints an array in input order. `verify` accepts one path and adds `checks` and `status` to a single object. A pass covers only the explicit constraints. Check warnings even when the command succeeds. A wrong extension is a warning. Rename or re-export before handoff if the recipient requires a particular suffix.

| Exit | Meaning |
| --- | --- |
| 0 | Inspection identified the kind, or every requested check passed |
| 1 | A read or parsing error occurred, or a requested value differed |
| 2 | Invalid command arguments |
| 3 | Unknown or inferred kind, absent evidence for a requested check, or no checks requested |

Errors take precedence over missing evidence. Treat missing fields as unknown. For example, a video container with `kind_inferred` set to true might contain only audio. Keep the result unverified until a stream probe succeeds. An audio stream can contain silence.

For Python integrations, import `inspect_file` from `scripts/media.py` and call `inspect_file(path, probe=False)` with a `pathlib.Path` to disable subprocesses. The dictionary always includes `kind`, `format`, `bytes`, `evidence`, `errors` and `warnings`. An unreadable file has a null byte count. The caller retains the path. Supported kind checks are `image`, `audio`, `video`, `document`, `table` and `text`.

## Evidence and boundaries

- PNG inspection checks chunk checksums and inflates noninterlaced default image data to check scanline sizes and filter codes. Limits are 16 MiB per chunk and for compressed image data, and 64 MiB for inflated scanlines. JPEG, GIF and WebP checks use structural markers and encoded dimensions. Inspect the actual rendering for orientation, transparency, animation, crop and visual defects.
- PCM WAV inspection reads the final declared frame. Other WAV encodings may fail. For MP4 and MOV with a file type box, Matroska and WebM, AVI, Ogg, FLAC, MP3 and ADTS AAC, stream details depend on the local probe. The reported dimensions and audio settings use the first relevant streams, excluding attached covers. Duration uses container seconds when available, then the first available stream duration. The default absolute tolerance is 0.05 seconds. Check playback, synchronization, loudness and the ending separately.
- PDF inspection looks for the header and end marker. Page count needs a successful local probe. Office recognition uses ZIP member names for DOCX, PPTX and XLSX. It does not establish that all parts are intact or that pages render correctly. Check layout in a trusted renderer.
- UTF-8 text inspection is limited to 16 MiB. CSV and TSV use their suffix to choose a delimiter and require consistent column counts. Rows include the header and exclude empty records. Quoted line breaks stay in one record. A one-column file is valid. Check intended column names, units and formulas separately.
