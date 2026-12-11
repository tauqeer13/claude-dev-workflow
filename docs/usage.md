# Usage

Day to day you do not need any command: describe the task in plain words in a project that has
been set up. This page lists everything you can do when you want to choose the step yourself.

## Commands

The `go` skill is the one skill the model may start by itself; it routes each request
(question, task, large feature, release, pause, setup, refresh). The commands below still work
when you want to pick the step yourself. A project that already has its own task workflow sets
`"taskWorkflow": "project"` and keeps it; the plugin then adds only the guard, profile, risk
tiers, design gate, lessons and refresh.

| Situation | What to type in Claude Code, at the project root |
|---|---|
| New or existing project, first time | `/dev-workflow:setup` |
| Continue the setup after `/clear` | `/dev-workflow:setup` (it resumes from its status file) |
| See where the setup stands | `/dev-workflow:setup status` |
| After a Claude Code update, or when reminded | `/dev-workflow:refresh` |
| Day-to-day work, one command | `/dev-workflow:go <ask>`, then `/clear`; with no argument it takes the next task from the open spec |
| Day-to-day work, step by step | `/dev-workflow:plan <ask>` → `build` → `review` → `finish`, then `/clear` |
| A feature too large for one task | `/dev-workflow:spec <feature>`, then `plan` with no argument for each task |
| Find and remove AI-slop design in web pages | `/dev-workflow:slop [path]` (reports first) |
| Shipping | `/dev-workflow:release [version]` |
| Pause a task | `/dev-workflow:handoff` |
| Second opinion | `/dev-workflow:advise <question>` |
| What the work cost | `/dev-workflow:cost [--days N]` |
| A machine without the plugin | paste `SETUP_PROMPT.md` |

## What setup does

Three stages, one session each, state in `<workflowDir>/setup/STATUS.md`:

1. **Discover.** Reads the project (stack, commands, CI, deploy path, user interface, existing
   Claude files), measures the always-loaded context, audits what exists, then interviews the
   user in short rounds: product, stakes, people, delivery, look and feel (only with a user
   interface), quality, budget and autonomy. Writes the project profile, an audit and a plan,
   and asks for one approval.
2. **Build.** Writes only project files: `CLAUDE.md` (under 200 lines), path-scoped rules,
   settings with secrets deny rules, `.claude/dev-workflow.json` (which turns the hooks on),
   risk tiers, an optional design gate, a decisions log. Existing files are changed by diff.
3. **Prove.** A fake-secrets test with a control case, harmless guard probes, the project's
   checks, a second measurement, a prompt audit, and a report with the owner-only actions.

Stage 1 also picks official plugins and bundled commands for the project from
`plugin/skills/setup/plugins.md` (language server for the stack, `frontend-design` with a user
interface, `session-report` for measuring, heavier ones only for Strict), enabled per project
and approved by name.

Profiles: **Lite** (solo, prototype), **Standard** (live product or team), **Strict** (money,
personal data, legal exposure). The interview picks one; it decides how much gets built.

## The life cycle, scaled to the task

`plan` gives each task a type and a size. The type picks the phases
(`plugin/skills/plan/tracks.md`); the size picks the model.

| Type | Phases it gets |
|---|---|
| `chore` | goal, change, checks |
| `bug` | expected against actual, root cause, reproducing test, fix, review |
| `feature` | requirements, design where needed, plan, test-first build, verification, review, security review on sensitive paths |
| `refactor` | tests that pin behaviour, change, same tests pass, review |
| `dependency` | why, licence and breaking changes, upgrade alone, full checks, review |
| `data` | forward and backward steps, dry run, backup, review plus a person; the live run is the user's |
| `hotfix` | smallest fix from what is live, one person, then a `bug` task for the cause |
| `spike` | a question, a time limit, a decision; no merged code |

Every phase is a few lines in the task's one handoff file. `release` covers shipping and
rollback; `finish` adds a line to `lessons.md` when something went wrong, and a repeated lesson
becomes a rule or a guard setting. Setup adapts all of this to the project type
(`plugin/skills/setup/project-types.md`): web, API, library, command-line tool, mobile, data,
infrastructure, multi-repository workspace.

## What refresh does

Compares the installed Claude Code version and the official documentation with what the
workflow relies on (`plugin/skills/refresh/relied-on.md`), looks for built-ins that replace
parts of it, re-checks the project's setup and profile, and proposes each change as a diff with
its source. Nothing is applied without approval. A session-start hook reminds the user when
Claude Code has changed and 30 days (`refreshDays`) have passed since the last check.

## Plain requests and where they go

| You say | `go` does |
|---|---|
| A question, "explain", "look at", "what do you think" | Answers it. No task, no files |
| "Fix the date picker on Safari" | A `bug` task: reproducing test first, then the fix, then review |
| "Add CSV export to reports" | A `feature` task: plan, test-first build, review, finish |
| "Build a billing system" | Too large for one task: interview, spec, task list, one approval |
| "Carry on", "next" | The next unticked task of the open spec, or the unfinished handoff |
| "Ship it", "release" | The release checklist; going live stays your action |
| "Stop for today" | Writes the handoff file so the next session continues |
| "I'm stuck on this bug" | A second opinion from the advisor |
| "Are we SOC 2 ready?" | The certification-readiness audit |

## Task sizes and models

The plan sizes every task, and the size picks the model that builds it. Reviews always run on
Opus.

| Size | When | Built on |
|---|---|---|
| `straightforward` | fully specified, follows an existing pattern, a few files in one module, lowest risk tier | Sonnet |
| `standard` | everything else with a clear plan | Opus |
| `hard` | unclear design, several modules, or a bug with no known cause (advice first) | Opus |

When unsure, the larger size wins. A `straightforward` build that fails its checks once is rebuilt as `standard`, on that size's model
(Opus by default).

## Several projects (clone install)

With a clone install, `apply.sh` keeps a list of your projects in
`~/.claude/dev-workflow/projects.txt` and updates them together.

```bash
<clone>/apply.sh              # every registered project
<clone>/apply.sh <dir>        # register a project and apply (new ones get setup)
<clone>/apply.sh --check      # report only
```

It runs the tests (and stops if one fails), then `install.sh`, then for each project in
`~/.claude/dev-workflow/projects.txt` backs up `CLAUDE.md` and `.claude/*.json` and runs
`scripts/sync_project.py`: the plugin's `## Models` table and the output caps are brought up
to date, and own-written routing that contradicts the policy, a project `model` or
`advisorModel`, missing secret deny rules and unknown config keys are reported. A project
without `.claude/dev-workflow.json` gets `/dev-workflow:setup` started in it. Restart open
Claude Code sessions afterwards to load the new plugin version.
