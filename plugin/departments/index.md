# Departments

One line each. The plan picks the departments a task needs (engineering when none fits better)
and records them under `Departments` in the handoff file; only their playbooks are read.

- engineering: build, fix, refactor, migrate, dependency or data changes to code. `engineering/playbook.md`
- qa: test plans, new or changed tests, end-to-end, regression, flaky tests; with engineering when a change needs more than unit tests. `qa/playbook.md`
- devops: CI, deploy and build config, containers, infrastructure code, releases, incidents, cost. `devops/playbook.md`
- api: HTTP, RPC, GraphQL or event interfaces, service boundaries, contracts and versioning. `api/playbook.md`
- database: schema changes, migrations, queries and indexes, backfills, row access rules. `database/playbook.md`
- frontend: web UI code: components, state, routing, styling, client data fetching. `frontend/playbook.md`
- mobile: iOS, Android and cross-platform apps, their builds and store releases. `mobile/playbook.md`
- performance: slowness, budgets, latency or load targets, memory growth. `performance/playbook.md`
- privacy: collecting, storing, sharing, logging or deleting personal data; consent and retention. `privacy/playbook.md`
- payments: checkout, subscriptions, refunds, payouts, provider webhooks, anything that moves money. `payments/playbook.md`
- i18n: translations, locale formats, plurals, right-to-left, adding a language. `i18n/playbook.md`
- docs: READMEs, guides, API reference, architecture notes, changelogs, help text. `docs/playbook.md`
- ai: model calls, agents, tool or MCP calls, retrieval, prompts, model upgrades. `ai/playbook.md`
- design: what users see: screens, layout, visual style, motion, copy, accessibility; the design gate. `design/playbook.md`
- product: large or unclear features, requirements and acceptance criteria, priorities, data questions. `product/playbook.md`
- security: authentication, authorisation, sessions, secrets, outside input, uploads, admin or agent actions, vulnerable dependencies. `security/playbook.md`
