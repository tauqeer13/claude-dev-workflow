# Project types: what each one changes in the setup

Detect the type from the repository; ask only to confirm. A project can be more than one (a web
app with an API and a mobile client): apply each. Anything not listed here is set up from the
interview answers alone.

| Type | Signs | How "it works" is shown | How it ships | Setup adds |
|---|---|---|---|---|
| Web app or site | A front-end framework, pages or routes, styles | Screenshots at desktop and phone width in each theme; end-to-end tests; accessibility check | Deploy to a host | Design gate; a browser tool if the project has none; build and bundle-size check if the project has a budget |
| API or service | Route handlers, a server entry point, an API description file | Contract or integration tests against a running instance; the API description stays in step with the code | Deploy | Checks for the API description; `data` track rules if it owns a database; sensitive paths for authentication and payments |
| Library or package | A package manifest with an entry point, no app | Unit tests; a build; examples that run | Publish to a registry | Versioning and changelog convention; a check that the public interface did not change by accident; publishing is the user's action |
| Command-line tool | A binary or script entry point, argument parsing | Tests that run the tool and compare output and exit code | Publish or a release download | As library; the help text counts as an interface |
| Mobile app | iOS, Android or cross-platform project files | Simulator or emulator screenshots; unit and interface tests | A store build | Design gate with device sizes; store submission is the user's action; signing files added to the secrets deny rules |
| Data or machine-learning | Notebooks, pipelines, model or dataset folders | Reproducible runs with fixed seeds; data checks; a metric compared with a recorded baseline | A model or dataset version, or a scheduled job | Large data and model files denied to the Read tool; cost of a run asked before it starts; no production data in tests |
| Infrastructure | Terraform, Kubernetes, CI or cloud configuration | A plan or dry run read before any apply; a linter | Apply to an environment | Every apply against a live environment is the user's action; the sandbox trial; state and credential files denied |
| Workspace of several repositories | The start folder is not a repository, or holds more than one `.git` below it | Per repository | Per repository | See "A workspace folder" below |
| Browser extension, desktop app, game, embedded | Their own manifests and build tools | A build that loads or runs, plus the platform's own test tool | A store or a signed build | Confirm the verify and ship steps in the interview; signing files in the deny rules |

## A workspace folder

The folder Claude Code is started in holds the instruction file and the `.claude` folder, and
the repositories (a front-end, a back-end, others) sit inside it. The start folder itself is
often not a repository. Set it up as one workspace, not as several projects:

- **One setup at the top.** `CLAUDE.md`, `.claude/settings.json`, `.claude/dev-workflow.json` and
  the workflow folder live in the start folder. The plugin's hooks find the configuration by
  walking up, so a session started inside a child repository is covered too.
- **Top instruction file: boundaries only.** Which repository is which, which may be changed
  and how (freely, by pull request only, read-only), which is the source of truth for a shared
  interface, and the order for a change that spans two (the provider first, kept compatible,
  then the consumer). Each repository keeps its own `CLAUDE.md` for its own rules; it loads
  when files there are touched.
- **`repos` in the plugin configuration.** One entry per child repository, keyed by its
  folder: `checks` (its own test, testOne, lint and typecheck commands, written to run from
  the start folder), `protectedBranches` and `allowPushTo` where they differ from the
  workspace default, and `readOnly: true` for a repository agents must not change. The guard
  checks the branch of the repository a git command acts on, through `git -C <folder>` or a
  `cd` earlier in the same command.
- **Per repository, detect and record:** default branch, host and account, signing and commit
  rules, CI, and whether Claude files are committed there. They often differ between the
  repositories of one workspace.
- **Deny rules use `**/`** so they hold in every repository, not only the start folder.
- **Files in the start folder are not under version control.** Say so in the interview and
  offer the choices: make the start folder a small repository of its own that ignores the
  child repositories, or keep dated backups before each change. Do not put workspace files
  into a child repository without the user's decision.
- **Git commands name their repository** (`git -C <folder> ...`), and a task that touches two
  repositories gets one handoff file, with `Files` listed per repository and one commit per
  repository.

## What every type gets

- The exact commands for one test, the full checks and running the project, found in the
  repository and run once to prove they work.
- `sensitivePaths` in the plugin configuration: the folders for authentication, payments,
  personal data, migrations and deployment, so a change there gets a security review.
- A delivery section in the profile: how it ships, who does the live step, the smoke check
  after it, and the rollback.
