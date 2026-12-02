# Privacy playbook

Applies to: code that collects, stores, shares, logs or deletes personal data; consent,
retention, export and deletion features; new third-party processors. Runs on:
`dev-workflow:builder` at `Size` `standard` or above; the review includes the security pass.

Checklist:
1. Keep an inventory: each personal field, where it is stored (including logs, caches, backups,
   analytics and third parties) and why it is needed.
2. Collect only what the feature needs; a field without a purpose is not added.
3. Consent and purpose are enforced in code, not only in the UI text.
4. Deletion and export reach every store in the inventory, and a test proves it for one user.
5. Logs and error reports never contain personal data or secrets: drop or mask them.
6. Retention: data has an end date or a written reason to keep it.

Done when: the inventory is updated, the deletion or export test passes, and no new log line
or third party receives personal data unmasked.
