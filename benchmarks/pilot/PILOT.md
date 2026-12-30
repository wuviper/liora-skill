# First-pass task comparison

On 30 December 2026, both conditions passed all eight text tasks and the separate image task. These nine examples show how to inspect the answers. The sample does not establish a performance advantage.

| Result | Direct | With liora-skill 1.0.1 |
| --- | ---: | ---: |
| Text tasks passing both checks | 8/8 | 8/8 |
| Text criteria satisfied | 16/16 | 16/16 |
| Image and text conflict task | 1/1 | 1/1 |
| Image task criteria satisfied | 2/2 | 2/2 |
| Words in the eight text answers | 173 | 182 |
| Words in the image answer | 50 | 50 |

The word counts split the delivered answer strings on whitespace. They exclude the outer JSON array and identifiers. They do not measure total token use. For example, the skill-assisted answer to T6 asked for both matching populations and equal reporting periods. Both answers met the criterion.

## What we tested

The English text requests cover a budget with indivisible packages, conflicting event times, a changing denominator, an outdated handover, billable time intervals, incomparable membership counts, preservation of rows during deduplication, and an exact word limit. M1 pairs a screenshot of the offline checker with a conflicting email. The screenshot is a published example, so treat M1 as a demonstration.

Each condition used a separate fresh session of GPT-6.3 Astra (model ID `gpt-6.3-astra`) at medium reasoning effort. We assigned the model the same tasks, language, output constraints, and access to the supplied task materials. No web, calculator, execution environment for solving tasks, or external data was used. The skill condition additionally read the released skill instructions as plain files. We did not install anything or test native client discovery.

For each text condition, a single request contained all eight items in the same order. Each image condition ran in its own new session. The paired image sessions both viewed the same screenshot. The sessions could read only the documents required for their condition. The extra instruction to use Liora and its reading cost are part of the treatment. Temperature and random seed were not exposed.

## Repeat the comparison

1. Use the [v1.0.1 release](https://github.com/wuviper/liora-skill/releases/tag/v1.0.1). Extract the complete kit. Keep the test materials separate from the answer keys.
2. Start two clean sessions on the same model. Give both the exact [text prompt](prompt.txt). For the direct condition supply no skill. For the skill condition instruct the model to apply `liora-skill/SKILL.md` and consult the relevant reference guides. The original text run consulted analysis, communication, and coordination under `liora-skill/references/`.
3. Open two more clean sessions. Give each the [image prompt](M1-prompt.txt) and the same [screenshot](https://github.com/wuviper/liora-skill/blob/v1.0.1/docs/reply-check.png). Use the same two conditions. In the recorded image run the skill condition read the main skill only.
4. Retain the first answer, including errors. For each pair, hide which condition produced each answer. Give the reviewer only the cases, answers, and criteria. Count a task as a pass only when both criteria pass.
5. Report raw counts for text and image separately. Rerun on fresh tasks with multiple trials before drawing any general conclusions. A reviewer should independently inspect borderline calls.

## Inspect the evidence

We wrote the [text cases](tasks.json), [text rubric](rubric.json), and [image rubric](M1.json) before soliciting the corresponding answers. A separate model session of the same family, blind to the labels, graded each condition against the same two criteria. The grader received the text answers first, then the image answers with the condition labels reversed. This was a single model review. No human preference study was conducted.

| Cases | Direct | With the skill | Grading |
| --- | --- | --- | --- |
| T1 through T8 | [B.json](B.json) | [A.json](A.json) | Both criteria passed on every task in each arm |
| M1 | [M1-A.txt](M1-A.txt) | [M1-B.txt](M1-B.txt) | Both criteria passed in each arm |

We preserved the answer text and normalized JSON indentation, trailing line spaces, and final newlines. All eight text items shared one session within each condition. These short tasks may be too easy to separate the approaches. We did not measure latency, billed tokens, overall factual error rates, or the number of edits a person needed. Record those separately if the host exposes them. Missing measurements are unknown.
