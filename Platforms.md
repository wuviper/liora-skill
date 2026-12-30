# liora-skill 1.1.0 for project workspaces

Use the standalone `liora-skill.html` for a copy-and-paste workflow without installation. The complete kit includes examples and tests. For direct use, keep the `liora-skill` skill folder intact. Each project archive in the optional platform bundle contains the same skill with a different project path. Downloading an archive alone changes no settings.

| Project archive | Workspace and entry | Invocation |
| --- | --- | --- |
| `codex-project.zip` | [Codex](https://developers.openai.com/codex/skills/) • `.agents/skills/liora-skill/SKILL.md` | Select liora-skill or use `$liora-skill`. |
| `claude-code-project.zip` | [Claude Code](https://code.claude.com/docs/en/skills) • `.claude/skills/liora-skill/SKILL.md` | Try `/liora-skill` with the task. |
| `gemini-cli-project.zip` | [Gemini CLI](https://geminicli.com/docs/cli/skills/) • `.gemini/skills/liora-skill/SKILL.md` | Check `/skills list` and ask to use liora-skill. |
| `grok-build-cli-project.zip` | [Grok Build terminal](https://docs.grok.com/build/agents-window/skills) • `.grok/skills/liora-skill/SKILL.md` | Confirm discovery and ask to use liora-skill. |

For the Grok Build agents window use the shared `.agents/skills/` layout in `codex-project.zip`. Some hosts recognize more than one directory. Avoid duplicate copies within one project. Use the folder layout only in a project where you intend to enable the skill. Inspect the archive before extraction. Keep any existing local modifications.

## Check your environment

1. Verify discovery and open the skill in the target project. Check the active model, supported attachments, file access and tool approvals.
2. Ask for a short comparison of a photo and a table. Expect locations and a separate note for conflicts. Repeat without the photo. Expect the missing evidence to stay open.
3. If parallel review is supported and approved, check that separate reviewers actually return notes. Otherwise use independent passes in one session.
4. Ask for an exported artifact only where a suitable creation tool is available. Reopen it and compare against a known target. Missing readers or playback tools should leave explicit gaps.

These archives provide project folder layouts. Live client discovery has not been tested for this release. Discovery and media capabilities can vary by client version, model, project trust and permissions. The helper scripts require Python 3.8 or later. Local guide selection and planning also need Node.js 18 or later on PATH. The standalone page requires a browser with WebAssembly SIMD. Shell commands in the examples use a POSIX shell. The skill instructions work without a shell.
