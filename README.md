<div align="center">

# claude-dev-workflow

**A lean, safe and checked way to build software with Claude Code.**

Describe the task in plain words. It is planned, built test-first, reviewed by a second agent
that did not write it, and committed, on the right model for its size, with guard rails that
catch the expensive mistakes, while what every session loads stays small (about 330 tokens).

[![CI](https://github.com/tauqeer13/claude-dev-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/tauqeer13/claude-dev-workflow/actions/workflows/ci.yml)
[![Plugin version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Ftauqeer13%2Fclaude-dev-workflow%2Fmain%2Fplugin%2F.claude-plugin%2Fplugin.json&query=%24.version&label=plugin)](CHANGELOG.md)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/license-PolyForm%20Noncommercial-blue)](LICENSE.md)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](https://code.claude.com/docs/en/plugins)

[Install](#install) · [Quick start](#quick-start) · [How it works](#how-it-works) ·
[Departments](docs/departments.md) · [Configuration](docs/configuration.md) ·
[Comparison](docs/comparison.md) · [FAQ](#faq) · [Contributing](CONTRIBUTING.md)

</div>

> Unofficial: a community project, not made, endorsed or supported by Anthropic. "Claude" and
> "Claude Code" are Anthropic's trademarks. Free for personal and other noncommercial use; see
> [License](#license).

<details>
<summary><b>New to these terms?</b> A short glossary.</summary>

| Term | Meaning |
|---|---|
| Skill, agent | Claude Code extensions. A *skill* is an instruction file Claude can follow; an *agent* (subagent) is a separate Claude instance with its own model and tools that a session can start. |
| Hook | A small program Claude Code runs before or after a tool call, here to block risky actions or shorten long output. |
| Handoff file | One short Markdown file per task (`docs/handoff/<task>.md`): goal, acceptance criteria, allowed files, evidence and status. It is how a task survives `/clear`. |
| Task type | What kind of change it is: `chore` (docs, config, no behaviour change), `bug`, `feature`, `refactor`, `dependency`, `data`, `hotfix`, `spike`. The type decides which steps the task gets. |
| Task size | `straightforward`, `standard` or `hard`. The size decides which model builds it. |
| Department | A short checklist for one kind of work (API, payments, mobile...) read only when a task needs it. |
| Risk tier | Your project's rule for what an agent may merge alone and what needs one or two people. |
| Design gate | For projects with a user interface: the screenshots and design review a visual change needs before it is done. |
| Deny rule | A Claude Code permission rule that forbids a tool call outright, for example reading `.env`. |

</details>

## Why

Claude Code is powerful out of the box, but on real projects the same problems keep appearing:

| Problem | What this project does about it |
|---|---|
| **Every session pays for context it never uses.** Each installed skill and agent adds its description to every request. | Only one skill (`go`) and five agent descriptions are listed: about 330 tokens. Commands, 16 department playbooks and the engineering standards are read only when a task needs them. |
| **Code is written and judged by the same agent.** It grades its own homework. | A separate reviewer, which never sees the builder's notes, checks the diff against the acceptance criteria and runs the tests itself. Risky changes get a second reviewer on another model. |
| **Big requests turn into big surprises.** | Every task gets a type, a size and a plan with checkable criteria before any code. Large features become a spec and a list of small tasks you approve once. |
| **Tests come last, if at all.** | Builds are test-first: a failing test, then the smallest change that passes, then the full checks. |
| **The most expensive model is used for everything,** or the cheapest for things it cannot do. | The task's size picks the model: by default Haiku for lookups, Sonnet for simple builds, Opus for risky builds and every review. Each is yours to change. |
| **One slip can leak a secret or overwrite `main`.** | A hook catches the assistant's mistakes: it blocks reading `.env` and keys, writing live secrets, force pushes, `--no-verify` and pushes to protected branches. If the hook itself fails, it blocks. (It is a safety net, not a sandbox.) |
| **Work is lost at `/clear`,** so sessions grow until they are slow and costly. | Each task's state lives in a small handoff file, so you can clear after every task and pick up exactly where you left off. |
| **Every project is different,** and one CLAUDE.md does not fit all. | A setup interview writes rules, deny lists, risk tiers and a design gate for each project, then proves they work. |
| **Claude Code changes every week.** | `refresh` checks your setup against new releases and proposes changes as diffs. |
| **Nobody knows what it costs.** | A hook writes each session's tokens, models and guard blocks to a local CSV. |

## Features

- **One plain-language entry point.** Ask for what you want; `go` decides whether it is a
  question, a task, a large feature, a release or a pause, and says how it understood you.
- **A life cycle that scales with the task:** `chore`, `bug`, `feature`, `refactor`,
  `dependency`, `data`, `hotfix` and `spike` each get only the phases they need.
- **Agents by model tier:** `scout`, `builder`, `reviewer`, `advisor` and `architect`, all at
  medium effort.
- **16 departments** that bring the right checklist to the right task: engineering, QA, DevOps,
  API, database, frontend, mobile, performance, privacy, payments, i18n, docs, AI features,
  design, product and security.
- **A fail-closed guard**, **output trimming** for long test logs, a **`/clear` reminder** and
  **per-session metrics with list-price cost**, an optional **per-task budget** that only you see,
  and `/dev-workflow:cost` reports, all as small Python hooks with no dependencies.
- **Project setup** with three profiles (Lite, Standard, Strict), a design gate for user
  interfaces, and risk tiers that decide what an agent may merge alone.
- **Certification readiness audit** against SOC 2, ISO/IEC 27001 (information security),
  ISO/IEC 42001 (AI management), WCAG (accessibility), OWASP ASVS (application security) and
  SLSA (supply-chain integrity).
- **Keeps its own instructions current.** Setup and `/dev-workflow:refresh` look for rules written
  for older models (check-again lines, reasoning scripts, forced helpers) and for secrets in
  instruction files, and propose changes as diffs. Refresh proposes testing a prompt change
  before and after, within a cost limit you set.
- **Works without the plugin, too:** paste [`SETUP_PROMPT.md`](SETUP_PROMPT.md) into any session.

## How it works

```mermaid
flowchart LR
    A["You: 'Add CSV export'"] --> B{go}
    B -->|question| Q[Answer]
    B -->|too large| S[Spec + task list<br/>one approval]
    B -->|task| P["Plan<br/>type · size · departments<br/>handoff file"]
    P --> BLD["Build, test-first<br/>Sonnet or Opus by size"]
    BLD --> R["Independent review<br/>Opus (+ Sonnet cross-check)"]
    R -->|findings| BLD
    R -->|pass| F["Finish<br/>checks · evidence · commit"]
    F --> C["/clear"]
    G[["Guard hook<br/>secrets · branches · force push"]] -.watches every tool call.-> BLD
```

The plan writes one handoff file per task (goal, acceptance criteria, the only files it may
touch, the tests to write first). The builder works inside that list. The reviewer judges the
diff against it. Finish records the evidence and commits on a task branch. The run stops only
for decisions that are yours: cost, credentials, anything irreversible, or a review that fails
twice.

## Install

**Recommended: as a Claude Code plugin.** Inside Claude Code (2.1.275 or later):

```text
/plugin install dev-workflow --marketplace tauqeer13/claude-dev-workflow
```

On older versions, or from a terminal:

```bash
claude plugin marketplace add tauqeer13/claude-dev-workflow
claude plugin install dev-workflow@claude-dev-workflow
```

Check your version with `claude --version`. Restart Claude Code after installing. To update:
`claude plugin marketplace update claude-dev-workflow`, then
`claude plugin update dev-workflow@claude-dev-workflow`. To remove:
`claude plugin uninstall dev-workflow@claude-dev-workflow`. What changed in each version is under
[Releases](https://github.com/tauqeer13/claude-dev-workflow/releases) and in the
[changelog](CHANGELOG.md).

**Full install, with the optional working rules** (recommended if you use it every day, and for
contributors):

```bash
git clone https://github.com/tauqeer13/claude-dev-workflow.git
cd claude-dev-workflow && ./install.sh
```

This also changes three user settings, only where you have not chosen your own: `model: sonnet`
(the default model for your sessions), `effortLevel: medium`, and
`CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1` (turns off Claude Code's built-in advisor, which consults a
larger model on its own; this workflow asks its own advisor only when a task needs one). It adds
a short block of working rules to `~/.claude/CLAUDE.md` and backs everything up first. Update
with `git pull && ./install.sh`; remove with `./install.sh --uninstall`. See
[what changes on your machine](#what-changes-on-your-machine).

**No install at all:** paste [`SETUP_PROMPT.md`](SETUP_PROMPT.md) into a new session.

Requirements: Claude Code, `python3` 3.10+, `git`; macOS, Linux or WSL2.

## Quick start

1. Open Claude Code at the root of your project and run `/dev-workflow:setup`. Answer a few
   rounds of questions (each has a recommended answer) and approve the plan once. Setup is what
   switches the guard on and writes the project's rules; without it, `go` tells you the
   workflow is not set up there and offers to set it up.
2. Ask for something:

   ```text
   Users should be able to export the reports table as CSV.
   ```

   Claude first says how it understood the request, then carries it through:

   ```text
   Taking this as a feature, size standard: plan, build on Opus, review, finish.
   ```

3. When it reports the commit, type `/clear` and ask for the next thing.

More examples:

| You say | What happens |
|---|---|
| "Why does checkout call the tax service twice?" | An answer, with the code it read. Nothing changes. |
| "The date picker breaks on Safari" | A `bug` task: a test that reproduces it, the fix, a review. |
| "Build a billing system" | A spec with requirements and a task list for your approval, then one task per session. |
| "Carry on" | The next task from the open spec, or the unfinished handoff. |
| "Ship it" | The release checklist and rollback plan; going live stays your action. |
| "Are we ready for SOC 2?" | A readiness audit listing each gap with evidence and a fix. |

All commands are listed in [Usage](docs/usage.md). A complete worked example, with the handoff
file, the review and the final report, is in [docs/example.md](docs/example.md).

## What changes on your machine

| Where | What | Undo |
|---|---|---|
| Claude Code plugins | the `dev-workflow` plugin and its marketplace | `claude plugin uninstall dev-workflow@claude-dev-workflow` |
| `~/.claude/dev-workflow/` | `standards.md` (created on first use), `metrics.csv` (one row per session) | delete the folder |
| `~/.claude/settings.json`, `~/.claude/CLAUDE.md` | only with `./install.sh`: the three settings above and the rules block, backed up first | `./install.sh --uninstall` |
| Your project, after setup | `CLAUDE.md`, `.claude/settings.json`, `.claude/dev-workflow.json`, `docs/workflow/`, `docs/handoff/` | delete `.claude/dev-workflow.json` to switch the hooks off; the rest are ordinary files |

Setup asks whether the project files are shared with your team (committed) or kept personal.
Nothing is sent anywhere: the hooks are local Python, and the metrics are numbers plus the task's file name, never message text.

## Departments

Each department is a short checklist with a definition of done, read only when a task needs it.
Setup proposes the ones your project needs from the files it finds (a `Dockerfile` suggests
DevOps, a `migrations/` folder suggests Database, a payment SDK suggests Payments) and you
confirm them once.

| | | | |
|---|---|---|---|
| engineering | qa | devops | api |
| database | frontend | mobile | performance |
| privacy | payments | i18n | docs |
| ai | design | product | security |

Details and how to add your own: [docs/departments.md](docs/departments.md).

## Customisation

Everything is a plain file you can read and change:

- **Per project:** `.claude/dev-workflow.json` sets protected branches and paths, secret
  patterns, checks, departments, the design gate, trimming, metrics, and whether to use this
  task process at all. See [Configuration](docs/configuration.md).
- **Models:** the model for lookups, each build size, review, the cross-check, advice and
  architecture are defaults you can change per project (`models` in `.claude/dev-workflow.json`)
  or for all projects (`~/.claude/dev-workflow/defaults.json`). See [Models](docs/configuration.md#models).
- **Standards:** replace `plugin/standards/engineering.md` with your organisation's.
- **Departments:** add a playbook in `plugin/departments/`.
- **Projects with their own process:** `"taskWorkflow": "project"` keeps it and adds only the
  guard, risk tiers, design gate and refresh.

## What's inside

| Part | Path | Loaded in every session? |
|---|---|---|
| Router and commands | `plugin/skills/` (`go`, `setup`, `refresh`, `spec`, `plan`, `build`, `review`, `finish`, `release`, `handoff`, `advise`, `audit`, `cost`) | Only `go`'s description |
| Agents | `plugin/agents/`: `scout` Haiku, `builder` Sonnet (Opus for standard and hard tasks), `reviewer` Opus (plus a Sonnet cross-check), `advisor` Opus, `architect` Fable (Anthropic's most capable model, used only for architecture decisions, which are rare). These are defaults: each can be changed per project or for all projects ([Models](docs/configuration.md#models)) | Their five descriptions |
| Departments | `plugin/departments/`: index, signals and 16 playbooks | No |
| Hooks | `plugin/hooks/dw.py`: guard, trim, nudge, metrics, budget, refresh reminder; prices in `prices.json` | No |
| Engineering standards | `plugin/standards/engineering.md` | No, read per change |
| Project template | `plugin/template/` | No |
| Working rules (optional) | `global/CLAUDE.lean.md` | Yes, about 30 lines, if installed |
| Paste-in setup | `SETUP_PROMPT.md` | No |

### Token budget

| What | When it is loaded | Size |
|---|---|---|
| `go` description + five agent descriptions | every session | about 330 tokens |
| Working rules block (`./install.sh` only) | every session | about 480 tokens |
| Department index | when a task is planned | about 520 tokens |
| One department playbook | when a task uses it | about 270 tokens (at most 380) |
| A command's instructions (plan, build, review...) | when that step runs | a few hundred tokens each |

A test fails if the always-loaded descriptions grow past about 1,200 tokens or a playbook past
1.5 KB.

## How it compares

Projects such as [superpowers](https://github.com/obra/superpowers),
[ECC](https://github.com/affaan-m/ECC) and [spec-kit](https://github.com/github/spec-kit) are
excellent and often broader. claude-dev-workflow is narrower on purpose: a small, measured
resting cost, model choice by task size, an independent review, enforced safety and per-project
setup. The
full, honest comparison, including what others do better, is in
[docs/comparison.md](docs/comparison.md).

## FAQ

**Will it slow me down on small things?**
A question is just answered. A `chore` (docs, copy, config) skips the agents and the review
unless your risk tiers ask for one. Only real changes get the full cycle.

**Does it work with my existing setup or other plugins?**
Yes. Its hooks act only in projects with `.claude/dev-workflow.json` (apart from creating the
standards file once), only `go` can start on its
own, and a project with its own process keeps it (`"taskWorkflow": "project"`).

**Does it send my code anywhere?**
No. It is prompts, playbooks and local Python hooks. Metrics stay in
`~/.claude/dev-workflow/metrics.csv` and contain numbers and task file names, never message text.

**Can it push or merge on its own?**
Only where your project's risk tiers allow it. Pushes to protected branches, force pushes and
`--no-verify` are blocked by the guard regardless.

**What does it cost to run?**
At rest, about 330 tokens (see the [token budget](#token-budget)). Per task, the models its size
picks. `/dev-workflow:cost` shows what your own sessions and tasks cost at list prices, each plan
estimates the task from your past ones, and `budget.taskUSD` asks you before a task goes past a
ceiling you set.

**The guard blocked something I need. What now?**
The block message says why. If it is right, ask Claude to do it another way (it will). If the
rule does not fit your project, change it in `.claude/dev-workflow.json`: `allowPushTo` for a
branch you push to directly, `secretAllow` for one file you want Claude to read. More in
[Troubleshooting](docs/troubleshooting.md).

**Is the guard a security boundary?**
No. It catches an assistant's mistakes; a script that opens files itself can get past it. Use
Claude Code's sandbox where you need a hard boundary. See [SECURITY.md](SECURITY.md).

**Can I use it at work?**
The licence allows noncommercial use. For commercial use, contact the author through GitHub.

## Documentation

- [Getting started](docs/getting-started.md): install, setup, first task
- [Usage](docs/usage.md): every command, the task types and sizes, multi-project updates
- [Configuration](docs/configuration.md): every setting, models, standards, working rules
- [Departments](docs/departments.md): the 16 playbooks and how they are chosen
- [Hooks and measurement](docs/hooks.md): guard, trim, nudge, metrics
- [Worked example](docs/example.md): one task from request to commit
- [Troubleshooting](docs/troubleshooting.md): common problems and fixes
- [Comparison](docs/comparison.md): how it differs from other projects
- [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

## Contributing

Contributions are welcome: bug reports, sharper checklists, new departments, hook fixes and
docs. Start with [CONTRIBUTING.md](CONTRIBUTING.md); please follow the
[Code of Conduct](CODE_OF_CONDUCT.md) and report security issues as described in
[SECURITY.md](SECURITY.md).

## License

Source-available under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): free for
personal, research, educational, charitable and other noncommercial use. It is not an OSI open
source licence. Commercial use needs the author's written permission; see [NOTICE](NOTICE).
