# QA playbook

Applies to: test plans, new or changed tests, end-to-end and regression work, flaky tests. Runs on: `dev-workflow:builder` for tests (model by `Size`),
`dev-workflow:reviewer` for the gate.

Checklist:
1. Every acceptance criterion has a test that fails without the change; name it in the handoff.
2. Failure cases first: empty, invalid, unauthorised, duplicate, too large, and the error path.
3. A bug gets a regression test that reproduced it before the fix.
4. End-to-end tests only where the project already runs them (its config names the tool);
   cover one happy path and the riskiest failure, not every screen.
5. A flaky test is fixed or quarantined with a note, never retried until green.
6. Tests assert outcomes a user or caller sees, not private calls; no test edited to pass.
7. Proof comes from something that runs (tests, the tool, real data), never from the model
   reading its own work.

Done when: each criterion maps to a passing test, failure cases are covered, and the full
suite passes once at the end.
