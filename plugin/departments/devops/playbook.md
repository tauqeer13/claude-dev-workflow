# DevOps playbook

Applies to: CI pipelines, build and deploy config, containers, infrastructure code, releases,
incidents and running cost. Runs on: `dev-workflow:builder` (model by `Size`); releases follow
`skills/release/SKILL.md`; the live step stays with the user unless the profile says otherwise.

Checklist:
1. Every deploy or infrastructure change names its rollback, and what a rollback does not undo.
2. Pin versions: base images, CI actions, tools and lockfiles committed.
3. CI tokens and cloud roles get the least access the job needs; secrets come from the
   platform's store, never from files or logs.
4. Prove a pipeline change on a branch run before it reaches the default branch.
5. An incident: stop the harm (roll back, switch off, or a `hotfix` task), then a `bug` task
   for the root cause with its regression test, then one line in `lessons.md`: cause, fix,
   what catches it next time.
6. A release that ships binaries or install scripts publishes SHA-256 checksums.
7. A change that adds a paid resource or raises usage states the expected monthly cost.

Done when: the pipeline or config change ran green on a branch, the rollback is written down,
and no secret, unpinned version or wider permission was added.
