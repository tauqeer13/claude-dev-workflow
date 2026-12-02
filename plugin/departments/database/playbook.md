# Database playbook

Applies to: schema changes, migrations, new or changed queries, indexes, data backfills, row
access rules. Runs on: `dev-workflow:builder`, always at `Size` `standard` or above for a
migration (it cannot always be taken back).

Checklist:
1. Migrations run without downtime: add, backfill, switch reads, then remove in a later
   release. Never rename or drop a column that running code still reads.
2. Each migration has a tested down step, or the handoff says why it cannot be undone.
3. A new query on a table that grows shows its plan (`EXPLAIN` or the engine's equivalent) and
   uses an index; no query inside a loop over rows (the N+1 pattern).
4. Row-level access rules are proved by a test that reads as the wrong user, not assumed.
5. Backfills run in batches that can stop and resume, and report how many rows they touched.
6. Connections come from a pool sized for the deployment; long transactions are avoided.

Done when: the migration and its down step ran on a copy with realistic data, the new queries'
plans are recorded, and the access-rule tests pass.
