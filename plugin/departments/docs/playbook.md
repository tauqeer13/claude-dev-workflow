# Docs playbook

Applies to: READMEs, guides, API reference, architecture notes, changelogs, onboarding and
in-product help text. Runs on: the main session for small edits (a `chore`),
`dev-workflow:builder` when docs are generated or tested.

Checklist:
1. Write for one reader with one task; start with what they want to do, not with history.
2. Every command and code sample is copied from something that ran; run it again before the
   change is done.
3. Reference docs come from the source (the spec, the types, `--help`), not retyped by hand.
4. A change in behaviour updates the docs in the same task; README, architecture and security
   notes stay in step with the code.
5. Links are checked; a removed page leaves a pointer to its replacement.

Done when: the samples ran, generated reference is rebuilt, links pass, and a reader can do the
task from the page alone.
