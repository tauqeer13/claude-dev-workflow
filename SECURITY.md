# Security policy

## Supported versions

Only the latest release receives fixes. Update a plugin install with
`claude plugin marketplace update claude-dev-workflow` and
`claude plugin update dev-workflow@claude-dev-workflow`; a clone install with
`git pull && ./install.sh`.

## Reporting a vulnerability

Please report security problems privately through GitHub:
**Security → Report a vulnerability** on this repository
(https://github.com/tauqeer13/claude-dev-workflow/security/advisories/new).
Do not open a public issue.

Include the plugin and Claude Code versions, the steps, and what an attacker could gain.
You can expect a first reply within 7 days. Once a fix is released, the advisory is
published with credit to the reporter unless you prefer otherwise.

## What counts

- A way past the guard hook: reading or editing a secrets file, writing a live secret, pushing
  to a protected branch, force pushing, or editing a protected path without it blocking.
- The guard failing open (allowing a call) when it errors.
- A hook or script that leaks secrets, transcript text or personal data, for example into
  `metrics.csv` or hook output.
- Anything in `install.sh` or `apply.sh` that changes files outside what they document.

The guard is a safety net for an assistant's mistakes, not a sandbox against a determined
attacker on the same machine; reports about that boundary are still welcome.
