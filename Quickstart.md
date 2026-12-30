<picture>
  <source media="(prefers-color-scheme: dark)" srcset="liora-skill/assets/liora-skill-for-dark.png">
  <img src="liora-skill/assets/liora-skill-for-light.png" width="210" alt="liora-skill">
</picture>

# Quickstart for liora-skill 1.1.0

[Standalone skill](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0.zip) · [Complete kit](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-full.zip) · [Project layouts](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-platforms.zip) · [Offline workspace](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0.html) · [SHA-256 checksums](https://github.com/wuviper/liora-skill/releases/download/v1.1.0/liora-skill-1.1.0-SHA256.txt)

The offline workspace is about 29 MB and needs a browser with WebAssembly SIMD. For local guide selection and planning, use Python 3.8+ with Node.js 18+ on PATH.

Get an answer you can use, from a short note to a checked set of files. Start with the result you want and any constraints that matter. The instructions and interface are in English.

## Use liora-skill in a compatible assistant

Keep the `liora-skill/` folder together. If your assistant supports named skills and liora-skill is available, try this request.

> $liora-skill Help me choose a plan for Saturday. I have three hours and $30. Give me a rainy-day alternative and check both totals.

For a standalone option, open `liora-skill.html` and copy a prompt into your preferred chat.

## How liora-skill chooses a guide

Start with the result you need. A change to a program and a test of its output can involve the same subject and require different checks.

| Ask for | First guide |
| --- | --- |
| Update our importer to keep all nested arrays when converting records. | Engineering |
| Verify that nested arrays survived the import. | Verification |
| Create a blank workbook template and freeze the top row. | Delivery |
| My editor freezes on startup. Fix it. | Engineering |

See the [evaluation](Verification.md) for measured results and limits.

## More ways to work

- **Add a second check** in the offline page lets you combine a primary guide with one concise check. Try writing an invitation with a separate calculation check. Selecting the same topic twice removes the duplicate. Clearing the task or choosing an example clears the extra check.
- The [planner](liora-skill/references/workflow.md) lists each requested result and its review requirements. Override a mistaken interpretation with a separate `--output` flag for each deliverable.
- The [review checker](liora-skill/references/reconcile.md) can require a minimum number of distinct originals for each fact. A missing observation from one assigned reviewer stays visible when a peer has the answer.
- One [batch check](liora-skill/references/checks.md) can cover text, structured data and media. Run external probes only on trusted local files.

## Start with a mixed request

> Compare the poster and schedule for our open studio. Tell me what I can circulate today. Cite each field and hold any disputed information.

Choose **Add files** and select `examples/poster.png` and `examples/schedule.csv`. The files stay on this device. **For** sets a workspace reminder. **Review settings** lets you request local tools, text only, a single reviewer or independent reviews. The page prepares the prompt. Attach the originals in the same order when you use it. For text-only sessions, provide short excerpts marked with the same source IDs. See the [workspace guide](liora-skill/references/hosts.md) for direct use.

The poster and schedule agree on 36 seats. The poster says 18:30 and the schedule says 19:00. The PDF and PNG show the same poster, so they count as one source. Confirm the time with the organizer before circulating it.

The page lists up to 12 nonempty files. It copies source IDs, tentative formats, available dimensions and duration, technical warnings and your requested checks. It leaves local filenames and file contents out of the generated inventory. Anything you type in the task is included. Image and playback support depend on your browser. Files above 256 MiB receive only a header check. Table and office labels can be tentative. Use trusted files. **Remove all** clears the inventory. **Clear task** also clears local file targets. Choosing a different example clears the inventory. Workspace and review preferences persist until changed or the page is closed.

## Try the local tools

Run the commands below from the complete kit with Python 3.8 or later. The first produces a plan using only the stated permissions. The second compares two sample review records and deliberately exits with code 1 because of the start time. The third reads a cue sheet and a recording in parallel and checks their timing. The last verifies the image dimensions.

```sh
printf '%s\n' 'Compare the poster and the schedule.' | python3 liora-skill/scripts/workflow.py --file examples/poster.png --file examples/schedule.csv --cap image --cap table --cap delegate
python3 liora-skill/scripts/reconcile.py examples/S1-notes.json examples/S2-notes.json
python3 -B examples/check_cues.py
python3 liora-skill/scripts/media.py verify examples/poster.png --width 750 --height 510
```

Use the [media workflow](liora-skill/references/multimodal.md) to choose readers and verify content. The [planner](liora-skill/references/workflow.md) uses supplied capabilities. The [local media checker](liora-skill/references/media.md) reports technical properties. The [evidence checker](liora-skill/references/reconcile.md) compares observations across reviewers and formats. See [verification notes](Verification.md) for the tests and limits of this release.

## Use the offline page

1. Open `liora-skill.html` in a browser. Choose **Build a prompt** and type a request or try an example. Open **Explore 25 more situations** to preview a task, then select **Use this example** to load the text with its guide. Edit it before copying. Your custom limits remain in effect.
2. Leave **Auto** selected for general use. Choose **Keep it short** under **Extra guidance** for a small request. Choose a specific guide if the automatic suggestion misses your intent.
3. If the answer must fit a word count, a line width, a line count or specific wording, open **Set limits for the prompt and reply**. Enter one phrase per line.
4. Select **Copy prompt**. Read it before sending it to your chat assistant. Attach any necessary source materials in that chat.
5. Choose **Check a reply** on the page. Paste the finished text. When a check fails, **Copy revision request** creates a follow-up for the same chat using only your limits. It leaves out the pasted reply.

The page runs locally. Your chosen assistant generates the answer. The assistant you choose receives only what you send there. Remove private details before sharing anything, including terms you asked to exclude. If clipboard access is unavailable, use the selected text in the preview and copy manually.

Auto ranks guides with a small classifier trained chiefly on English examples with limited multilingual cues. By default it adds only the first guide. Use **Add a second check** for a different concern. When two clear signals are present, use **Switch to** for the alternative. This sets a manual choice until you select **Auto** again or clear the task. A vague request may get only the core instructions. For long requests the classifier looks at the first 3,072 and last 1,024 UTF-16 code units. Your full task stays in the prompt. Put the desired result near either end.

Focused adds a short set of checks for routine tasks. Select **Use the full guide** to see the complete version and keep the same topic. Brief catch-ups keep the original decision, the change and the next confirmation together. Silent storyboards get checks for visible action and the closing frame. Straightforward engineering and test requests can use focused guidance too. Longer requests and certain risks trigger the full guide automatically. To override any suggestion, choose a named guide for its full text or Keep it short for minimal instructions. The preview shows the total prompt word count, including your task. This count differs from model tokens. The page uses a compact version of the core instructions. File checks here cover structure and selected properties. Review the content separately in a suitable reader. The reply checker counts whitespace-separated words and Unicode code points per line. It includes spaces and punctuation. A final line break adds no extra line. Phrases match literally regardless of capitalization. The actual space a printed sign needs also depends on the typeface. Check facts, context and meaning separately.

## Suggest a guide from the command line

From the extracted kit, run the following command with Python 3.8 or later and Node.js 18 or later on PATH. The offline page needs only a modern browser with WebAssembly SIMD. Both versions include their own ranking weights. See the [selector notes](liora-skill/references/selection.md) for resource use and limits.

```sh
printf '%s' 'Write an email about the video.' | python3 liora-skill/scripts/suggest.py
```

The first suggestion is `communication`. Change the task to editing the video itself and try again. The command reads standard input and returns a JSON object with a ranked `guides` list. Each name maps to a file in `liora-skill/references/`. A blank list means no guide met the minimum score. Use your judgment, especially with multiple deliverables. A compatible skill reader can use the same helper when a choice is unclear.

The page and script run the same fixed model without sending, saving or learning from your input. A sentence typed directly into a shell command may appear in shell history. Use a nonprivate description. When no text guide qualifies, the page can also suggest one from the selected file types. The page copies instructions into a prompt and leaves the work to your chosen assistant.

For repeated short tasks, use one request per line. Each response is one JSON line in the same order. Blank rows keep their place. Single-request mode still reads multiline input as one task.

```sh
printf '%s\n' 'Write an email about a clip.' 'Edit that clip.' | python3 -B liora-skill/scripts/suggest.py --batch
```

**Local tools only** and **Text only** select single-session work. The offline page prepares instructions. Confirm permissions in the destination chat before sending anything. When a check reports an unknown property, confirm it with a suitable reader or leave it open.

## Review a draft

Put the original request and your current draft together in **Your task**. Select **Second look** to add a single editing pass, then preview and copy the prompt. The review guide asks for a concrete improvement for the recipient while keeping the original deliverable and its constraints. It is off by default. Choosing an example or clearing the task resets it. The same instructions are available separately in `Second-Look.md`.

## Copy the public section

For a draft with a private note, ask for exactly two sections separated by a line containing just three hyphens. In **Check a reply**, paste the response, open **Copy one section without the other** and explicitly choose the part you want. Read the exact preview, then use **Copy preview only**. An ambiguous split or a phrase from **Phrases to avoid** disables this button. Editing the reply clears the selection. The tool cannot recognize private information by itself. The general length checks count the whole reply. This tool does not send or publish anything.

## Try a real change

> We have $60 for a class picnic. Lunch boxes cost $4 each and delivery is $8 per order. We need 12 boxes. Can we afford delivery? Draft a two-sentence note to families.

Then follow up in the same chat.

> Two more people are coming. Keep the $60 cap. Pickup is free. Update the decision and the note.

The first order costs $56 delivered. For 14 people, delivery would cost $64 and pickup costs $56. The second note should reflect the new head count and pickup arrangement.

## More ways to use it

| Goal | Example request |
| --- | --- |
| Choose | Compare two transit passes. Include the trip count at which the cheaper option changes. |
| Plan | Work backward from my train time and show the last safe departure and a backup. |
| Learn | Give me one hint about why my answer fails. Leave the solution for me. |
| Write | Turn these notes into a public update and a separate internal handoff. Keep private details internal. |
| Research | Compare these two notices, mark what changed and cite the relevant passage for each conclusion. |
| Analyze | Reconcile the attached records, retain identifiers and show how missing values affect the result. |
| Clarify | Restate the problem before proposing a fix. Separate gaps in the records from what happened and name the most useful fact to confirm. |
| Create | Suggest three distinct poster concepts for a library swap and describe how each reads on a phone. |
| Troubleshoot | Reproduce this failure with the smallest input and test the repair against a nearby case. |

## For larger jobs

- To pick between competing designs, ask for a comparison using the same example, one failure case, and a reason to choose.
- For a claim about speed, ask how much useful work finished and whether the measuring tool limited the run.
- For a long project, give the last decision, evidence and current constraints. Ask for the next action, its owner, and the exact point where progress should stop.
- To prevent a recurring mistake, ask for a small executable check, a passing example and a deliberately faulty example that must fail.
- For a handoff, keep instructions for the next operator separate from copy that will go to the public.

## Files in the kit

- `Platforms.md` describes the four project layouts.
- `Verification.md` lists measured results and limitations.
- `Scenarios.md` contains the 25 additional examples and links to their guides.
- `liora-skill/SKILL.md` is the entry point for a compatible skill reader. Keep its folder together. The reader can load the relevant guides on demand.
- `liora-skill/references/` contains eleven task guides plus workspace, multimodal, planning, evidence and file-checking instructions.
- `liora-skill/scripts/check.py` is an optional local checker for text, JSON, CSV and ZIP files. It needs Python 3.8 or later and uses only its standard library. See `liora-skill/references/checks.md` for commands and limitations.
- `liora-skill/agents/openai.yaml` supplies the name and icon for compatible readers.
- `liora-skill/assets/` holds the guide model, the square icon and the two logos for light and dark backgrounds.
- `liora-skill/scripts/check_set.py` runs a list of local checks in one pass. Run `python3 liora-skill/scripts/check_set.py examples/checks.json` from this kit. It will read a sign, a table and a status file, then report pass or failure for each. Use an example copy to try inserting a duplicate day or making the sign too long.
- `tests/` contains repeatable checks. Run `python3 -B -m unittest discover -s tests -v` from the extracted kit.
- `liora-skill.html` is self-contained. Copy it by itself to use the page elsewhere.

Opening the page and extracting this package do not install a plugin. The capabilities of any chat assistant depend on its own tools and permissions.
