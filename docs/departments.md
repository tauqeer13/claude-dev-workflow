# Departments

A department is a short playbook (at most 1.5 KB) for one kind of work: when it applies, a
checklist, and a definition of done. The plan picks the departments a task needs and records
them in the task's handoff file; the builder and the reviewer read only those playbooks.

**Why playbooks and not more agents?** An agent's description is loaded into every session, and
two agents on the same model with the same tools differ only by their prompt. A playbook is that
prompt, read only when a task needs it. Sixteen departments cost nothing in a session that uses
none of them; only the one-line index is read when a task is planned.

## The departments

| Department | Covers | Setup proposes it when it finds |
|---|---|---|
| [engineering](../plugin/departments/engineering/playbook.md) | build, fix, refactor, migrate, dependency or data changes to code. | any source code; always proposed |
| [qa](../plugin/departments/qa/playbook.md) | test plans, new or changed tests, end-to-end, regression, flaky tests; with engineering when a change needs more than unit tests. | a test runner config or test folder with more than a handful of tests; `playwright.config.*`, `cypress.config.*`, `cypress/`, `e2e/`; a flaky-test or coverage setup in CI |
| [devops](../plugin/departments/devops/playbook.md) | CI, deploy and build config, containers, infrastructure code, releases, incidents, cost. | `Dockerfile`, `docker-compose.*`, `.github/workflows/`, `.gitlab-ci.yml`, `vercel.json`, `fly.toml`, `netlify.toml`, `*.tf`, `k8s/`, `helm/` |
| [api](../plugin/departments/api/playbook.md) | HTTP, RPC, GraphQL or event interfaces, service boundaries, contracts and versioning. | `openapi.*`, `swagger.*`, `*.proto`, `schema.graphql`, a `routes/`, `api/` or `handlers/` folder, a server framework dependency |
| [database](../plugin/departments/database/playbook.md) | schema changes, migrations, queries and indexes, backfills, row access rules. | `migrations/`, `prisma/schema.prisma`, `alembic/`, `*.sql`, an ORM or database driver dependency |
| [frontend](../plugin/departments/frontend/playbook.md) | web UI code: components, state, routing, styling, client data fetching. | a web framework dependency (React, Vue, Svelte, Angular, Next, Nuxt), `index.html`, `src/components/` |
| [mobile](../plugin/departments/mobile/playbook.md) | iOS, Android and cross-platform apps, their builds and store releases. | `ios/`, `android/`, `*.xcodeproj`, `pubspec.yaml`, `app.json` with Expo, `AndroidManifest.xml` |
| [performance](../plugin/departments/performance/playbook.md) | slowness, budgets, latency or load targets, memory growth. | a stated latency, load or page-speed target; `lighthouserc.*`, `k6`/`locust` scripts, benchmark folders |
| [privacy](../plugin/departments/privacy/playbook.md) | collecting, storing, sharing, logging or deleting personal data; consent and retention. | user accounts, profile or analytics code, consent banners, data export or deletion features |
| [payments](../plugin/departments/payments/playbook.md) | checkout, subscriptions, refunds, payouts, provider webhooks, anything that moves money. | a payment provider SDK (Stripe, Paddle, Braintree, Adyen) or webhook handler, `billing/`, `checkout/` |
| [i18n](../plugin/departments/i18n/playbook.md) | translations, locale formats, plurals, right-to-left, adding a language. | `locales/`, `i18n/`, `*.po`, `*.xliff`, `messages/*.json`, a translation library dependency |
| [docs](../plugin/departments/docs/playbook.md) | READMEs, guides, API reference, architecture notes, changelogs, help text. | a `docs/` site config (`mkdocs.yml`, `docusaurus.config.*`), a public API or package others install |
| [ai](../plugin/departments/ai/playbook.md) | model calls, agents, tool or MCP calls, retrieval, prompts, model upgrades. | a model SDK dependency (Anthropic, OpenAI, Gemini, LangChain), prompt files, MCP server config, `evals/` |
| [design](../plugin/departments/design/playbook.md) | what users see: screens, layout, visual style, motion, copy, accessibility; the design gate. | `*.tsx`, `*.jsx`, `*.vue`, `*.svelte`, `*.swift` views, `tailwind.config.*`, design tokens, a component library or Storybook |
| [product](../plugin/departments/product/playbook.md) | large or unclear features, requirements and acceptance criteria, priorities, data questions. | a `specs/` or requirements folder, product docs, analytics or data-question work |
| [security](../plugin/departments/security/playbook.md) | authentication, authorisation, sessions, secrets, outside input, uploads, admin or agent actions, vulnerable dependencies. | folders for authentication, payments, personal data or admin actions; `sensitivePaths` set |

`engineering` is always on and covers any task no other department fits.

## How a project gets its departments

1. Setup looks for the files in the right-hand column and proposes the departments they justify
   (at most four beyond engineering unless you ask for more), naming the file behind each.
2. You confirm or change the list in one question.
3. The list is written to `departments` in `.claude/dev-workflow.json`. Change it there any time.

## How a task uses them

- The plan writes `Departments: engineering, api` (for example) in the handoff file.
- The builder's brief names each playbook; the builder follows its checklist.
- The reviewer checks the diff against each playbook's checklist and the parts of `Done when`
  a diff can show.
- A task in `security`, `privacy`, `payments` or `ai` always gets the security review.
- `release` reads the devops playbook, `spec` the product playbook, `audit` the security one.

## Adding your own

Write `plugin/departments/<name>/playbook.md` with `Applies to:`, a `Checklist:` of 4 to 7
items a reviewer can verify, and `Done when:`. Add a line to `index.md` and a row to
`signals.md`, bump the plugin version and run the tests. The details are in
[CONTRIBUTING](../CONTRIBUTING.md#adding-a-department).
