# Getting started

This guide takes you from nothing to your first finished task.

## Requirements

- [Claude Code](https://code.claude.com/docs/en/setup) installed and signed in.
- `python3` (3.10 or newer) and `git` on your `PATH`. The hooks are plain Python with no
  third-party packages.
- macOS, Linux or WSL2. Native Windows is untested.

## 1. Install

**As a plugin (recommended).** Inside Claude Code 2.1.275 or later:

```text
/plugin install dev-workflow --marketplace tauqeer13/claude-dev-workflow
```

Or from a terminal, on any recent version:

```bash
claude plugin marketplace add tauqeer13/claude-dev-workflow
claude plugin install dev-workflow@claude-dev-workflow
```

Check your version with `claude --version`, then restart Claude Code. The first session creates
`~/.claude/dev-workflow/standards.md` (the engineering standards the plan reads). A plugin
install never replaces it once it exists, so you can edit it. `install.sh` does replace it with
the repository's copy, after saving yours in its backup folder.

**Full install from a clone.** Adds a short block of working rules and sensible defaults, and
lets you update several projects at once:

```bash
git clone https://github.com/tauqeer13/claude-dev-workflow.git
cd claude-dev-workflow
./install.sh
```

What `install.sh` does, in order:

1. Backs up `~/.claude/settings.json` and `~/.claude/CLAUDE.md` to
   `~/claude-config-backup-<time>-dev-workflow/`.
2. In `~/.claude/settings.json`, sets `model: sonnet`, `effortLevel: medium` and
   `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`, **only where you have not set them already**.
3. Adds a short block of working rules to `~/.claude/CLAUDE.md` between
   `<!-- dev-workflow:` markers. The rest of the file is untouched.
4. Copies the engineering standards to `~/.claude/dev-workflow/standards.md`.
5. Adds the clone as a plugin marketplace and installs the `dev-workflow` plugin at user
   scope, so a `git pull` there is the update.

To remove it: `./install.sh --uninstall` (removes the plugin, the marketplace and the rules
block; your other settings stay, and the backup is there if you want them back). For a plugin
install: `claude plugin uninstall dev-workflow@claude-dev-workflow`.

## 2. Set up a project

Open Claude Code at the root of a project and type:

```text
/dev-workflow:setup
```

Setup runs in three stages. It saves its progress in `docs/workflow/setup/STATUS.md`, so you can
`/clear` between stages and run the same command again to continue.

1. **Discover.** It reads the project first: stack, test and lint commands, CI, deploy files, a
   user interface, existing Claude files. Then it asks a few short rounds of questions, each with
   a recommended answer: what the product is, what a mistake could cost, who works on it, how it
   ships, how it should look, what "done" means, your budget, and which departments the project
   needs. It writes a profile, an audit and a plan, and asks you to approve once.
2. **Build.** It writes project files only: `CLAUDE.md`, `.claude/settings.json` deny rules,
   `.claude/dev-workflow.json` (which switches the hooks on), risk tiers and, for a project with
   a user interface, a design gate. Existing files are changed by diff.
3. **Prove.** It tests the protections with a fake secret and harmless probes, runs your checks,
   measures the session again and reports what is left for you to do.

Setup picks one of three profiles from your answers:

| Profile | For | Adds |
|---|---|---|
| Lite | solo work, prototypes, nothing live | instruction file, deny rules, guard, one reviewer, handoff files |
| Standard | a live product or a team | risk tiers, protected paths, a confirmation before `git push`, the design gate |
| Strict | money, personal data, legal exposure | branch protection, a sandbox trial, a person approving every merge, security review of sensitive paths |

No plugin on that machine? Paste [`SETUP_PROMPT.md`](../SETUP_PROMPT.md) into a new session
instead: it is the same setup as one self-contained prompt.

## 3. Your first task

Just ask, in plain words:

```text
Add a "remember me" option to the login form.
```

The `go` skill answers in one line with how it understood the request, for example
*"feature, standard: plan, build on Opus, review"*, and then carries it through:

1. **Plan.** Type, size, departments and a handoff file in `docs/handoff/<slug>.md` with
   acceptance criteria, the files it may touch, and the tests it will write first.
2. **Build.** A builder agent writes failing tests, then the smallest change that passes,
   then runs your full checks.
3. **Review.** A separate reviewer that did not write the code checks the diff against the
   criteria. Standard and hard tasks get a second reviewer on another model.
4. **Finish.** Checks run once more, the handoff file records the evidence, and the change is
   committed on a task branch.

It stops only for decisions that are yours: cost, credentials, something that cannot be undone,
or a review that fails twice. When it is done, type `/clear` before the next task: the handoff
file keeps the state, so nothing is lost.

## 4. Keep it current

- Plugin install: `claude plugin marketplace update claude-dev-workflow`, then
  `claude plugin update dev-workflow@claude-dev-workflow`. Clone install: `git pull && ./install.sh`.
- `/dev-workflow:refresh` checks a project's setup against new Claude Code releases and
  proposes changes as diffs. A reminder appears at session start when it is due.
- Several projects, with a clone install? `./apply.sh <dir>` registers a project (its path is
  added to `~/.claude/dev-workflow/projects.txt`). Afterwards `./apply.sh` runs the tests,
  reinstalls the plugin and brings every registered project up to date, backing up each
  project's `CLAUDE.md` and settings first; `./apply.sh --check` only reports.

Next: [Usage](usage.md) · [Configuration](configuration.md) · [Departments](departments.md)
