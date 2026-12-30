# Reconcile independent reviews

Use this offline check when several reviewers or media describe the same facts. Read the original material with the available tools first. The checker compares submitted observations. It cannot open media, verify a locator or discover undeclared copies.

From the kit root, run the example with Python 3.8 or later.

```sh
python3 liora-skill/scripts/reconcile.py examples/review.json
```

The example returns 1. Two records disagree about the seal and the mass has no evidence. The width agrees after conversion. The image crop and its original count once. The first beep agrees after adjusting the recorder clock.

## Prepare a review

Agree on stable source IDs and fact keys before splitting work. Include the subject, event and property in each key. Keep a stated target separate from a measurement. Give independent reviewers the originals and the key list. Ask each to record their own observations before exchanging interpretations.

Each UTF-8 JSON file has a reviewer name, a sources array, a claims array and an optional required array of fact keys. One reviewer can submit the required list with empty arrays to expose omissions across all submissions. The union of required and submitted keys must be nonempty. Use only the listed fields. Omit unused optional fields. Text must be nonempty with no outer whitespace.

| Source field | Meaning |
| --- | --- |
| id | Stable identifier across files. Repeated definitions must agree. |
| kind | text, table, image, audio, video or document |
| same_as | Optional source ID for a copy, crop, transcription or export of the same evidence. Chains must end at a declared original. |
| offset_s | Optional signed seconds for audio or video. Add to local time to match the common timeline. Defaults to zero. Each clip has its own offset. |

| Claim field | Meaning |
| --- | --- |
| key | Exact shared fact key |
| value | JSON number, boolean or text. Text comparisons preserve case and punctuation. |
| basis | observed for direct readings or inferred for interpretations |
| source | A declared source ID in any part |
| locator | Reproducible pointer such as page and paragraph, sheet and cell, image region or clip channel and time |
| unit | Optional case-sensitive unit for numbers |
| tolerance | Optional absolute uncertainty in the stated unit, nonnegative and zero by default |
| at_s | Optional nonnegative local seconds for a timed audio or video event. Use on every claim for that key. |
| time_tolerance_s | Optional nonnegative uncertainty in seconds for at_s, zero by default |

Use finite numbers with at most 1,000 coefficient digits and an absolute decimal exponent no greater than 1,000. A signed clock offset may move an event before the common origin. Local timestamps and uncertainties must still be nonnegative.

Convert only within the groups mm/cm/m/km, ms/s/min and mg/g/kg. Other units must match exactly. A unitless number is distinct from any labelled quantity. Use tolerances supported by the source. All intervals must share a point, including endpoints. A wide interval cannot hide two incompatible readings.

## Merge and follow up

```sh
python3 liora-skill/scripts/reconcile.py first.json second.json > report.json
```

For corroboration, run `python3 liora-skill/scripts/reconcile.py --min-origins 2 first.json second.json`. The same positive integer option is available as `min_origins=2` on `merge` and `review_team.collect`. The default is 1. Each key needs that many distinct declared origins with located direct observations. Repeated claims, reviewers of the same original, and declared copies cannot increase coverage. Inferences remain visible for conflict checks.

Inspect the exit code before relying on the report.

- **0 supported** means each key has a located observation and the supplied evidence is consistent. A single source can qualify at the default threshold.
- **1 unresolved** means the report lists missing observations, too few origins (`insufficient_origins`), missing pointers, incompatible types or units, conflicting values or incomplete or conflicting times by key. Even a conflicting inference stays visible.
- **2 invalid** means a file, schema or reference failed validation. Correct the input before comparing.

The report preserves claims by reviewer and groups them by exact key. Count observed_origins for distinct declared origins. Repeated submissions remain visible and never get extra votes. Decimal readings may appear as strings with value_type set to number. Aligned seconds and offsets use exact integer or fraction strings.

## Check each reader

In `review_team.collect`, every reader receives the same required keys. An omitted key, an inference alone or a missing locator leaves a gap for that source even when a peer supplies the fact. Partial notes keep their usable readings. A malformed or misattributed note and any broken copy chains are excluded and flagged in `gaps`. The standalone file merger rejects invalid batches so a bad file cannot be silently skipped.

Check `evidence_complete` before treating the collection as complete. A supported comparison of the surviving claims can coexist with a missing reader or a blocked plan. For sources with different assignments, collect each set of shared keys separately. The host must identify copies with `same_as`, including repeated handles. The checker cannot establish reviewer independence.

Reopen the cited locations for disputed facts. Record any correction in a new review version and rerun against the current submissions. Keep genuine disagreements and missing evidence explicit in the final answer.
