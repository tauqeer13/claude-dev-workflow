# Contributing to claude-dev-workflow

Thank you for helping. This project is a Claude Code plugin that keeps sessions cheap and work
checked: a router skill, test-first builds, an independent review, safety hooks and on-demand
department playbooks. Contributions of every size are welcome: a bug report, a sharper checklist
line, a new department, a hook fix, or better docs.

By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## Before you start: licence of contributions

This project is **source-available, not OSI open source**: it is licensed under the
[PolyForm Noncommercial License 1.0.0](LICENSE.md), so anyone may use it for noncommercial
purposes, and the maintainer can offer commercial licences separately. Two things follow for
contributors, and we would rather say them up front:

1. **Sign off your commits** (`git commit -s`) to certify the
   [Developer Certificate of Origin](https://developercertificate.org/): you wrote the change
   or have the right to submit it.
2. **Inbound licence grant.** By submitting a contribution you license it under the project's
   licence and also grant the maintainer a perpetual, worldwide, non-exclusive, royalty-free
   right to use, modify and license your contribution under other terms, including commercial
   terms. You keep the copyright in your work.

If either is a problem for you, open an issue first and we can talk about it.

## Ways to help

- **Report a bug** with the issue form. Include the plugin and Claude Code versions and the hook
  output; remove secrets and private paths first.
- **Propose a department or a setup signal.** Departments are short playbooks loaded only when a
  task needs them, so a good one costs nothing in sessions that do not use it.
- **Improve a playbook** with a check you have seen catch a real problem.
- **Fix or extend a hook** (`plugin/hooks/dw.py`): guard, trim, nudge, metrics.
- **Improve the docs**, especially the README and the examples.

Security problems go through [SECURITY.md](SECURITY.md), never a public issue.

## Development setup

```bash
git clone https://github.com/tauqeer13/claude-dev-workflow.git
cd claude-dev-workflow
./install.sh                     # installs the plugin from this folder (edits are live)
python3 -m pip install pytest
python3 -m pytest -q tests       # or: python3 tests/test_dw.py
```

`install.sh` backs up `~/.claude` first. `./install.sh --uninstall` removes the plugin again.
Restart Claude Code to load a changed plugin version.

## Layout

| Path | What it is |
|---|---|
| `plugin/skills/` | Commands. Only `go` may be started by the model; the rest are typed or reached through `go`. |
| `plugin/agents/` | `scout`, `builder`, `reviewer`, `advisor`, `architect`, each with its model and effort. |
| `plugin/departments/` | `index.md`, `signals.md`, and one `playbook.md` per department. |
| `plugin/hooks/` | `dw.py` and `hooks.json`. Hooks act only in projects with `.claude/dev-workflow.json`. |
| `plugin/standards/` | Engineering standards installed to `~/.claude/dev-workflow/standards.md`. |
| `plugin/template/` | Files setup starts from in a new project. |
| `scripts/` | Setup prompt builder, project sync, privacy check, export, measurement. |
| `tests/` | Everything above is covered here; the tests encode the project's rules. |
| `docs/` | Design notes and decisions. |

## Rules the tests enforce

- Any change under `plugin/` bumps `version` in `plugin/.claude-plugin/plugin.json`, because
  `claude plugin update` keeps the cached copy while the version is unchanged.
- The descriptions loaded in every session stay within budget (about 1,200 tokens). Only `go`
  is model-invocable.
- A department playbook is at most 1.5 KB, has `Applies to:`, `Checklist:` and `Done when:`,
  has a line in `index.md` and a row in `signals.md`.
- The guard fails closed: if it errors, it blocks. Other hooks fail open.
- Agent models and effort follow the policy table in [docs/configuration.md](docs/configuration.md#models).
- `SETUP_PROMPT.md` is generated: run `python3 scripts/build_prompt.py` after changing a setup file.
- `scripts/check_public.py` finds no home paths, emails or AI attribution in tracked files.

## Adding a department

1. Create `plugin/departments/<name>/playbook.md` with `Applies to:` (and `Runs on:`), a 4 to 7
   item `Checklist:` and `Done when:`. Write checks that a reviewer can verify in a diff.
2. Add one line to `plugin/departments/index.md` and a row to `signals.md` naming the files that
   suggest a project needs it.
3. Make sure it does not contradict `plugin/standards/engineering.md`, `plan/tracks.md` or another
   playbook. Say which department owns an overlap.
4. Bump the plugin version, run the tests, add a CHANGELOG line.

Write everything in your own words. Do not paste text from other repositories.

## Writing style

Plain English, short sentences, one instruction per line. Say what to do, not what to avoid,
unless the risk is real. Keep every always-loaded text short: it is paid for in every session.

## Pull requests

- One change per pull request, on a branch, with tests.
- Fill in the checklist in the pull request template.
- Commit messages: a short summary line in the imperative, then the reason if it is not obvious.
- CI runs the tests on Linux and macOS. A maintainer reviews every pull request.
