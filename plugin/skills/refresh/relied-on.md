# What this workflow relies on

Documented Claude Code behaviour the plugin and the setup command depend on. Last checked
2026-11-28 against Claude Code 2.1.332. Pages are under `https://code.claude.com/docs/en/`.
`/dev-workflow:refresh` re-checks every row and updates this file.

| # | Behaviour relied on | Used by | Page |
|---|---|---|---|
| 1 | A PreToolUse hook that exits with code 2 blocks the call and its stderr goes to Claude; any other non-zero exit does not block | guard | hooks |
| 2 | PostToolUse `hookSpecificOutput.updatedToolOutput` replaces a built-in tool's output | trim | hooks |
| 3 | Hook JSON `systemMessage` is shown to the user | nudge, refresh reminder | hooks |
| 4 | SessionStart exists and takes the matcher `startup` | refresh reminder | hooks |
| 5 | `${CLAUDE_PLUGIN_ROOT}` expands in a plugin's `hooks/hooks.json` | all hooks | hooks, plugins |
| 6 | Tool names for matchers: `Bash`, `Read`, `Edit`, `Write`, `NotebookEdit` | guard matcher | tools-reference |
| 7 | Deny rule `Read(**/name)` matches at any depth; `Read(./name)` only in the start folder; deny wins in every permission mode | template settings, setup stage 2 | permissions |
| 8 | A Read deny rule also stops common shell commands that read the file (`cat`, `cp` and similar), so it can break an existing script; it does not stop a script that opens the file itself | setup stage 3 test | permissions, best-practices |
| 9 | `permissions.defaultMode: "auto"` works only in user or managed settings | setup stage 1 and 2 | permission-modes, settings |
| 10 | Auto mode may push to the default branch unless an `ask` rule for `git push` exists | setup stage 1 | permission-modes, auto-mode-config |
| 11 | The sandbox runs on macOS, Linux and WSL2 and does not cover the file tools, hooks or MCP servers | setup stage 1 | sandboxing |
| 12 | Skill frontmatter `disable-model-invocation: true` keeps a skill out of the model's reach and its text out of context until typed | every command | skills |
| 13 | Agent frontmatter fields `model`, `effort`, `tools`, `disallowedTools`; model aliases `haiku`, `opus`, `fable` | agents | sub-agents |
| 14 | Instruction files: target under 200 lines; `.claude/rules/*.md` with `paths:` load on demand; `@` imports do not reduce context | setup stage 2 | memory |
| 15 | `/doctor prompt-audit`, `/context`, `/usage` exist | setup stages 1 and 3, refresh | commands, memory, costs |
| 16 | `claude plugin marketplace add` and `update`, `claude plugin install`, `update` and `uninstall`, with a folder marketplace | installer | plugins |
| 17 | Environment caps `BASH_MAX_OUTPUT_LENGTH`, `MAX_MCP_OUTPUT_TOKENS`, `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` | template settings | settings, mcp |
| 18 | `enabledPlugins` in project settings turns a plugin on or off for that project (`name@marketplace`: true or false); every enabled plugin's skill and agent descriptions are in context each turn | setup stage 2, plugins.md | plugins, settings |
| 19 | A model passed when an agent is started overrides the `model` in its frontmatter; alias `opus` | build command (hard tasks, review fixes) | sub-agents |
| 20 | `syncClaudeAiSkills: false`, `syncClaudeAiPlugins: false` and `"<name>@synced": false` in `enabledPlugins` stop claude.ai account skills and plugins loading in terminal sessions (measured 2026-11-29: 50,416 to 42,824 tokens at session start in one project); the desktop app can still deliver them | setup stage 1, account settings | settings-reference |
| 21 | `claude -p ... --output-format json` reports `usage` for the request, so a one-word prompt measures the session-start context | `scripts/session-baseline.sh` | headless, cli-reference |
| 22 | A `SessionEnd` hook gets `transcript_path`, `session_id` and `cwd`; assistant lines in the transcript carry `message.model` and `message.usage` | metrics | hooks |
| 23 | `claude plugin eval <path>` runs a plugin's cases (default 3 runs per case, with a no-plugin arm); `--max-cost-usd` caps the spend (checked 2026-12-10 with `--help` on 2.1.341) | refresh | cli-reference |
| 24 | The bundled `claude-api` skill has a `prompt-audit` subcommand that reports and proposes a diff, and edits only when asked (checked 2026-12-10 on 2.1.341) | refresh | skills |

Not yet checked against the documentation (carried over from the first version of the plugin):
rows 16 and 17, and the `effort` field's accepted values per model in row 13.
