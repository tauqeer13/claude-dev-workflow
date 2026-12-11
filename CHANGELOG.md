# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow the plugin's
`plugin/.claude-plugin/plugin.json`.

## Unreleased

## 0.4.13 - 2026-12-11

### Added
- `/dev-workflow:slop`: runs the static linter from nutlope/hallmark (MIT) over a project's pages
  and components, reports AI-slop design findings, and fixes the safe ones after approval. It
  never redesigns a page.
- The design playbook runs that linter on every page or component a task builds or changes. The
  linter is copied once to `~/.claude/dev-workflow/hallmark`, not `~/.claude/skills`, so it adds
  nothing to context and never restyles a page unasked.

## 0.4.12 - 2026-12-10

### Added
- Setup looks for instructions written for older models (check-again lines, reasoning scripts,
  a reviewer on every step, forced helpers) and for secrets inside instruction files, and checks
  what a "duplicate" line settles before proposing to cut it.
- Refresh runs the bundled prompt audit on the plugin itself, and tests a prompt change before
  and after, at least three runs each, with a cost limit the user agrees to.
- AI playbook: repeated evaluation runs, ungraded cases are not failures, unattended agents are
  told which source wins, and limits are visible to the agent.

### Changed
- A `spike` records its start time, so its time limit can be checked.

## 0.4.11 - 2026-12-03

### Fixed
- The expert check no longer widens a task by itself: the `Goal` stays the outcome of what was
  asked, and anything beyond the request is asked of the user or listed under `Out of scope`.
  Chores and spikes skip the check.

## 0.4.10 - 2026-12-03

### Added
- The plan states the `Goal` as the outcome wanted afterwards, and runs an expert check: what
  the best practitioner would add, the raw evidence to start from, and the outside proof.
  What serves the goal becomes a criterion; the rest is offered under `Out of scope`.
- Performance work proposes a field-leading target when none is given; QA requires proof from
  something that runs, not a model's opinion.

## 0.4.9 - 2026-12-03

### Added
- The model for each kind of work (lookups, building by size, review, cross-check, advice,
  architecture) is configurable per project (`models` in `.claude/dev-workflow.json`) or for all
  projects (`~/.claude/dev-workflow/defaults.json`). The previous choices are the defaults.
  `dw.py models` shows what is in force.

## 0.4.8 - 2026-12-03

### Added
- Cost at list prices in `metrics.csv` (each reply priced by its model; `plugin/hooks/prices.json`),
  with the task each session worked on.
- `/dev-workflow:cost`: spend by project, task type and size, model, main session against
  subagents, and expected against actual per task.
- The plan writes `Expected cost:` from past tasks of the same type and size.
- Optional per-task budget (`budget.taskUSD`): you are told near the ceiling and asked past it;
  Claude never sees it.

## 0.4.7 - 2026-12-03

First public release.

### Added
- Install as a Claude Code plugin straight from GitHub; the engineering standards file is
  created on first use when the plugin is installed without `install.sh`.
- Full documentation: getting started, usage, configuration, departments, hooks, comparison.
- Contributor guide, code of conduct, security policy, issue and pull request templates, CI.
- The privacy check also rejects AI attribution lines.

## 0.4.6 - 2026-12-03

### Added
- `go` router skill: plain-language requests become a planned, test-first, reviewed and
  committed task, with handoff files so work survives `/clear`.
- Agents by model tier: `scout` (Haiku), `builder` (Sonnet, or Opus for standard and hard tasks),
  `reviewer` (Opus, with a Sonnet cross-check), `advisor` (Opus), `architect` (top model,
  architecture decisions only). All at medium effort.
- 16 department playbooks loaded on demand: engineering, qa, devops, api, database, frontend,
  mobile, performance, privacy, payments, i18n, docs, ai, design, product, security.
- Setup interview that writes CLAUDE.md, settings deny rules, risk tiers and a design gate, and
  proposes departments from the files it finds.
- Hooks: fail-closed guard (secrets, live secrets in edits, protected branches and paths, force
  push), test-output trimming, a `/clear` nudge, per-session metrics, a refresh reminder.
- Reviewer pre-report gate: every finding cites a line, names a concrete failure, and defends
  its severity; zero findings is a valid result.
- `refresh` (checks the setup against new Claude Code releases), `audit` (certification
  readiness), `release`, `spec`, `handoff`, `advise`.
- Paste-in `SETUP_PROMPT.md` for use without installing the plugin.
