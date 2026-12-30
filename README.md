<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="liora-skill/assets/liora-skill-for-dark.png">
    <img src="liora-skill/assets/liora-skill-for-light.png" width="310" alt="liora-skill">
  </picture>
</p>

<h1 align="center">Ask naturally. Get work done right.</h1>

<p align="center">
  <strong>liora-skill</strong> is a universal AI workflow skill for writing, research, data, code, and media.<br>
  Describe your goal in plain language. Liora helps your assistant choose an approach<br>
  and check its work without you spelling out the same steps in every prompt.
</p>

<p align="center">
  <a href="https://wuviper.github.io/liora-skill/"><strong>Public website</strong></a> ·
  <a href="#try-it-in-one-minute">Use any chat</a> ·
  <a href="#use-it-in-your-workspace">Install the skill</a>
</p>

[![CI](https://github.com/wuviper/liora-skill/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wuviper/liora-skill/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/wuviper/liora-skill)](https://github.com/wuviper/liora-skill/releases/latest)
[![License](https://img.shields.io/github/license/wuviper/liora-skill)](LICENSE)

<details>
<summary><strong>Watch an 18-second walkthrough</strong> · From request to checked invitation</summary>

<img src="docs/demo.gif" width="500" alt="Liora suggests a writing guide, builds a prompt and flags 18:30 in a sample reply. The corrected sample omits the disputed time and passes.">

[View the static reply check](docs/reply-check.png)

</details>

## One poster, two start times

Share the [event poster](examples/poster.png) and [schedule](examples/schedule.csv) with an assistant that can read images and CSV files.

> Write a two-line invitation for Open Studio. Include the room and how many people can come.

Liora guides your assistant to compare the two files before drafting. The poster says **18:30**. Cell D2 in the schedule says **19:00**. Both list Room B and 36 seats.

**Draft for guests**

> Join us for Open Studio on Saturday, May 9.<br>Room B has space for 36 guests.

**Question for you**

> Should the invitation say 18:30 or 19:00?

The draft keeps the confirmed details. You can resolve the one conflict without checking every line of both files.

<details>
<summary><strong>See how the offline checker reviews the invitation</strong></summary>

Paste just the invitation into **Check a reply**. Set a 20-word limit and require exactly two lines. Require `Room B` and `36`, then exclude `18:30` and `19:00`.

![The invitation uses 16 words on two lines and passes the selected wording checks.](docs/reply-check.png)

These checks cover wording and length. Confirm the time with the organizer before you send the invitation.

</details>

<details>
<summary><strong>Reproduce the conflict locally with Python</strong></summary>

Download the complete kit and extract it. Run this command from the top folder with Python 3.8 or later.

```sh
python3 -B liora-skill/scripts/reconcile.py examples/S1-notes.json examples/S2-notes.json
```

The script compares two prepared [review records](liora-skill/references/reconcile.md). Expect `value_conflict` on `start_local` and exit status `1`. Both records support 36 seats.

</details>

## Try it in one minute

**[v1.1.0 downloads](https://github.com/wuviper/liora-skill/releases/tag/v1.1.0)**

[Standalone skill](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0.zip) · [Complete kit](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-full.zip) · [Project layouts](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-platforms.zip) · [Offline workspace](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0.html) · [SHA-256 checksums](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-SHA256.txt)

The offline workspace is about 29 MB and needs a browser with WebAssembly SIMD. For local guide selection and planning, use Python 3.8+ with Node.js 18+ on PATH. See [model requirements](liora-skill/references/selection.md) and [review examples](liora-skill/references/review.md).

You can use Liora with your usual chat. This example needs no installation or attachments.

1. [Open the workspace online](https://wuviper.github.io/liora-skill/workspace.html) or download the offline workspace and open the HTML file in your browser.
2. Paste the request into **Build a prompt**. Leave the guide on **Auto**.
3. Select **Copy prompt** and send the prompt to your assistant.

> We have $60 for a class picnic. Two more students joined the original 12. Lunch boxes cost $4 each. Delivery is $8 per order and pickup is free. Which option fits? Show me the math, then write a two-line note for families. Keep prices out of the note.

**Check the decision.** Pickup costs **$56** for 14 students. Delivery costs **$64**, which exceeds the budget by **$4**.

**Check the note.** Paste only the family note into **Check a reply**. Require two lines and exclude `$`. Read the note for prices written in words. If a check fails, send the suggested revision request and ask your assistant to revise only the note.

The offline page builds English prompts and checks wording and length on your device. It never uploads your files. Your assistant generates the answer. Review the prompt before you share it.

## Use it in your workspace

Install Liora in your project to use it directly in your assistant. Choose one setup method. The archives were checked for folder structure only. Verify discovery in your client.

- **Ready-made folders.** Download the platform layouts and extract your client's inner archive at the project root.
- **Manual setup.** Download the standalone skill. Keep the `liora-skill` folder intact and follow the [folder and permission guide](Platforms.md).

| Assistant | How to start |
| --- | --- |
| Codex | Type `$liora-skill` followed by your request. |
| Claude Code | Type `/liora-skill` followed by your request. |
| Gemini CLI | Check `/skills list`, then ask to use `liora-skill`. |
| Grok Build CLI | Confirm the client found the skill, then ask to use `liora-skill`. |

Your assistant needs the right tools and permissions to read [mixed media](liora-skill/references/multimodal.md), run tests, or create files.

## Explore the 11 guides

The offline workspace suggests a guide based on your request. Use **Add a second check** for a short review, such as checking the figures in a draft.

- **Which quote should we accept?** Compare the total cost with delivery and explain what would change the decision. [Decisions](liora-skill/references/decisions.md) · [Communication](liora-skill/references/communication.md)
- **Did our new sign-up page work?** Compare conversion rates over matching periods and flag other possible explanations. [Evidence](liora-skill/references/evidence.md) · [Analysis](liora-skill/references/analysis.md) · [Experiments](liora-skill/references/experiments.md)
- **Can you cut a clip from this interview?** Match captions to the audio and check the exported duration. [Production](liora-skill/references/production.md) · [Delivery](liora-skill/references/delivery.md)
- **Can you fix the duplicate rows in my export?** Reproduce the duplicate and check that the fix preserves distinct rows. [Engineering](liora-skill/references/engineering.md) · [Verification](liora-skill/references/verification.md)
- **What does my teammate need to take over?** Separate finished work from open decisions and identify who acts next. [Coordination](liora-skill/references/coordination.md) · [Continuity](liora-skill/references/continuity.md)

[Quickstart](Quickstart.md) · [25 example requests](Scenarios.md) · [Skill instructions](liora-skill/SKILL.md) · [Tests and limitations](Verification.md) · [Releases](https://github.com/wuviper/liora-skill/releases)

## Evidence and contributions

On 2,002 sealed synthetic English requests, the first guide matched the assigned label **1,929 times (96.35%)** in v1.1.0 and 1,481 times in v1.0.1. Counting all seven possible near matches as errors leaves 1,922/2,002. This measures guide selection only. Answer quality and live discovery in the four clients were outside the test. [Evaluation details](BENCHMARK.md)

In a [separate v1.0.1 comparison](BENCHMARK.md), both conditions passed eight text tasks and one image task. The result was a tie.

[Contribute](CONTRIBUTING.md) · [Report a problem or request a feature](https://github.com/wuviper/liora-skill/issues/new/choose) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

Original work © 2026 wuviper under [MIT](LICENSE). Modified MiniLM components retain their [Apache 2.0 license](liora-skill/LICENSE-encoder.txt) and [attribution](liora-skill/NOTICE-encoder.txt).
