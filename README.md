<picture>
  <source media="(prefers-color-scheme: dark)" srcset="liora/assets/liora-for-dark.png">
  <img src="liora/assets/liora-for-light.png" width="224" alt="Liora">
</picture>

# Liora 1.0.0

**Give your assistant a task and a way to check the result.**

Liora is an English-language skill for everyday decisions, writing, research, data, code and creative work. Describe what you want to receive. Liora helps your assistant choose relevant checks, keep track of constraints and flag anything it could not verify.

[Quickstart](Quickstart.md) · [25 example requests](Scenarios.md) · [Project setup](Platforms.md) · [Release notes](RELEASE.md)

## Try it on a real decision

You are about to send an invitation. The poster and schedule disagree.

> Compare the poster and schedule. Draft one sentence I can send to guests now. Keep disputed details out of the invitation and give me a separate note about anything I need to confirm.

Use the sample [poster](examples/poster.png) and [schedule](examples/schedule.csv). A useful answer separates the two audiences.

**For guests**

> Join us for Open Studio on Saturday, May 9, in Room B, with space for 36 people.

**For the organizer**

> Confirm the start time before sending a reminder. The poster says 18:30. The schedule lists 19:00 in cell D2. Both sources agree on 36 seats.

## Start in a browser or a workspace

- **Browser** — Open [Liora.html](Liora.html) locally. Enter your task, choose any limits, then copy the prompt into your preferred chat. Attach the originals there if needed. Paste the reply back to check length, line count and required wording.
- **Workspace** — Keep the [liora](liora/SKILL.md) folder together. Follow the [setup guide](Platforms.md) for your client. Where named skills are available, ask your assistant to use Liora.
- **Command line** — Try the [local checks](liora/references/checks.md) with Python 3.8 or later. The [quickstart](Quickstart.md) includes runnable examples and explains the expected results.

## Eleven guides

| You want to… | Guide | What to check |
| --- | --- | --- |
| Pick an option or plan a day | [Decisions](liora/references/decisions.md) | Costs, deadlines and workable alternatives |
| Write, revise or explain | [Communication](liora/references/communication.md) | Audience, tone and exact limits |
| Check a claim | [Evidence](liora/references/evidence.md) | Sources, dates, exceptions and gaps |
| Understand a table | [Analysis](liora/references/analysis.md) | Units, missing values and totals |
| Make a document or visual | [Delivery](liora/references/delivery.md) | Layout, file properties and actual export |
| Fix or review code | [Engineering](liora/references/engineering.md) | A reproducible failure and nearby behavior |
| Coordinate a project | [Coordination](liora/references/coordination.md) | Dependencies, owners and handoffs |
| Compare alternatives fairly | [Experiments](liora/references/experiments.md) | Matched conditions, failures and uncertainty |
| Test a change or migration | [Verification](liora/references/verification.md) | Independent expectations and faulty inputs |
| Resume work or combine reviews | [Continuity](liora/references/continuity.md) | Decisions, corrections and unresolved points |
| Plan or review video, audio or interaction | [Production](liora/references/production.md) | Timing, transitions, playback and recovery |

## What stays local

The offline page builds prompts and checks replies in your browser. It does not upload files or generate answers. Review the prompt before sharing it with another service. Your assistant's tools and permissions determine which files it can read, create or verify.

For mixed inputs, see [working with media](liora/references/multimodal.md). For the scope of the release checks, see [verification](Verification.md).
