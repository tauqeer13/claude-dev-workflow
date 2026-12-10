# Stage 1: discover

Change nothing in this stage except the files it writes under `<workflowDir>/setup/`, the
project profile and the decisions log.

## 1. Detect

Read the project before asking anything. Record each fact with its source.

- Version control, host, default branch, whether the default branch is protected (ask the host
  only with a read-only command; with no remote or no host, record "not queryable"), CI and
  what it runs. For each repository, how work reaches the default branch in its history:
  direct pushes, or pull requests; and which remote is the shared one and which is a fork.
- Operating system and shell. Layout: single repository, monorepo, or a workspace folder
  that holds several repositories and may not be a repository itself (check the start folder
  and one level down for `.git`). In a workspace, detect everything in this list per
  repository.
- Languages, package manager, and the exact commands for one test file, the full tests, lint,
  typecheck, build and running the app. Run a check once to prove it works only if it is
  local and safe: a command that calls a live service, needs a running stack, or stops at a
  prompt is recorded as "not run" with the reason, and is left empty in the configuration.
- Hosting and deployment files, environments, and services with real side effects (payments,
  email, messaging, production databases), by the names of their configuration files only.
- Whether there is a user interface, and any design source already present (tokens, design
  documents, a component library, reference screens).
- The existing Claude setup: instruction files at every level including the user-level one,
  path-scoped rules, settings (structure only), agents, skills and commands, hooks, plugins,
  MCP servers, permission mode, any use of bypass-permissions mode, sandbox setting, and any
  task, status or handoff files. For anything not written in this project, note where it came
  from. Note hooks of the `prompt` or `agent` type: they are decided by a model and do not
  count as enforcement.
- The project type or types, from `project-types.md` beside SKILL.md, and the folders
  that hold authentication, payments, personal data, migrations and deployment code.
- The departments the project needs, from `departments/signals.md` in the
  plugin folder: each proposed department with the file that triggered it.
- Files tracked in git whose names look like secrets (`*.env*`, keys, backups of them): list
  them by name for the user, unopened.
- An existing folder for workflow or planning documents. Note it in the profile, with what
  reads it (a hook, a command), but keep this setup's files in `docs/workflow` so they are
  found again and do not collide with it.

## 2. Measure

- `claude --version`, the model, effort level and advisor in use.
- The line count and size in bytes of every instruction file that loads in each session, and
  the size of any text a session-start hook adds.
- The tokens a fresh session carries before any work: run the plugin's
  `scripts/session-baseline.sh <this folder> <an empty folder>` (one small request each) and
  record both numbers. The empty folder is the floor; the difference is what this project and
  the account add to every session. This needs no one at the keyboard.
- What is loaded that the project does not use: run `claude plugin list` here and note every
  plugin shown as enabled or loaded, including the `@synced` ones (plugins and skills added to
  the user's claude.ai account load into every session unless `syncClaudeAiSkills` and
  `syncClaudeAiPlugins` are false, or the entry is set false in `enabledPlugins`). A plugin
  with its own tool server (Vercel, Supabase and similar) adds the most; propose switching it
  off here unless the project's daily work calls its tools.
- Ask the user to run `/context` and `/usage` and paste the totals. These are interactive; if
  the user skips them, log "baseline not measured" and go on.

## 3. Audit what exists

List problems, each with evidence and a proposed fix:

- files that contradict each other, and facts that the code shows are out of date;
- references to agents, commands or files that do not exist;
- rules that are only sentences but must hold without exception (these become a deny rule, a
  guard setting, or an owner-only action);
- emphatic wording (capitals, "IMPORTANT", repeated exclamation marks) and lines that nag the
  model to keep going;
- lines written for older models, which now add cost without better results: "double-check your
  work" with no named check, "think step by step" or "show your reasoning", a reviewer on every
  step instead of one on the finished work, and work that must always go to a helper agent.
  Keep named checks, security reviews and approvals for what cannot be undone;
- a key, token or password inside an instruction file, skill or agent (report the file and line,
  never the value; the user rotates it);
- before proposing to cut a line as a duplicate, check whether it alone says which source wins or
  what to do when nobody can answer. If so, keep that part, with its reason;
- an instruction file over 200 lines or about 12 KB, or content Claude would find by reading
  the code;
- user-level hooks or settings that belong to another project (report only);
- plugins, skills and MCP servers enabled for the whole account that this project does not
  use, with the number of skills and agents each one adds to every session, and superseded
  versions of the same skill (report only: these are user-level).

## 4. Interview

This is the one place the command stops to ask. Rules:

- Detect first, ask second. Where step 1 found the answer, show it as the recommended option
  and ask only for confirmation.
- Ask in rounds of at most four questions through the question prompt, recommended option
  first with its reason. Let later rounds depend on earlier answers, and ask a follow-up when
  an answer is unclear. Skip a round whose condition is not met.
- Save answers to `<workflowDir>/PROJECT_PROFILE.md` after each round. Later steps read the
  profile, not the chat. On a re-run ask only what is unanswered or what the project shows has
  changed.

| Round | Ask only if | Find out | It decides |
|---|---|---|---|
| 1 Product | always | What it is and who uses it. Prototype, internal tool or live product. In one sentence, what "good" means here. | The profile; the opening of the instruction file |
| 2 Stakes | always | What a mistake could cost: money, personal data, customers, legal. Which systems are live. What must not happen without the user. What should happen without asking. | The reversibility table; deny rules and guard settings; permission mode; the sandbox decision |
| 3 People | always | Solo or team. Who may merge. Whether the Claude files are committed for the team or kept personal. Folders or repositories that are read-only. | Risk tiers; branch protection; protected paths; shared or local settings |
| 4 Delivery | a deploy path or live service exists | How a deploy happens and who triggers it. Which services act on the real world. Where secrets are kept (the place, never the values). | Blocked commands; test-mode rules; the owner-only list |
| 5 Look and feel | there is a user interface | The design source of truth. The quality bar, with a product they admire as reference. Screen sizes and themes. Accessibility target. Who signs off on looks. | The design gate |
| 6 Quality | always | Confirm the detected test, lint and typecheck commands. What "done" means for a normal task. Performance or size budgets. | Checks in the project config; the finish gate |
| 7 Budget and autonomy | always | Limits on tokens or cost (`budget.taskUSD`). The main model, and whether a stronger advisor model is on (a cost decision). Whether to keep the default model for each kind of work (recommended) or change some (`models`). How long a session may run unattended. | Model routing; agent limits; reviewers per tier |
| 8 Departments | always; its own final round, one multi-select question | Confirm the departments the signals proposed (recommended: exactly those), adding or dropping one. | `departments` in the project config; which playbooks tasks use |

## 5. Derive

From the profile, work out and write into the profile file:

- **Profile.** *Lite* (solo, prototype, nothing live): instruction file, deny rules, the
  plugin's guard, one reviewer, handoff files. *Standard* (a live product or a team): adds
  risk tiers, protected paths, a confirmation before `git push`, and the design gate where
  there is a user interface. *Strict* (money, personal data, legal exposure): adds branch
  protection on the host, a sandbox trial, a person approving every merge, and a security
  review of changes to authentication, payments or personal data. When in doubt take the
  stricter one. Where a profile item is not available (branch protection needs a paid plan)
  or the user has already ruled otherwise in the project's records, record it as
  "unavailable" or "owner ruling" with what stands in for it; the user's ruling wins.
- **Reversibility table.** For each kind of action an agent may take here, one question: "if
  this goes wrong once, can it be taken back?" If yes, it runs without asking. If no, name the
  mechanism that stops it: a deny rule, a guard setting (`protectedBranches`,
  `protectedPaths`), the permission prompt, or "owner only". A row with no mechanism is marked
  "not enforced" so the user knows to watch it. This table is a convention of this workflow,
  not a Claude Code feature.
- **Risk tiers.** Which kinds of change an agent may merge alone, which need one person, and
  which need two. Until stage 3 has shown the protections work, every merge needs one person.
  Size the top tier to the team: a solo owner cannot supply two reviewers, so use a waiting
  period or an outside reviewer instead.
- **Permission mode.** Recommend one from the stakes; the user sets it, because an agent does
  not change its own permission mode. With auto mode, recommend a confirmation rule for
  `git push` unless the user waives it: auto mode can push to the default branch. Write such
  rules in both forms, `Bash(git push *)` and `Bash(git -C * push *)`, because the first does
  not match the second. In a workspace, the settings file at the top applies only to
  sessions started there; the plugin's guard finds its configuration from any folder below.
- **Push rules.** `protectedBranches` are refused by the guard; `allowPushTo` lists the
  protected branches that may be pushed anyway (it has no effect on other branches). Follow
  each repository's history so today's habits keep working: where the owner pushes straight
  to `main`, put `main` in `allowPushTo` and rely on the confirmation rule; where work goes
  through pull requests, protect the branch. Where a repository has a shared remote and a
  personal fork, set `protectedRemotes` to the shared one. Offer the stricter rule as a
  proposal, not as the default.
- **Sandbox.** Recommend a trial for Strict, and state that it runs on macOS, Linux and WSL2
  only and does not cover the file tools, hooks or MCP servers.
- **Design gate** (only with a user interface). The source of truth, the screen sizes and
  themes to capture, the accessibility check, and who signs off.
- **Model routing.** The documented default model at medium effort for the main session; the
  cheapest model (Haiku) for lookups; Sonnet for building tasks the plan sizes as
  straightforward; Opus for standard and hard builds, every review and advice (the advisor),
  with a Sonnet second review beside it for standard, hard, data and sensitive tasks;
  Fable (the architect) for architecture decisions only; effort medium on every model.
  The size is set per task by `/dev-workflow:plan`, not fixed per project.
  The built-in advisor tool off (no `advisorModel`) unless the owner asks for it.
- **Plugins and bundled commands.** Read `plugins.md` beside SKILL.md. From what was
  detected and the profile, list which bundled commands this project will use, which official
  plugins to enable for this project and why, and which already-enabled ones to turn off
  here. Each plugin to enable goes in the plan by name for the user's approval, with its item
  count. Recommend nothing that is not in the current marketplace list.
- **Project type.** Apply the row or rows of `project-types.md`: how work is shown to be
  correct, how the project ships, and what the setup adds. Write `sensitivePaths` and the
  delivery section (how it ships, who does the live step, the smoke check, the rollback).
- **Task workflow.** If the project already has its own working way of doing tasks (its own
  agents, per-task records, gates), keep it: set `taskWorkflow` to `project` in the plugin
  configuration, so plain requests follow the project's workflow and this plugin adds only
  the guard, profile, risk tiers, design gate, lessons and refresh. Otherwise leave it as
  `dev-workflow`.
- **Task records.** A definition of done with recorded check output is required for tasks
  above the lowest tier or longer than one sitting, not for a typo.

## 6. Plan and approval

Write two files under `<workflowDir>/setup/`:

- `AUDIT.md`: what exists, the measurements, each problem with evidence and fix.
- `PLAN.md`: the profile, the reversibility table, the risk tiers, every file to add or change
  with one check each, what will be removed and why, and the owner-only actions. The file
  list starts from everything stage 2's "What gets written" names for this profile (read
  that section of `2-build.md` now), so the two never disagree; a check the user must run
  (`/permissions`) is listed as an owner step, not as a task check. State in the plan that
  writing `.claude/dev-workflow.json` switches on the plugin's guard, output trimming and
  session reminders for every later session in this folder, and how to switch them off
  (delete that file).

Show the user the profile, the reversibility table and the file list, and ask once: "Approve
the setup plan?" On approval write `STATUS.md` with `stage: 1 done`, `next_step: stage 2`, and
the plan's file list as unchecked tasks.
