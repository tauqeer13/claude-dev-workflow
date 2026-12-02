# Department signals

Setup reads this table in stage 1 to propose the project's departments. Propose only what a
signal found in this project justifies, at most the top four beyond `engineering` unless
the user asks for more; name the file that triggered each. `engineering` is always on.

| Department | Signals (files or folders found) |
|---|---|
| engineering | any source code; always proposed |
| qa | a test runner config or test folder with more than a handful of tests; `playwright.config.*`, `cypress.config.*`, `cypress/`, `e2e/`; a flaky-test or coverage setup in CI |
| devops | `Dockerfile`, `docker-compose.*`, `.github/workflows/`, `.gitlab-ci.yml`, `vercel.json`, `fly.toml`, `netlify.toml`, `*.tf`, `k8s/`, `helm/` |
| design | `*.tsx`, `*.jsx`, `*.vue`, `*.svelte`, `*.swift` views, `tailwind.config.*`, design tokens, a component library or Storybook |
| security | folders for authentication, payments, personal data or admin actions; `sensitivePaths` set |
| product | a `specs/` or requirements folder, product docs, analytics or data-question work |
| api | `openapi.*`, `swagger.*`, `*.proto`, `schema.graphql`, a `routes/`, `api/` or `handlers/` folder, a server framework dependency |
| database | `migrations/`, `prisma/schema.prisma`, `alembic/`, `*.sql`, an ORM or database driver dependency |
| frontend | a web framework dependency (React, Vue, Svelte, Angular, Next, Nuxt), `index.html`, `src/components/` |
| mobile | `ios/`, `android/`, `*.xcodeproj`, `pubspec.yaml`, `app.json` with Expo, `AndroidManifest.xml` |
| performance | a stated latency, load or page-speed target; `lighthouserc.*`, `k6`/`locust` scripts, benchmark folders |
| privacy | user accounts, profile or analytics code, consent banners, data export or deletion features |
| payments | a payment provider SDK (Stripe, Paddle, Braintree, Adyen) or webhook handler, `billing/`, `checkout/` |
| i18n | `locales/`, `i18n/`, `*.po`, `*.xliff`, `messages/*.json`, a translation library dependency |
| docs | a `docs/` site config (`mkdocs.yml`, `docusaurus.config.*`), a public API or package others install |
| ai | a model SDK dependency (Anthropic, OpenAI, Gemini, LangChain), prompt files, MCP server config, `evals/` |

A department listed here without a playbook yet is still recorded: the plan
uses it once its playbook ships, and `engineering` covers the task until then.
