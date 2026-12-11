# Tracks: which life-cycle phases a task goes through

Every task follows the software life cycle, but only the phases its type needs. A typo does not
get a requirements phase; a payment change does not skip security review. `/dev-workflow:plan`
picks the track and writes it as `Type` in the handoff file. When a task fits two types, take
the one with more phases.

## The phases and what each leaves behind

Everything is a few lines under a heading in the task's one handoff file, unless noted. No
phase produces a separate document for a single task.

| Phase | Question it answers | Leaves behind |
|---|---|---|
| Requirements | What must be true when this is done, and for whom? | `Goal`, `Acceptance criteria` (each checkable, with how it will be proved), `Out of scope` |
| Design | How will it fit the code and the product? | `Design` (the approach in a few lines, alternatives rejected and why); a decision that outlives the task goes as one dated line in `<workflowDir>/DECISIONS.md`; a visual change names the screens and states it adds |
| Plan | What exactly changes, in what order? | `Files`, `Tests first`, `Size`, `Risks`, and `Rollback` where the track asks for it |
| Build | — | The change, test-first, inside `Files` |
| Verify | Does it do what the criteria say? | Each criterion ticked with evidence (test name or command output line); screenshots where the design gate applies |
| Review | Would someone who did not write it accept it? | `VERDICT` and findings from the separate reviewer; a security review where the track or the paths ask for it |
| Release | How does it reach users, and how is it undone? | Handled by `/dev-workflow:release` for a set of finished tasks |
| Learn | What should not happen twice? | One line in `<workflowDir>/lessons.md`, only when something went wrong or was corrected |

## Tracks

| Type | Use for | Requirements | Design | Plan | Build | Verify | Review | Agents |
|---|---|---|---|---|---|---|---|---|
| `chore` | Docs, copy, comments, formatting, config with no change in behaviour | one-line goal and one criterion | — | files only | main session | the project's checks | none below the one-person tier; otherwise yes | 0 to 1 |
| `bug` | Something that worked, or should, and does not | expected against actual | — | root cause in one line, found before the fix | a failing test that reproduces it, then the fix | that test passes; nearby tests still pass | yes | builder, reviewer |
| `feature` | New behaviour a user or caller can see | full | when it crosses modules, adds a dependency, changes data or an interface, or is visual | full | test-first | every criterion; design gate if visual | yes; security review if it touches `sensitivePaths` | builder, reviewer; advisor if `hard`; architect for a cross-module decision |
| `refactor` | Structure changes, behaviour does not | what stays the same | the target shape | tests that pin current behaviour first | no behaviour change in the same task | the pinned tests pass unchanged | yes | builder, reviewer |
| `dependency` | Adding or upgrading a library or tool | why, and what it replaces | size, licence, maintenance status; breaking changes read from its changelog | files and `Rollback` | the upgrade alone, nothing else | full checks; the app runs | yes | builder, reviewer |
| `data` | Schema, migration, backfill, anything that changes stored data | full | forward and backward steps | `Rollback`, a dry run on a copy, a backup step | the migration and its reverse | the dry run's output | yes, plus a person: running it on live data is the user's action | builder, reviewer |
| `hotfix` | Production is broken now | what is broken, for whom | — | the smallest change that stops the harm | on a branch from what is live | the reproduction no longer fails | one person before it ships | builder or main session |
| `spike` | A question that needs an experiment | the question and a time limit, with the start time from `date` (check it between experiments; at the limit, stop and write the decision from what is known) | — | — | throwaway code, never merged | — | — | 0 to 1 |

After a `hotfix`, plan a `bug` task for the root cause and its missing test. A `spike` ends in a
decision line and, if it leads to work, a `feature` task planned from scratch.

## Skills from official plugins, loaded on demand

These plugins are installed on the account but kept switched off, so they add nothing to a
session until a task needs one of their skills. When a phase below applies, get the skill
file's path with `python3 <plugin folder>/hooks/dw.py skill <plugin> <skill>` (the plugin
folder is two levels above this file), read that file, and follow it for that phase. If the
command says "not installed", do the phase as written above and mention it once. Do not
switch a plugin on from inside a task.

| Phase or track | Plugin | Skill |
|---|---|---|
| Design, for a `feature` that crosses modules or adds a service | `engineering` | `system-design`; `architecture` when a lasting decision is recorded |
| Plan, for a `feature` or `refactor` with no obvious test approach | `engineering` | `testing-strategy` |
| A `bug` with no known cause | `engineering` | `debug` |
| Planning a `refactor` or choosing what to clean up | `engineering` | `tech-debt` |
| `hotfix` while production is down, and the write-up after | `engineering` | `incident-response` |
| Release | `engineering` | `deploy-checklist` |
| Documentation tasks | `engineering` | `documentation` |
| Building anything visual | `frontend-design` | `frontend-design` |
| Verify and review of a visual change (the design gate) | `design` | `design-critique` and `accessibility-review` on the screenshots; `design-system` for tokens and components |
| Slop check of a visual change | none (user-level copy of `nutlope/hallmark`) | `~/.claude/dev-workflow/hallmark/scripts/sloplint.mjs`; `references/gates.md` for what a finding means |
| User-facing text | `design` | `ux-copy` |
| Any review | bundled | `/code-review`, `/security-review` alongside the separate reviewer |

Read one skill file per need, not the whole plugin. In a project whose `taskWorkflow` is
`project`, this table still applies: use the skill at the matching point of the project's
own workflow.

## Keeping the cost down

- One handoff file per task holds every phase. A feature too large for one sitting is split
  first with `/dev-workflow:spec`, which writes one spec and a list of tasks; each task then
  has its own track.
- A phase marked "—" is skipped, not filled with a sentence saying it does not apply.
- The `Agents` column is a ceiling. Each agent starts with an empty context and reads what it
  needs again, so a second builder or reviewer run is the largest cost a task can add: fix the
  brief before starting another.
- Size (`straightforward`, `standard`, `hard`) picks the model inside a track; the track picks
  the phases. A `chore` or a small `bug` is usually `straightforward`.
- If the work shows the type was wrong (a "bug" that needs a design, a "chore" that changes
  behaviour), stop, change `Type` in the handoff file and do the phases that were skipped.
