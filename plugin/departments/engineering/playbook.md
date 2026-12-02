# Engineering playbook

Applies to: any task that changes code, tests, config or scripts. Runs on: `dev-workflow:builder`
(Sonnet for `straightforward`, Opus for `standard` and `hard`).

Checklist:
1. A `bug` starts with a failing test that reproduces it; a `refactor` with tests that pin the
   current behaviour; everything else with failing tests for the criteria, failure cases included.
2. Before writing new code, use what already does the job: a helper or pattern in this codebase,
   then the standard library or platform, then an installed dependency.
3. For a bug, find every caller of what you change and fix the shared cause once.
4. Make the smallest change that passes, meeting the handoff's `Standards`. No refactors outside
   scope.
5. A command-line tool or MCP tool you have not used here before: run its `--help` (or read
   its tool description) before the first real call.
6. Scope self-check before reporting: `git diff --stat` stays inside `Files`; nothing renamed,
   reformatted or "tidied" that the task did not ask for.

Done when: the new tests and the project's lint, type and full test commands pass, the diff is
inside `Files`, and anything outside it is reported as left open.
