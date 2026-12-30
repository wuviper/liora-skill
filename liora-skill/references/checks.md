# Optional file checks

Run from the skill directory with Python 3.8 or later. Give the path to an existing file before the options. The checker reads the file locally and prints a JSON result. Exit code 0 means the requested checks passed, 1 means the file failed or could not be read, and 2 signals incorrect command syntax.

```sh
python3 scripts/check.py text note.txt --max-words 55 --lines 1 --contains Friday --exclude confidential
python3 scripts/check.py json record.json --keys id title rooms loaned --one-line
python3 scripts/check.py csv sales.csv --header day shop units --rows 12 --unique day shop
python3 scripts/check.py zip bundle.zip --members brief.md results.csv
```

- Text counts whitespace-separated tokens and lines using Python splitlines. Required phrases are literal and case-sensitive. Excluded phrases are case-insensitive substrings. Repeat either option to check multiple phrases. Do not put secrets in command arguments.
- JSON rejects duplicate keys, non-finite values and floating-point overflow. An optional exact root key set ignores order. Check field types and values separately.
- CSV expects comma-separated data with distinct nonblank headers and rectangular rows. It preserves raw strings, including leading zeros. Optional key columns form one composite key. Blank key components and repeated keys fail. Row counts exclude the header. Quoted multiline fields count as one record.
- ZIP reads checksums without extracting files. The member test compares file paths only. Duplicate paths ignoring case, symbolic links and nonportable paths may fail. Inspect the files with their actual readers too.

Use small, trusted local files only. Input and expanded ZIP contents are each limited to 16 MiB. Text formats use UTF-8 with an optional byte order mark. For larger files or different rules, use an appropriate reader. A successful structural check cannot establish the truth of a claim or the safety of a file.

## Check length and related files

For an exact one-line display, run `python3 scripts/check.py text sign.txt --lines 1 --max-width 42`. Width counts Unicode code points in each line, including spaces and punctuation. For the whole file use `--max-chars`, which includes line endings. Neither measure predicts pixel width. Use the real display for that.

For several independent checks, place a JSON list in the same directory as the finished files. Paths are relative to the list. Run `python3 scripts/check_set.py checks.json`. The result gives each check a number, filename and outcome. Independent checks still run when a file fails. The process exits zero only when all pass.

```json
[
  {"file":"sign.txt","kind":"text","rules":{"lines":1,"max_width":42,"contains":["Gallery"]}},
  {"file":"visits.csv","kind":"csv","rules":{"header":["day","guests"],"unique":["day"],"rows":2}},
  {"file":"status.json","kind":"json","rules":{"keys":["day","open"],"one_line":true}}
]
```

Use the sample in the kit's examples folder to try it. The list accepts 1 to 256 entries. It reads local files and never runs commands from the list. Rules have the same names as the single-file options with underscores replacing hyphens. List-valued rules use arrays, including contains and exclude. Unknown options fail. Use separate entries for multiple independent checks on one file. Review missed checks before delivery.

## Mix media and file checks

Run these from the kit root. The first command uses Python alone. Choose either of the other commands only for trusted local files. Each enables the named media reader and `pdfinfo` for PDFs. The manifest cannot select tools.

```sh
python3 liora-skill/scripts/check_set.py examples/mixed-checks.json
python3 liora-skill/scripts/check_set.py examples/mixed-checks.json --probe gstreamer
python3 liora-skill/scripts/check_set.py examples/mixed-checks.json --probe ffprobe
```

The sample passes six of eight checks by default. PDF page count and WebM streams remain unverified. Missing tools or codecs can leave requested facts unverified or cause parsing to fail. Either outcome sets that entry's `ok` to false and the batch exit code to 1. Later entries still run. Review `checks`, `warnings` and `evidence` for details.

Each entry checks its declared kind even with no rules. Use nonnegative integers for counts and dimensions.

| Kind | Optional rules |
| --- | --- |
| image | `width`, `height` in pixels |
| audio | `channels`, `sample_rate` in Hz, `duration`, `tolerance`, `require_audio` |
| video | All image and audio rules |
| document | `pages` for PDFs |
| table | `rows` counts nonempty CSV or TSV records including the header. The separate `csv` check excludes the header. |

Use nonnegative seconds for `duration` and its absolute `tolerance` (default 0.05 seconds). Set `require_audio` to true to require an audio stream. Metadata checks cannot confirm playback or content quality.
