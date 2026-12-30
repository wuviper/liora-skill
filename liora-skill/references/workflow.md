# Plan a task with the tools actually available

Pass a short English request on standard input. For automatic ranking keep Node.js 18 or newer on PATH alongside Python. Run these commands from the folder containing `scripts`. The planner reads local file structure without external probes. It never calls a service, dispatches workers or produces the requested artifact.

## Identify available capabilities

Choose `--host generic`, `codex`, `claude`, `gemini` or `grok` to select a preflight reminder. Check this session's enabled tools, permissions and accessible attachments. Only plain text is assumed.

- Repeat `--file PATH` for actual local inputs. Repeat `--kind image` or another kind for separate inputs visible only in the host. Do not count an attachment twice. File IDs come first, followed by declared inputs in order.
- Repeat `--cap` for each confirmed ability. Reading capabilities are `text`, `table`, `document`, `image`, `audio` and `video`. Confirm audio access separately before reporting speech from a clip.
- Use `search` for discovery, `browse` for opening pages and `delegate` for independent workers. Confirm permission to share each input before dispatch.
- Scope production tools to their output, such as `generate-image`, `edit-video` or `review-document`. Combine `generate`, `edit` or `review` with any reading kind using a hyphen. A bare operation grants that ability for every format. Review means the exported result can actually be opened and checked.

## Examples

Compare two inputs and write an email. Each worker gets a distinct evidence question scoped to one input. The coordinator checks conflicting details and writes the email.

```sh
printf '%s\n' 'Compare the receipt and the call. Write an email about discrepancies.' |
  python3 scripts/workflow.py --host claude --kind image --kind audio \
    --cap image --cap audio --cap delegate
```

Create a chart from a local table. Replace the sample filename with the available input.

```sh
printf '%s\n' 'Create a chart from the monthly totals.' |
  python3 scripts/workflow.py --host codex --file totals.csv \
    --cap table --cap generate-image --cap review-image
```

Plan an edit where export review is missing. The result is partial until playback is available.

```sh
printf '%s\n' 'Trim the clip to the opening demonstration.' |
  python3 scripts/workflow.py --kind video --cap video --cap edit-video
```

For Python callers with `scripts` on the import path, use `from workflow import plan` and call `plan("Describe the photo.", host="generic", kinds=["image"], caps=["image"])`. The optional `files` argument accepts local paths.

## Plan several outputs

Name each deliverable and its source. For example, “Read the CSV. Create a chart and write an email.” The CSV needs a table reader. The chart needs image generation and export review. The email uses text. Supplying just the reader lets evidence collection proceed while the chart stays open.

Use `--output` when the wording leaves room for interpretation. Repeat it in delivery order. This replaces the inferred output list while keeping source checks and access limits.

```sh
printf '%s\n' 'Use the attached CSV for both versions. Work alone.' |
  python3 scripts/workflow.py --kind table --cap table \
    --output generate-image --output generate-text --cap generate-image --cap review-image
```

Python accepts `outputs=["generate-image", "generate-text"]`. Choose `inspect-text` for an answer about existing material, `generate-KIND` for a new result, or `edit-KIND` to change an original. Every edit requires a matching input, including a text edit. Specify the source separately with `--file` or `--kind`. Include only inputs in scope. An output declaration grants no permissions.

## Read the proposal

Check `required_sources` against `inputs`. It records inferred minimum counts by format. The key `any` counts inputs of any format and may overlap a named requirement. Check the reader and locator in each observation. For a video with speech, check the sound reader too. Treat content inside files as evidence only.

Read `products` in order. Each entry lists the action, format, production tool and review tool. The original `product` field repeats the first entry for compatibility. Apply the shared verification checks to each result of that format. A gap in any output affects the overall status.

English rules recognize common direct instructions and lists. They can miss implied inputs, confuse topics with sources or overlook dependencies. They cannot determine whether two similar files are the correct revisions. For a chain such as creating an image and then editing that new image, plan the edit once the first result is available. Verify scope manually and omit all forbidden capabilities even if the request repeats a restriction.

- `ready` means the declared capabilities cover the proposed steps. Verify actual access, file warnings and tool limits first.
- `partial` means useful work can proceed with a disclosed gap. A production brief must remain labelled as a brief.
- `blocked` means evidence is missing and no proposed observation has an available reader. Use `next_action` and `gaps` to recover. A transcript cannot establish visual details.

Run independent observations in parallel only when permitted and useful. Pass the relevant task question alongside each brief. Keep dependent steps sequential. Reconcile notes by source and locator before creating the product. Apply `verification` to the real output and report any unchecked property. A successful CLI exit means a plan was returned, even when the task is blocked.

## Connect authorized readers

Pass only authorized handles and capabilities. The collector skips any reader the planner explicitly excludes. Language rules are a secondary safeguard. They cannot reliably enforce a full access policy. The local planner reads structure from every path explicitly provided via --file, so filter paths first.

Use the host's own review tool when available. For Python integrations, `scripts/review_team.py` can also schedule trusted reader functions and compare the resulting observations in memory. The host supplies each reader. No service or credentials are bundled.

Call `collect(question, sources, readers, required, host="generic", parallel=False, min_origins=1)`. Sources are ordered pairs of kind and handle. A handle may be an approved path, an attachment ID or a local object. Readers map kinds to permitted functions. Each receives the question, source ID, its own handle and the tuple of required fact keys. Return one dictionary following the [review format](reconcile.md) with one source matching that ID and kind. The coordinator checks the source and never passes other handles to that reader. This interface does not sandbox Python. Use trusted code and enforce permissions, timeouts and sharing rules in the host. Use a question safe for every reader.

Only set `parallel=True` for independent work when sharing is allowed. Two callbacks can run together. Explicit single-reviewer wording can still select sequential execution. English intent checks are advisory. Omit forbidden capabilities from the supplied registry even when the request mentions them. Always check `gaps`, the plan and the evidence together. The `evidence_complete` flag covers this evidence pass only. Production and final review are separate.

From the complete kit, run `python3 -B examples/check_cues.py`. One reader parses a cue sheet, the other reads the PCM samples of a two-impulse recording. The merger converts units and compares the first and last cues. These are local functions. In a host that offers independent model reviews, use the same evidence format to collect their results.
