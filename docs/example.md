# A worked example

One task, from the request to the commit, in a small web app that has been set up. The project,
paths and numbers are illustrative; the headings and formats are the ones the workflow uses.

## 1. The request

```text
Users should be able to export the reports table as CSV.
```

Claude answers in one line, so you can correct it before anything happens:

```text
Taking this as a feature, size standard (new endpoint and a button, two modules):
plan, build on Opus, review with a Sonnet cross-check, finish.
```

## 2. The plan: `docs/handoff/reports-csv-export.md`

```markdown
# reports-csv-export

Type: feature
Departments: engineering, api, frontend
Goal: a signed-in user can download the reports table, with its current filters, as CSV.

## Acceptance criteria
- [ ] GET /api/reports/export?format=csv returns text/csv with a header row
      (proved by: tests/api/test_reports_export.py::test_csv_header)
- [ ] Filters on the page are applied to the export (test_csv_respects_filters)
- [ ] A user only exports their own organisation's rows (test_csv_wrong_org_gets_403)
- [ ] Cells starting with = + - @ are escaped against formula injection (test_csv_formula_escape)
- [ ] The Export button shows a spinner and an error message on failure (ReportsPage.test.tsx)

## Out of scope
Excel format; scheduled exports.

## Design
New export module behind the existing reports query, so filters and access rules are shared;
the page calls it and streams the file. No schema change.

## Standards
1 (input validation, authorisation on every request), 4 (tests), 5 (accessible button).

## Files
api/reports/export.py, api/reports/routes.py, tests/api/test_reports_export.py,
web/src/pages/ReportsPage.tsx, web/src/pages/ReportsPage.test.tsx

## Tests first
The five tests above, failing.

## Risks
Leaking another organisation's rows; very large exports. Lowest risk tier does not apply.

Size: standard (crosses API and web; touches authorisation)
Status: planned
Next step: build
```

## 3. The build

The builder agent (on Opus, because the size is standard) reads the handoff file and the
api and frontend playbooks, writes the five failing tests, then the smallest change that makes
them pass, then runs the project's full checks. Its report is short:

```text
Changed: api/reports/export.py (new), api/reports/routes.py, web/src/pages/ReportsPage.tsx
Tests: 5 new, all passing. Full suite: 214 passed. Lint and typecheck clean.
Left open: none.
```

The handoff file now records `Built-by: Opus, medium effort`, ticks each criterion with its
test name, and moves to `Status: built`.

## 4. The review

A separate reviewer, which never sees the builder's notes, reads only the goal, criteria,
files and standards, runs the named tests itself, and reports:

```text
VERDICT: FAIL
1. api/reports/export.py:41 - blocker - the org filter is applied after the
   user's own filters are parsed from the query string, so ?org_id=7 overrides it
   and exports another organisation's rows (criterion 3 is not proved: the test
   does not pass org_id). Fix: take org_id only from the session; add the case.
```

Both reports are copied word for word into the handoff file. The finding is reproduced with a
test, fixed by the builder, and the second and last review round passes:

```text
VERDICT: PASS
```

## 5. Finish

The checks run once more, the evidence goes into the handoff file, and the change is committed
on a task branch in the style of the repository's history:

```text
Done: CSV export of the reports table, with filters and per-organisation access.
Evidence: 214 passed, lint and typecheck clean; review PASS in round 2 (1 blocker fixed).
Commit 3f2a9c1 on feature/reports-csv-export, not merged (risk tier: one person).
Next: open a pull request for review. Type /clear before the next task.
```

Everything about this task now lives in the handoff file, so `/clear` loses nothing.
