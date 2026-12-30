<p align="center">
  <img src="docs/overview.png" width="100%" alt="liora-skill — Give your assistant a way to check its work.">
</p>

<p align="center">
  <a href="https://github.com/wuviper/liora-skill/releases/download/v1.0.1/liora-skill-1.0.1.zip"><strong>Get the skill</strong></a> &nbsp;·&nbsp;
  <a href="https://github.com/wuviper/liora-skill/releases/download/v1.0.1/liora-skill-1.0.1.html"><strong>Offline HTML</strong></a> &nbsp;·&nbsp;
  <a href="Quickstart.md">Quickstart</a>
</p>

**liora-skill** gives your assistant 11 practical guides for checking its work. Flag conflicting sources before publishing a draft, check a plan against a budget, or turn a bug report into a repeatable test.

Use it in [Codex, Claude Code, Gemini CLI or Grok Build](Platforms.md), or build an English prompt in your browser for any chat.

## Try it in one minute

1. [Download the offline workspace](https://github.com/wuviper/liora-skill/releases/download/v1.0.1/liora-skill-1.0.1.html) and open the HTML file in your browser. No installation required.
2. Paste this request into **Build a prompt**. Select **Copy prompt** and send it to your assistant.
3. Paste the answer into **Check a reply** to test any length and wording limits you set.

> Our class picnic has a $60 budget. Lunch boxes cost $4 each, delivery costs $8 per order, and pickup is free. Two more students just joined the original 12. Which option fits? Show the math, then write a two-sentence note for families without mentioning the budget.

**What to look for** — Pickup costs **$56** for 14 students. Delivery costs **$64**. The family note should reflect the new head count and keep the budget private.

## One poster, two start times

The [event poster](examples/poster.png) and [schedule](examples/schedule.csv) agree on the room and capacity. They disagree on the start time. Ask your assistant to draft a two-line invitation using confirmed details and flag any conflicts separately.

| Ready for guests | Private note for the organizer |
| --- | --- |
| Join us for Open Studio on Saturday, May 9.<br>Room B has space for 36 guests. | Confirm the start time before sending a reminder. The poster says **18:30**. The schedule says **19:00** in cell D2. |

The browser checker verifies the invitation fits two lines and 20 words, includes `Room B` and `36`, and omits both disputed times. The source comparison happens in your assistant.

![The offline reply checker reports 16 words on two lines and all selected checks passed.](docs/reply-check.png)

<details>
<summary><strong>Reproduce the conflict locally with Python</strong></summary>

Download the [complete kit](https://github.com/wuviper/liora-skill/releases/download/v1.0.1/liora-skill-1.0.1-full.zip). From its root, run this command with Python 3.8 or later.

```sh
python3 -B liora-skill/scripts/reconcile.py examples/S1-notes.json examples/S2-notes.json
```

The command compares two supplied review records. Expect `value_conflict` on `start_local` and exit status `1`. Both records support **36 seats**. See [review reconciliation](liora-skill/references/reconcile.md) for the output format.

</details>

## Use it in your workspace

Download the [project layouts](https://github.com/wuviper/liora-skill/releases/download/v1.0.1/liora-skill-1.0.1-platforms.zip), then extract the inner archive for your client at the project root. Keep the skill folder intact. Check [setup and permissions](Platforms.md) before enabling it.

| Client | Project folder | How to start |
| --- | --- | --- |
| Codex | `.agents/skills/liora-skill/` | `$liora-skill` followed by your request |
| Claude Code | `.claude/skills/liora-skill/` | `/liora-skill` followed by your request |
| Gemini CLI | `.gemini/skills/liora-skill/` | Check `/skills list`, then ask to use `liora-skill` |
| Grok Build CLI | `.grok/skills/liora-skill/` | Confirm discovery, then ask to use `liora-skill` |

## Explore the 11 guides

Start with the result you need. In the offline workspace, **Add a second check** lets you pair two concerns, such as writing an announcement and verifying its numbers.

| Goal | Guides |
| --- | --- |
| Choose a plan or explain it clearly | [Decisions](liora-skill/references/decisions.md) · [Communication](liora-skill/references/communication.md) |
| Check facts, numbers or comparisons | [Evidence](liora-skill/references/evidence.md) · [Analysis](liora-skill/references/analysis.md) · [Experiments](liora-skill/references/experiments.md) |
| Create and review files or media | [Delivery](liora-skill/references/delivery.md) · [Production](liora-skill/references/production.md) |
| Fix code and test the change | [Engineering](liora-skill/references/engineering.md) · [Verification](liora-skill/references/verification.md) |
| Hand off a project or resume work | [Coordination](liora-skill/references/coordination.md) · [Continuity](liora-skill/references/continuity.md) |

**Privacy** — The offline page builds prompts and checks replies on your device. It never uploads your files. Review the prompt before sharing it. Attach originals in your chat only when needed. Your assistant’s tools and permissions determine what it can inspect or create.

[25 example requests](Scenarios.md) · [Skill instructions](liora-skill/SKILL.md) · [Mixed media](liora-skill/references/multimodal.md) · [Tests and limitations](Verification.md) · [Releases](https://github.com/wuviper/liora-skill/releases)
