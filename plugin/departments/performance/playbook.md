# Performance playbook

Applies to: slowness reports, performance budgets, load or latency targets, heavy pages or
queries, memory growth. Runs on: `dev-workflow:builder`; `hard` when the cause is unknown.

Checklist:
1. Measure before changing anything: record a baseline with the same tool, data and machine
   you will use afterwards.
2. Find the bottleneck with a profiler or trace; do not optimise by guess.
3. Web pages: judge by field-style numbers at the 75th percentile (largest paint under 2.5 s,
   interaction under 200 ms, layout shift under 0.1) unless the project sets its own.
4. Services: state the target as latency at a percentile under a named load, and test it.
   With no target given, propose the number the best in the field would hold, not the first
   one that looks reasonable.
5. Keep the fix that moved the number; revert the ones that did not.
6. Add a guard so it does not regress: a budget in CI, a benchmark, or an alert.

Done when: before and after numbers are in the handoff from the same setup, the target is met
or the gap is explained, and a regression guard exists.
