# Security playbook

Applies to: authentication, authorisation, sessions, secrets, input from outside, file uploads,
admin or agent actions, dependencies with known issues. Runs on: the builder, with the
reviewer's security pass; a whole-project check is `skills/audit/SKILL.md`.

Checklist:
1. For a new entry point, name who can call it, what it can reach, and what an attacker gains.
2. Authorise on the server for every request, by checks the user cannot edit (never by
   client-editable profile fields); keep tenants apart at the data layer and prove it with a
   test as the wrong tenant.
3. Sign-in flows: authorisation code with PKCE, exact redirect URIs, refresh tokens rotated
   with reuse detection, sessions that expire.
4. Secrets: from environment variables or the platform's secret store, validated at startup;
   check public env prefixes and the client bundle.
5. Validate and size-limit every input at the boundary; encode output for where it lands.
6. Dependency and secret scanning run in CI; a known exploitable issue blocks the merge.

Done when: the entry points are listed with their checks, wrong-user and wrong-tenant tests
pass, and the scans are clean or each finding has a dated decision.
