# liora-skill 1.0.1 verification

These checks cover the files in the complete kit. Use them to verify your copy or investigate an unexpected guide suggestion.

## Guide selection

The local selector ranks up to two guides for each English request. A first-choice match means the top suggestion matches the assigned label. Top two counts a match in either position. For a request labeled `none`, only an empty list counts. These measures describe guide selection. They cannot establish whether an answer is correct.

| Request set | Requests | First choice | Top two |
| --- | ---: | ---: | ---: |
| Regression checks | 1,044 | 1,044 | 1,044 |
| Related variants | 44 | 30 | 37 |
| Independent general tasks | 144 | 123 | 130 |
| Independent paired tasks | 110 | 100 | 107 |

The regression inputs were available during development. The other sets were held back until the selector was frozen. The 44 variants target difficult cases. The two independent sets contain 254 synthetic tasks, with 223 first-choice matches and 237 top-two matches. The paired set covers 55 topic pairs with different goals. Results can differ on real requests, especially when several guides apply. Choose a guide manually if the suggestion misses the intended result.

## Scope

- The complete kit includes 80 Python tests and 28 planning scenarios. The browser and Python checks compare both ranked choices for all 1,342 requests, including incorrect suggestions.
- The [sample poster](examples/poster.png) and [schedule](examples/schedule.csv) agree on capacity and disagree on the start time. The reconciliation example deliberately leaves that fact unresolved.
- The [mixed-file example](examples/mixed-checks.json) covers text, structured data, images, audio, PDF and video. Six checks pass with the default settings. Two additional checks require local media tools. Verify meaning and visual quality separately.
- The project archives contain the same skill under different folder paths. Testing covered file layouts and local tools. Live client discovery, model behavior and available permissions depend on your environment.

## Run the checks

Run the commands from the extracted kit. Use Python 3.8 or later. The optional media checks need GStreamer and pdfinfo. Only run external probes on trusted files.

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
