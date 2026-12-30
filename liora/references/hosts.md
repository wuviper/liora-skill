# Choose a workspace

Keep the complete `liora` folder intact. These are project paths for users who choose to enable a skill. Review permissions and the project before activating it. Verify discovery in the current session. If discovery is unavailable, use the entry file as instructions and provide only the guides needed.

| Workspace | Project entry | How to begin |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/liora/SKILL.md` | Check the skills list. Ask `$liora Compare the attached records.` Confirm workspace scope and the available viewers. |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/liora/SKILL.md` | Try `/liora Compare the attached records.` Inspect the available tools and approval settings. |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/liora/SKILL.md` | Check `/skills list`. Ask to use Liora to compare the attached records. Check the activated skill and readable attachments. |
| [Grok Build](https://docs.grok.com/build/agents-window/skills) | `.grok/skills/liora/SKILL.md` for the CLI or `.agents/skills/liora/SKILL.md` for the agents window | Check discovery and ask to use Liora to compare the attached records. Confirm which readers and search tools are enabled. |

The optional Python helpers work with local paths. A chat attachment might be visible to a model without a path that a script can open. Use direct inspection in that case and declare its kind to the planner. A host without Python can follow the same guides. Never claim a helper ran unless its result is available.

A new workspace can be checked with a harmless image and a short table. Confirm that Liora was selected, both inputs were read and the answer cites a region and a cell. Repeat with one inaccessible input. Expect a precise gap. Test delegation and export separately before relying on them.
