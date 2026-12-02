# Hooks and measurement

Hooks do nothing unless the project has `.claude/dev-workflow.json` (written by setup). One
exception: at session start, in any folder, the plugin creates
`~/.claude/dev-workflow/standards.md` if it is missing (it never replaces an existing one).

- **guard** (PreToolUse): blocks reading or editing `.env`, keys and credentials (more names
  through `secretFiles`; one named file exempted by the owner through `secretAllow`), writing
  live-looking secrets, editing `protectedPaths` with the Edit and Write tools (a shell
  command that writes such a file is not caught), `--no-verify`, force push, and pushes to
  `protectedBranches` not in `allowPushTo`. In a workspace folder holding several repositories it
  checks the branch of the repository the command acts on (`git -C <folder>` or an earlier
  `cd`), with per-repository settings under `repos`, including `readOnly`. It blocks on its own
  errors. It is one layer, not a
  wall: a script or interpreter that opens a file itself gets past it, as it gets past deny
  rules; the sandbox is the answer where that matters.
- **trim** (PostToolUse, Bash): output of a test, lint or build command longer than
  `trim.maxLines` (60) becomes the failure-looking lines plus the last 15; the full output is
  saved under `$TMPDIR/dev-workflow-output/`.
- **nudge** (Stop): when the transcript passes `clearNudgeKB`, reminds the user to hand off and
  `/clear`. Transcript size is an approximation of context use.
- **metrics** (SessionEnd): one row of numbers per session; see Measuring below.
- **budget** (run inside the guard's call on Bash, Read, Edit and Write, after the guard allows
  it; only with `budget.taskUSD` set): counts the task's spend
  at list prices and tells you, never Claude: a notice at `noticeAt` (80%), then at the ceiling
  a permission prompt before the next tool call, again after each further 10%. Allow to go on;
  deny and ask for a handoff to stop. See Cost and budget below.
- **version** (SessionStart): the refresh reminder (see [Usage](usage.md#what-refresh-does)).

trim, nudge, version, metrics and budget fail open; they never block work.

## Measuring

Every session in a set-up project adds one row to `~/.claude/dev-workflow/metrics.csv` when it
ends (a `SessionEnd` hook; outside every repository, numbers only, no message text): project,
task workflow, turns, models, input, output and cache tokens (each reply counted once), the
same for its subagents (`sub_*`), subagents started, guard blocks, the size of tool output,
the list-price cost (`cost_usd`, `sub_cost_usd`, `models_usd`), and the task: the name, `Type`,
`Size` and `Expected cost` of the handoff file the session edited. A file from an older version
is rewritten once under the new header. Turn it off per project with `"metrics": false`. Two sessions creating the file at the same
moment can write the header twice; skip repeated header rows when reading.

```bash
scripts/session-baseline.sh <project folder> <an empty folder>
```

Prints the tokens a fresh session carries before any work, per folder. The empty folder is the
floor; the rest is what the project and the account add to every session.

## Cost and budget

Each reply is priced by its own model from `plugin/hooks/prices.json` (list prices per million
tokens, with the date they were checked; cache writes split into 5-minute and 1-hour when the
transcript says so). A model missing from the file is counted in `unpriced`, not guessed. On a
subscription plan the dollars show the size of the work, not a bill.

- `/dev-workflow:cost [--days N] [--project NAME] [--task SLUG]`: spend by project, task type
  and size, model, main session against subagents, and each task's expected against actual cost.
- The plan writes `Expected cost:` into the handoff file from past tasks of the same type and
  size (the median and the 80th percentile, once there are 3), so estimates improve as you work.
- `"budget": {"taskUSD": 5}` sets a ceiling per task: past sessions of the task (from
  `metrics.csv`) plus this session and its subagents. Claude never sees the budget, so it does
  not cut corners to save money. Before a handoff file exists the session alone is counted.

## Where the files are

| File | Written by | Holds |
|---|---|---|
| `~/.claude/dev-workflow/metrics.csv` | `metrics` (SessionEnd) | one row of numbers per session |
| `$TMPDIR/dev-workflow-output/` | `trim` | the full output of trimmed commands |
| `$TMPDIR/dev-workflow-nudge/` | `nudge` | the transcript size last reported, per session |
| `$TMPDIR/dev-workflow-budget-<uid>/` | `budget` | per session: how far each transcript was read, the spend so far |

None of these is inside a repository, and none holds message text.
