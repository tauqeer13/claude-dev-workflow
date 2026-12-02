# Troubleshooting

## The plugin does not show up

- Run `claude plugin list` and look for `dev-workflow@claude-dev-workflow`.
- Restart Claude Code after installing or updating; plugins load at startup.
- On Claude Code before 2.1.275, use the two-step install
  (`claude plugin marketplace add ...`, then `claude plugin install ...`).
- Commands are namespaced: type `/dev-workflow:setup`, not `/setup`.

## The hooks do nothing

They act only in a folder that has `.claude/dev-workflow.json` (or a parent folder that has
one). Run `/dev-workflow:setup`, or check that the file exists. They also need `python3` on
your `PATH`: run `python3 --version`.

## The guard blocked something I need

The message says which rule fired. Options, from safest:

1. Let Claude do it another way (for a secret, it reads the `.example` file or asks you).
2. Do that one step yourself: in Claude Code, type the command with `!` in front (for example
   `! git push origin main`); it runs in your terminal session, outside the hooks' checks on
   Claude's own tool calls, and Claude sees the result.
3. Change the rule in `.claude/dev-workflow.json`:
   - pushing straight to a protected branch: add it to `allowPushTo`;
   - one file that looks like a secret but is not: add it to `secretAllow`;
   - a protected path you want edited: remove it from `protectedPaths`.

`--no-verify` and force pushes have no switch on purpose.

## "hook error" and every tool call is blocked

The guard blocks when it fails, so a broken guard cannot let things through. The usual cause is
`python3` missing from the `PATH` Claude Code runs with: check `python3 --version`. Move
`.claude/dev-workflow.json` aside to switch the hooks off while you investigate.

## My settings in `.claude/dev-workflow.json` seem ignored

If the file is not valid JSON, the hooks quietly use the defaults (protected branches `main`
and `master`, no `allowPushTo`, the standard secret patterns). Check it with
`python3 -m json.tool .claude/dev-workflow.json`.

## Test output looks cut short

That is the trim hook. The full output is saved under `$TMPDIR/dev-workflow-output/`, and the
failure lines are always kept. Turn it off with `"trim": {"enabled": false}`, or raise
`trim.maxLines`.

## A task stopped and asked me something

It stops only for decisions that are yours: something that costs money, needs credentials or
cannot be undone, a request it cannot settle from the code, a risk tier that needs a person, a
fix that failed twice and was not resolved by advice, a second failed review, or a guard or
deny rule refusing a step (it reports that instead of working around it). Answer, and it continues from the handoff file.

## Sessions get slow or expensive

When the transcript grows past `clearNudgeKB`, you are reminded to `/clear`. The handoff file
keeps the task state, so clearing loses nothing. `~/.claude/dev-workflow/metrics.csv` shows the
tokens of each session if you want to see where they went.

## Windows

Native Windows is untested. Use WSL2.

Still stuck? Open an issue with the plugin and Claude Code versions and the hook output.
