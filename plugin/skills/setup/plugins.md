# Official plugins and bundled skills: what to use, and when

Read from Anthropic's official plugin marketplace (`claude-plugins-official`) as copied on this
machine on 2026-11-29; the copy may be behind. Check the current list with `/plugin` or
`claude plugin marketplace update claude-plugins-official` before recommending, and treat
anything not listed here as unreviewed. `/dev-workflow:refresh` updates this file.

## The cost rule

- The name and description of every skill and agent in an enabled plugin are in context on
  every turn. A plugin with 7 agents costs 7 descriptions in every session, used or not.
- Skills that only the user can type cost nothing until typed. Language-server plugins have no
  skills or agents. Hooks add nothing to context by themselves, but a hook that calls a model
  spends tokens each time it fires.
- Skill-only plugins (`engineering`, `design`, `frontend-design`) are installed once on the
  account and left switched off everywhere. The task commands read the one skill file a task
  needs, when it needs it (`tracks.md`, "loaded on demand"), so they cost nothing at session
  start. Do not enable them per project. A plugin that works through hooks, a language
  server or its own tool server cannot be loaded this way and has to be enabled where used.
- So: prefer what is bundled with Claude Code; enable a plugin in the project that needs it
  (`enabledPlugins` in that project's `.claude/settings.json`), not for the whole account;
  enable heavy plugins for the task and turn them off after; check the real cost with `/usage`,
  which breaks spend down by plugin.
- A plugin is someone else's code running with the user's access. Each one is approved by the
  user by name in the setup plan. Plugins under "From other vendors" are in the official
  directory but are not written by Anthropic.

## Bundled with Claude Code (nothing to install)

Use these before any plugin that does the same job.

| Command | Use it for |
|---|---|
| `/code-review` | Review of the current diff or a pull request by a fresh agent |
| `/simplify` | Cleanup of changed code: reuse, simplification, efficiency |
| `/security-review` | Security review of the current branch |
| `/verify`, `/run` | Build and run the app to see a change working |
| `/doctor`, `/doctor prompt-audit` | Setup check; instruction files written for older models |
| `/context`, `/usage` | What is loaded; what was spent and on what |
| `/fewer-permission-prompts` | An allow-list from the commands actually used |

## Recommend when the condition holds

| Plugin | Condition | What it adds | Context cost | Note |
|---|---|---|---|---|
| A language server: `typescript-lsp`, `pyright-lsp`, `gopls-lsp`, `rust-analyzer-lsp`, `ruby-lsp`, `php-lsp`, `swift-lsp`, `kotlin-lsp`, `jdtls-lsp`, `csharp-lsp`, `clangd-lsp`, `lua-lsp` | The project's main language has one | Go-to-definition, references and diagnostics instead of searching and reading files | No skills or agents | The language server itself must be installed on the machine |
| `frontend-design` | The design gate is on | A design skill for building user interfaces | None: installed, switched off, read on demand | Account |
| `hallmark` (nutlope, MIT, not a plugin) | The project has web pages or components | `sloplint`: a static check for the look of AI-generated UI (eyebrow labels, purple gradients, invented metrics, missing focus or reduced-motion, broken phone layout) | None: copied to `~/.claude/dev-workflow/hallmark`, never to `~/.claude/skills`, so its description is not loaded and it never restyles a page unasked | Account. Read the scripts before updating the copy; `PINNED.txt` records the commit. The `audit` pass reports only |
| `design` (Anthropic, knowledge-work plugins) | The design gate is on | `design-critique`, `accessibility-review`, `design-system`, `ux-copy`, `design-handoff`, plus two research skills | None: installed, switched off, read on demand | Account. The design gate's review uses the first four. Its connectors are not loaded while it is off |
| `engineering` (Anthropic, knowledge-work plugins) | Standard and Strict projects with a live system | `system-design`, `architecture` (decision records), `testing-strategy`, `debug`, `deploy-checklist`, `incident-response`, `tech-debt`, `documentation`, `standup`, `code-review` | None: installed, switched off, read on demand | Account. The task commands name the skill to use at each phase (see `tracks.md`). Its `code-review` overlaps this workflow's reviewer: the reviewer stays the gate |
| `session-report` | Always, at user level | A report of token use, cache efficiency, subagents and the most expensive prompts | 1 skill | The measuring tool for the baseline and after |
| `security-guidance` | Standard and Strict | Warnings on edits, a diff review when a turn ends, a commit reviewer | Hooks only | Its reviews call a model each time: measure with `/usage`, and leave it off for Lite |
| `claude-md-management` | The instruction files are large or old | Audits and maintains `CLAUDE.md` | 2 items | Overlaps `/doctor prompt-audit`; turn off after use |
| `claude-security` | Strict, for a periodic audit | A team of agents that hunts for and challenges vulnerabilities | 23 items, hooks | Heavy: enable for the audit, then turn off |
| `code-modernization` | A legacy codebase is being modernised | Assessment, mapping and a guided plan | 21 items, hooks | Heavy: enable for that work only |

## From other vendors, in the official directory

| Plugin | Condition | Note |
|---|---|---|
| `playwright` | The design gate is on and the project has no browser test tool | Gives the agent a browser for screenshots and checks |
| `context7` | The stack moves fast and the docs must be current | Looks up library documentation |
| `supabase`, `firebase`, `terraform`, `laravel-boost` | The project uses that service | Enable only in that project |
| `github`, `gitlab`, `linear`, `asana` | The command-line tool cannot do the job | Prefer the CLI (`gh`, `glab`): it costs less than a server's tool list |

## Leave off

| Plugin | Why |
|---|---|
| `code-review`, `code-simplifier` | The bundled `/code-review` and `/simplify` do this |
| `pr-review-toolkit`, `feature-dev`, `commit-commands` | They overlap this workflow's plan, build, review and finish, and add up to seven agents to every session |
| `hookify` | Writes hooks from a conversation; this workflow uses tested hooks |
| `ralph-loop` | Unbounded loops: high token use, against one task per session |
| `explanatory-output-style`, `learning-output-style` | Add output on every turn |
| `plugin-dev`, `skill-creator`, `mcp-server-dev`, `agent-sdk-dev` | Only when the project is itself a plugin, skill, MCP server or agent |
| `small-business` | 44 skills and 35 connectors for running a business (invoices, payroll, leads, marketing). Nothing in it builds software, and its 44 descriptions would load on every turn. Use it in a separate, non-code folder if wanted |

## Also check in the audit

Skills and plugins already enabled for the whole account load in every project. List them with
their item counts; anything not used by this project is proposed for per-project enabling, and
superseded versions of the same skill are proposed for turning off. These are user-level
changes: report them, the user makes them.
