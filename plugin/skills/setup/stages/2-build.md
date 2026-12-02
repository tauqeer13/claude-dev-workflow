# Stage 2: build

Read `<workflowDir>/setup/PLAN.md` and `<workflowDir>/PROJECT_PROFILE.md`. Build what the plan
lists, ticking each task in `STATUS.md` with its check's output. If something the
plan did not foresee comes up, log it as a deviation; do not widen the plan.

## What gets written

**Project instruction file (`CLAUDE.md`).** Under 200 lines. Start from the plugin's template
(`template/CLAUDE.md` in the plugin folder) for a new file; for an existing file propose diffs
only. It holds what Claude cannot find by reading the code:

- one line on what the project is and what "good" means (from the profile);
- the exact commands, including the one for a single test file;
- the hard rules, each in plain words with its reason;
- domain notes a newcomer would get wrong;
- the model routing table and the workflow line.

Rules that apply to one area of the code go in `.claude/rules/<area>.md` with a `paths:` entry,
so they load only when that area is touched. Point to documents by plain path; an `@` import
loads the whole file every session and saves nothing.

**Project settings (`.claude/settings.json`).** Write this before the plugin configuration.
Merge, never remove:

- deny rules for secrets at any depth: `Read(**/.env)`, `Read(**/.env.*)`, `Read(**/*.pem)`,
  `Read(**/*.key)`, `Read(**/secrets/**)`, and any credential file stage 1 found by name;
- the output caps and the deny rules for build output and lockfiles from
  `template/.claude/settings.json`, where they fit this stack, plus the stack's own build
  folders (`.next`, `target`, `out`);
- a confirmation rule for `git push` if the plan has one;
- `enabledPlugins` entries for the plugins the user approved in the plan, set to `true`, and
  `false` for account-wide plugins this project should not load. Turning a working plugin
  off changes what the user has today: it needs their approval by name like turning one on. Install a plugin that is
  not yet installed only if the plan names it; otherwise give the user the install command;
- nothing that sets the permission mode: `auto` is ignored in project settings and is the
  user's to set.

**Before switching the guard on.** Writing the plugin configuration turns on a guard that
blocks on its own errors, so prove first that it will not break how the project already
works. Write the configuration to a scratch folder, then feed the project's documented
commands (from its instruction files, rules, skills, package scripts and CI) through the
guard there, one JSON payload per command on standard input to `hooks/dw.py guard`. Do the
same thinking for each new deny rule: a Read deny rule also stops shell commands that read
the file, and a deny cannot be answered at a prompt. For each refusal of a legitimate
command, either the configuration fixes it (`allowPushTo`, `protectedRemotes`) or it is the
user's decision (`secretAllow`, which exempts one named secrets file such as an env file a
build step copies). If a legitimate command would still be refused, do not write the
configuration: put it in `<workflowDir>/setup/proposed/` with the refused commands and the
options, set `marker: held back` in `STATUS.md`, and say so in the report. A project with
its own working guard keeps it either way. If an existing skill reads full build or test
output, set `trim.enabled` to false.

**Plugin configuration (`.claude/dev-workflow.json`).** Write this after the settings file, and
add `protectedPaths` to it as the last step of the stage: once it lists the settings and
itself, the guard refuses further edits to them. Its presence turns the plugin's hooks on
here. Fill it from the profile: `profile`, `checks` (test, testOne, lint, typecheck, and any
other the project needs such as build; `finish` runs every non-empty one), `secretFiles`
(extra secret file patterns found in stage 1),
`protectedBranches`, `allowPushTo`, `protectedPaths`, `sensitivePaths`, `workflowDir`,
`handoffDir`, `designGate`, `departments` (the ones confirmed in round 8, `engineering` first),
and `models` only with the keys the user chose to change in round 7 (leave it out otherwise, so
the user's own defaults in `~/.claude/dev-workflow/defaults.json` apply). In a workspace, each repository's `checks` under `repos` are
written to run from the start folder. A project that already has its own task records keeps
them; point `handoffDir` at a new folder no other hook scans. A project rule that edits a
settings file without asking wins over listing that file in `protectedPaths`. For Standard and Strict put the workflow's own controls in `protectedPaths`
(`.claude/settings*.json`, `.claude/dev-workflow.json`, the CI workflow files), so an agent
cannot quietly loosen them; the user applies changes to those from a diff. The guard covers the
Edit and Write tools only, so this stops an accidental edit, not a determined one.

**Risk tiers (`<workflowDir>/risk.md`).** The three tiers from the profile, with examples from
this project, the rule "when unsure take the higher tier", and the rule "after a slip, move
that kind of change up one tier and log it".

**Design gate (`<workflowDir>/design-gate.md`), only when `designGate` is true.** The design
source of truth; the screen sizes and themes to capture; that every visual change records
screenshots as evidence; that a separate reviewer judges the screenshots against the source of
truth and reads the copy as a customer would; the accessibility check to run; who signs off.
Where the `design` plugin is installed, name its `design-critique`, `accessibility-review`
and `ux-copy` skills as the way those checks are done; they are read on demand, and the
plugin stays switched off.
The user is never the first person to look.

**State files.** `<workflowDir>/DECISIONS.md` (one dated line per decision and who made it) and
`<workflowDir>/lessons.md` (a title and these three lines, then nothing: "One line per mistake:
what happened and the rule that prevents it." "The same lesson twice becomes a rule in CLAUDE.md
or a guard setting." "Keep this file under 50 lines."). On an existing
project that already keeps lessons, point to that file instead of copying it.
Task state uses the plugin's handoff files; add nothing else unless the plan lists it.

## What does not get written

- No new hooks. The plugin's guard and trim hooks are already tested. If the reversibility
  table has a row they cannot cover, leave it marked "not enforced" and put it in the report
  as a request, or, if the user asked for a project hook in the plan, write it so that it
  blocks on its own errors (exit code 2), give it tests with a passing control case, and have
  the user read the diff before it is switched on.
- No changes to user-level files or other projects. Put those in the owner-only list.

## Proposed diffs

A proposal that moves or trims text is checked before it is offered: apply it to a copy, and
confirm that every removed line appears in its new home or is listed as dropped with the
reason. A patch that applies cleanly is not enough.

## If the plugin is not installed

Say so first. Then build only the parts that do not depend on it: the instruction file, the
settings with deny rules, the profile, the risk tiers, the design gate and the decisions log.
In the report, list every row of the reversibility table that relied on the plugin's guard as
"not enforced until the plugin is installed".

## Finish the stage

Decide with the profile which files are committed (team) and which stay personal
(`CLAUDE.local.md`, `.claude/settings.local.json`). In a workspace whose start folder is not a
repository nothing there can be committed: say so and rely on the backup folder. Commit only if the user's rules for this
project allow an agent to commit; otherwise leave the files for the user. In `STATUS.md` write the line `marker: written` or `marker: held back`, and record two lists, files created and files changed (with the backup path of each
changed file), then set it to `stage: 2 done`, `next_step: stage 3`.
