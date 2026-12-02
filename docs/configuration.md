# Configuration

Everything is plain files you can read and edit. Setup writes them for you; this page is the
reference for changing them later.

| File | Scope | What it controls |
|---|---|---|
| `.claude/dev-workflow.json` | one project | Turns the hooks on, and holds the guard, checks, departments and workflow settings below |
| `.claude/settings.json` | one project | Claude Code permissions (deny rules for secrets), output caps, enabled plugins |
| `CLAUDE.md` | one project | Commands, hard rules, domain notes, the model table, the workflow line |
| `docs/workflow/` | one project | Profile, risk tiers, design gate, lessons, decisions, specs |
| `~/.claude/CLAUDE.md` | you | A short block of working rules between `dev-workflow` markers |
| `~/.claude/settings.json` | you | With `./install.sh` only: default model, effort, and the built-in advisor tool switched off (each set only if you had not set it) |
| `~/.claude/dev-workflow/standards.md` | you | The engineering standards every change is checked against |

## `.claude/dev-workflow.json`

Its presence switches the plugin's hooks on in that folder; deleting it switches them off. Every
key is optional. The defaults below are the template's.

```json
{
  "profile": "standard",
  "taskWorkflow": "dev-workflow",
  "departments": ["engineering"],
  "checks": { "test": "", "testOne": "", "lint": "", "typecheck": "" },
  "protectedBranches": ["main", "master"],
  "allowPushTo": [],
  "protectedPaths": [],
  "sensitivePaths": [],
  "secretFiles": [],
  "secretAllow": [],
  "repos": {},
  "workflowDir": "docs/workflow",
  "handoffDir": "docs/handoff",
  "designGate": false,
  "refreshDays": 30,
  "trim": { "enabled": true, "maxLines": 60 },
  "clearNudgeKB": 900,
  "metrics": true,
  "budget": { "taskUSD": 0, "noticeAt": 0.8 }
}
```

Not in the template, add when needed: `protectedRemotes` (see Guard below).

### Workflow

| Key | Default | Meaning |
|---|---|---|
| `profile` | `"standard"` | `lite`, `standard` or `strict`: how much protection setup builds (see [Getting started](getting-started.md#2-set-up-a-project)). |
| `taskWorkflow` | `"dev-workflow"` | `"project"` keeps a project's own task process (its own agents and records). The plugin then adds only the guard, profile, risk tiers, design gate, lessons and refresh. |
| `departments` | `["engineering"]` in the template; setup writes the ones you confirm | The [departments](departments.md) this project uses. The plan picks from this list for each task; if the key is missing it may pick any. |
| `checks` | empty | Commands the finish step runs: `test` (full suite), `testOne` (one file, used while iterating), `lint`, `typecheck`, and any other such as `build`. Empty ones are skipped. |
| `workflowDir` | `"docs/workflow"` | Where the profile, risk tiers, lessons, decisions and specs live. |
| `handoffDir` | `"docs/handoff"` | One file per task: the state that survives `/clear`. |
| `designGate` | `false` | When true, a visual change needs the screenshots and design review named in `<workflowDir>/design-gate.md` before it finishes. |
| `sensitivePaths` | `[]` | Globs for authentication, payments, personal data, migrations and deployment. A change there gets the security review and a cross-check reviewer. |

### Guard

| Key | Default | Meaning |
|---|---|---|
| `protectedBranches` | `["main", "master"]` | Pushing to these is blocked. |
| `allowPushTo` | `[]` | Protected branches that may be pushed anyway (for a solo project that pushes straight to `main`). |
| `protectedRemotes` | all | If set, branch rules apply only to pushes to these remotes, so your own fork stays free. |
| `protectedPaths` | `[]` | Globs the Edit and Write tools may not change, for example the settings files themselves. Claude shows you a diff to apply instead. |
| `secretFiles` | `[]` | Extra file patterns treated as secrets, on top of `.env*`, keys, certificates and credential files. |
| `secretAllow` | `[]` | File patterns exempted from the secrets rule, for one file you have decided Claude may read (for example `.env.test`). |
| `repos` | `{}` | For a workspace folder holding several repositories: per-repository settings keyed by folder, each with `protectedBranches`, `allowPushTo`, `protectedRemotes`, `checks`, and `readOnly: true` to block every change there. |

Always blocked, with no setting: `--no-verify`, force push, and edits that contain what looks
like a live secret.

### Hooks and measurement

| Key | Default | Meaning |
|---|---|---|
| `trim.enabled` | `true` | Shorten long output of test, lint and build commands (failure lines are always kept). |
| `trim.maxLines` | `60` | Output longer than this becomes the failure-looking lines plus the last 15. The full output is saved under `$TMPDIR/dev-workflow-output/`. |
| `clearNudgeKB` | `900` | Transcript size at which you are reminded to hand off and `/clear`. |
| `refreshDays` | `30` | Days between refresh reminders after Claude Code changes. |
| `metrics` | `true` | Write one row of numbers per session to `~/.claude/dev-workflow/metrics.csv`, with its list-price cost and task. |
| `budget.taskUSD` | `0` (off) | A dollar ceiling per task, at list prices. You are told at `noticeAt` and asked at the ceiling, then after each further 10%. Claude never sees it. |
| `budget.noticeAt` | `0.8` | The share of the ceiling at which you get the notice. |

## Models

Every kind of work has a default model, and you can change any of them. The defaults:

| Work | Agent | Key | Default |
|---|---|---|---|
| Searches, lookups, log summaries | `scout` | `scout` | Haiku |
| Building a `straightforward` task | `builder` | `build.straightforward` | Sonnet |
| Building a `standard` task | `builder` | `build.standard` | Opus |
| Building a `hard` task | `builder` | `build.hard` | Opus |
| Review, which gives the verdict | `reviewer` | `review` | Opus |
| Cross-check beside it on standard, hard, data and sensitive tasks | a second `reviewer` | `crossCheck` | Sonnet (`off` to skip) |
| Hard bugs, plan review, trade-offs in one module | `advisor` | `advisor` | Opus |
| Architecture decisions only | `architect` | `architect` | Fable |
| Orchestration, planning, chores | main session | your `/model` or `model` setting | Sonnet with `install.sh` |

Change them for one project in `.claude/dev-workflow.json`, or for all your projects in
`~/.claude/dev-workflow/defaults.json`; the project wins where both set a key. Give only the keys
you change. `build` takes one model for every size, or one per size. Models are `haiku`,
`sonnet`, `opus` or `fable`.

```json
{
  "models": {
    "build": { "straightforward": "sonnet", "standard": "sonnet", "hard": "opus" },
    "crossCheck": "off"
  }
}
```

To see what is in force for a project, and any setting that was ignored:

```bash
python3 <plugin folder>/hooks/dw.py models --project .
```

Each step that starts an agent reads this and passes the model, so a change applies from the
next task without a restart. A key or model name it does not know is reported and ignored, and
the default stays. Every model runs at medium effort. Cheaper models lower the cost and, for
review in particular, how much is caught: `/dev-workflow:cost` shows the effect on your own work.

## Working rules

`global/CLAUDE.lean.md` is the block installed into `~/.claude/CLAUDE.md`: one task per session,
read ranges instead of whole files, run one test file while iterating, stop after two failed
fixes. Edit it in your clone and run `./install.sh` again.

## Engineering standards

`plugin/standards/engineering.md` (installed to `~/.claude/dev-workflow/standards.md`) holds the
security, AI-safety, audit, quality, accessibility and supply-chain rules. A table at its top
says which sections a change must read, so a docs change reads none and an auth change reads
the security sections. Replace it with your organisation's own standards if you have them.

## Departments

Add or change a playbook in `plugin/departments/`. See [Departments](departments.md) and
[CONTRIBUTING](../CONTRIBUTING.md#adding-a-department).
