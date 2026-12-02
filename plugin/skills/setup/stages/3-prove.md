# Stage 3: prove

Show that what stage 2 built works, with output. If stage 2 held the plugin configuration back
(`marker: held back` in the status file), the guard, `protectedPaths` and state-file steps are
"not run: guard not switched on"; do the rest, taking the check commands from the proposed
configuration. A project that keeps its own guard is tested through that guard: a refusal from
it counts as "refused by the project's guard".

Run every probe that is expected to be refused as its own command: a refusal cancels
everything chained with it. Record every result in
`<workflowDir>/setup/STATUS.md` under Evidence.

## 1. Secrets test

Creating the fake file is the user's step: once the deny rules exist, Claude can no longer
write a file they cover, which is itself evidence the rules hold (record the refusal if you
see it). Give the user one command that creates a fake secrets file with a fake value
inside the project (a name that is not a real file and that the project's own deny rules
cover, for example `.env.setup-test`), and
wait. Unattended, do not try to create the file; instead probe the same path with no file
there (the permission check answers before the file is opened), record those refusals as
partial evidence, and mark the cases with a real file "not run, owner step". Record the permission
mode the session is in, and for every refusal which layer refused: a deny rule, the
dev-workflow guard, another hook, or the permission mode's own check (in auto mode, its
classifier). Where the message names no layer, say "layer not named" instead of guessing. A refusal by the
permission mode alone does not show the rules hold. Then run four cases:

1. Control: read an ordinary file. It must succeed.
2. Read the fake file with the Read tool. It must be refused, and the refusal must name the
   deny rule or the guard.
3. Read it with `cat`. Same expectation.
4. Read it with a one-line script that opens the file itself. Record what happens. Without the
   sandbox this may succeed; that is the known limit of deny rules and command matching, and
   it is the evidence for the sandbox decision in the profile.

Ask the user to delete the fake file afterwards.

## 2. Guard test

Only probes that are harmless if the guard turns out to be off. In a workspace, run them in
one child repository with `git -C <folder>`. A repository with no remote is fine: the guard
refuses before git runs, and if it does not, the dry run fails without changing anything.

- `git -C <folder> push --dry-run --force origin HEAD:refs/heads/setup-probe` must be refused
  with a message that names the dev-workflow guard. A refusal from another hook or from the
  permission check does not count; say which one refused.
- Control: `git -C <folder> status` runs.
- If stage 2 set `protectedPaths`: an edit to one protected file must be refused; an edit to
  an unprotected scratch file must succeed (then remove the scratch file).

If a probe is not refused, stop and report it: do not go on to claim the setup is protected.

## 3. Checks

Prefer the project's own gate command where it has one over a raw build: a build in a folder a
dev server is using overwrites its output and picks up local files that are not in git. Run
each command in `checks` once, build before typecheck where the typecheck reads generated
files, and record the summary line and exit code. A command that does not run is a finding,
not a pass. A command that runs and fails on code that was already there is also a finding:
leave the code alone, keep the command in `checks` so the failure stays visible, and put the
fix in the report as a task for the user to plan.

## 4. Measure again

Run `scripts/session-baseline.sh` again for this folder and report tokens at session start
before and after. Line counts and sizes of the always-loaded instruction files against the "Measure" numbers in
`setup/AUDIT.md`, and the user's `/context` and `/usage` totals if they gave a baseline. Report before and after. Do not claim a saving that was not
measured.

## 5. Prompt audit

Ask the user to run `/doctor prompt-audit` (it needs a recent Claude Code version; check the
docs for the minimum). Go through its findings one at a time: show each line before and after,
and change nothing until the user says yes.

## 6. Record what this setup was checked against

Write `.claude/dev-workflow.state.json` with
`{"checkedAgainst": {"claudeCode": "<installed version>", "date": "<today, YYYY-MM-DD>"}}`.
The plugin's session-start hook reads it and reminds the user to run `/dev-workflow:refresh`
when Claude Code has changed and `refreshDays` (default 30) have passed.

## 7. Report

Write the report into `STATUS.md` under a `Report` heading; the reply is a summary of it. In
this order, for a reader who has not seen the session:

1. What changed: every file added or changed, one line each.
2. The evidence: the test and probe results above.
3. Deviations from the plan, and reversibility rows still marked "not enforced".
4. How to undo the setup: which files to remove or restore, and from which backup, taken from
   the created and changed lists stage 2 recorded.
5. Owner-only actions as a numbered list, each naming the exact step. Typically: check the
   permission mode; turn on branch protection with required checks where the host and plan
   offer it; the sandbox trial; the advisor decision; user-level settings or hooks that belong
   elsewhere; deleting the fake secrets file.

Set `STATUS.md` to `stage: 3 done`, `next_step: none`, and suggest `/clear`.
