# <Project name>

<One line: what this is and who it is for.>

## Commands

- Test one file while iterating: `<cmd> <path>`
- Full checks once at the end: `<test>`, `<lint>`, `<typecheck>` (same as `.claude/dev-workflow.json`)
- Run the app: `<cmd>`

## Rules

- <Hard rule that is never bypassed, e.g. never edit generated code in `gen/`.>
- <Git: branch naming, who merges, signing, GitHub account.>
- Secrets stay out of code, logs and chat; `.env` files are never read.

## Domain notes

- <Terms, invariants and gotchas a newcomer would get wrong. Point to docs instead of copying them.>

## Models

| Work | Agent | Model |
|---|---|---|
| Searches, lookups, log summaries | `dev-workflow:scout` | Haiku |
| Orchestration, planning, chores | main session | Sonnet |
| Implementation and tests, tasks sized straightforward (`build.straightforward`) | `dev-workflow:builder` | Sonnet |
| Implementation of a task sized standard or hard, or after a failed straightforward build (`build.standard`, `build.hard`) | `dev-workflow:builder` | Opus |
| Independent review, every task that gets one (`review`) | `dev-workflow:reviewer` | Opus |
| Cross-check of standard, hard, data and sensitive tasks, in parallel (`crossCheck`) | a second `dev-workflow:reviewer` | Sonnet |
| Hard bugs, plan review, design trade-offs in one module (advice only) | `dev-workflow:advisor` | Opus |
| Architecture decisions only (advice only) | `dev-workflow:architect` | Fable |

These are the defaults. Change any of them in `models` in `.claude/dev-workflow.json` (this
project) or `~/.claude/dev-workflow/defaults.json` (all projects); `dw.py models` prints what is
in force. Every model runs at medium effort.

## Workflow

Describe the task in plain words. The dev-workflow `go` skill takes it from request to
finished: it picks the type, size, phases and models, then plans, builds test-first, reviews
and commits. Type `/clear` between tasks. The plan gives each task a type (chore, bug, feature, refactor, dependency, data,
hotfix, spike) and only the phases that type needs. A large feature gets a spec
and a task list first; "ship it" runs the release steps. Handoff files in `<handoffDir>/` are the record, not chat. The project profile, risk tiers and
decisions are in `<workflowDir>/`. `/dev-workflow:setup` repairs this setup;
`/dev-workflow:refresh` checks it against the current Claude Code documentation.
