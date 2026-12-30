# Guide selection in v1.1.0

On 2,002 sealed synthetic English requests, the first guide matched the assigned label **1,929 times (96.35%)** in v1.1.0 and 1,481 times in v1.0.1. Counting all seven possible near matches as errors leaves 1,922/2,002. This measures guide selection only. Answer quality and live discovery in the four clients were outside the test.

Three sessions from the same model family wrote 660, 660 and 682 requests across eleven guides. The selector was frozen before evaluation. Each shuffled request was scored individually. The 73 misses include three empty selections. Screening found no exact normalized overlap with checked prior requests, but shared ideas remain possible. The upstream pretraining data was not audited. The [development regressions](Verification.md) were scored separately.

## Earlier answer pilot · Same requests, two conditions

**The pilot ended in a tie.** On 30 December 2026 a separate, blinded GPT-6.3 Astra session judged both conditions to meet both criteria on all eight English text tasks and the separate image task. A single run on short examples cannot establish a quality advantage.

| Condition | Text tasks | Text words | Image task | Image words |
| --- | ---: | ---: | ---: | ---: |
| Direct | [8/8](benchmarks/pilot/B.json) | 173 | [1/1](benchmarks/pilot/M1-A.txt) | 50 |
| With liora-skill 1.0.1 | [8/8](benchmarks/pilot/A.json) | 182 | [1/1](benchmarks/pilot/M1-B.txt) | 50 |

Each condition used one fresh GPT-6.3 Astra session at medium effort for the ordered batch of eight requests and another for the image. Only the skill condition read skill files. The image is a published example. There was one model reviewer and no human preference test. We did not measure token use, latency, manual edits or differences between clients.

## Inspect the recorded run

From a checkout of this repository with Python 3.8 or later, run these offline commands.

```sh
python3 -B tools/pilot.py
python3 -B -m unittest discover -s tools -v
```

The script checks prompt consistency, record order, selected literal phrases and numbers, line breaks, word limits, JSON integer values and row order. It counts whitespace-separated words in answers only. Negative controls change dates, rows, values and formatting or drop records. A mismatch exits with an error.

**The scores above come from blind review.** The script cannot determine whether a causal claim is justified or whether a question resolves a dispute. Literal checks can miss contradictions or flag a valid paraphrase, a different date format or a reversed source order. Inspect each flagged answer against the rubric.

## Repeat with new answers

1. Follow the [recorded protocol](benchmarks/pilot/PILOT.md). Keep rubrics and example answers away from the answering sessions. Use the [same text prompt](benchmarks/pilot/prompt.txt) and, separately, the [image prompt](benchmarks/pilot/M1-prompt.txt) with [this screenshot](docs/reply-check.png).
2. Save the four first responses in a new folder. For text use `A.json` for the skill and `B.json` for direct. **Reverse the letters for the image**, using `M1-A.txt` for direct and `M1-B.txt` for the skill.
3. Run `python3 -B tools/pilot.py new-answers` with that folder. New word counts can differ. Keep rejected answers in the record.
4. Randomize the presentation order and hide the conditions from a human or model reviewer. Supply the tasks, image and [text](benchmarks/pilot/rubric.json) and [image](benchmarks/pilot/M1.json) criteria. Record each judgment before revealing the mapping. Count only tasks meeting both criteria. Report model, settings, tools, trial count and disagreements.

For guide selection accuracy, see [Verification](Verification.md).
