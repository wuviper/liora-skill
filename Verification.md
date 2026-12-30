# liora-skill 1.1.0 verification

These checks cover the files in the complete kit. Use them to verify your copy or investigate an unexpected guide suggestion.

See the [sealed evaluation](BENCHMARK.md) for fresh requests. Local release checks covered 1,378 development requests (the 1,342 below and 36 additional cases) and all 25 built-in examples. All matched at rank one. The additional 36 cases are outside this kit.

## Guide selection

The local selector ranks up to two guides for each English request. A first-choice match means the top suggestion matches the assigned label. Top two counts a match in either position. For a request labeled `none`, only an empty list counts. These measures describe guide selection. They cannot establish whether an answer is correct.

| Request set | Requests | First choice | Top two |
| --- | ---: | ---: | ---: |
| Regression checks | 1,044 | 1,044 | 1,044 |
| Related variants | 44 | 44 | 44 |
| General regression | 144 | 144 | 144 |
| Paired regression | 110 | 110 | 110 |

All 1,342 inputs are development regression cases. The 45 earlier misses informed feature design. This score cannot estimate performance on fresh requests. Historical pilot results describe an earlier public build only.

## Scope

- The complete kit includes Python tests and 28 planning scenarios. The browser and Python checks compare both ranked choices for all 1,342 requests.
- The [sample poster](examples/poster.png) and [schedule](examples/schedule.csv) agree on capacity and disagree on the start time. The reconciliation example deliberately leaves that fact unresolved.
- The [mixed-file example](examples/mixed-checks.json) covers text, structured data, images, audio, PDF and video. Six checks pass with the default settings. Two additional checks require local media tools. Verify meaning and visual quality separately.
- The project archives contain the same skill under different folder paths. Testing covered file layouts and local tools. Live client discovery, model behavior and available permissions depend on your environment.

## Run the checks

Use Node.js 18 or newer on PATH alongside Python for automatic selection. Run the browser harness with Node.js 22 or newer. The local selector includes [model notes and prerequisites](liora-skill/references/selection.md).

Run the commands from the extracted kit. Use Python 3.8 or later. The full test suite needs pdfinfo for the PDF audit and GStreamer for media discovery. On Ubuntu install `poppler-utils`, `gstreamer1.0-plugins-base-apps` and `gstreamer1.0-plugins-good`. Only run external probes on trusted files.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/test_planning.py liora-skill/scripts
python3 -B examples/check_cues.py
python3 -B liora-skill/scripts/check_set.py examples/mixed-checks.json --probe gstreamer
```

The two following checks deliberately return 1. Inspect unresolved time claims in the first and unknown media properties in the second.

```sh
python3 -B liora-skill/scripts/reconcile.py --min-origins 2 examples/S1-notes.json examples/S2-notes.json
python3 -B liora-skill/scripts/check_set.py examples/mixed-checks.json
```

Browser checks use a temporary profile and a local debugging connection. The supplied harness expects Chrome at `/usr/bin/google-chrome` and Node with built-in WebSocket support.

```sh
work=$(mktemp -d)
node tests/browser/test-ui.mjs "$PWD/liora-skill.html" "$work"
node tests/browser/verify-ui.mjs "$PWD/liora-skill.html" "$work"
for group in regression holdout transfer sealed-a sealed-b targeted blind-general blind-pairs
do
  source_file="tests/browser/$group.json"
  node tests/browser/perf.mjs "$PWD/liora-skill.html" "$work" "$work/$group.json" "$source_file"
  python3 -B tests/browser/compare.py "$work/$group.json" "$source_file"
done
```
