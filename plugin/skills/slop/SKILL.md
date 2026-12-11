---
name: slop
description: Finds the look of AI-generated UI in this project's web pages and components with hallmark's static linter, reports it, and fixes the safe findings after approval.
argument-hint: "[path ...] [--render]"
disable-model-invocation: true
---

Find and remove AI-slop design in this project (`$ARGUMENTS`: paths; with none, the project's
page and component folders). Reports first; nothing is changed until the user approves.

1. The linter lives at `~/.claude/dev-workflow/hallmark/scripts/sloplint.mjs` (nutlope/hallmark,
   MIT, copied there once; `PINNED.txt` names the commit). Missing: say so and stop. Needs Node.
2. Run `node ~/.claude/dev-workflow/hallmark/scripts/sloplint.mjs <paths> --json`. Add `--render`
   only when the user passed it and Chrome plus `puppeteer-core` exist: it opens the pages in a
   browser at eight widths. Skip build output, `node_modules`, vendored and generated files.
3. Report in at most 25 lines, grouped as `FAIL` (never ships: contrast, focus, reduced motion,
   invented facts, broken phone layout), `REFLEX` (model defaults) and `WARN`, each with
   `file:line` and the fix. Read `~/.claude/dev-workflow/hallmark/references/gates.md` only for
   a finding whose meaning is unclear. The linter was written for pages made with its own
   rules: judge each finding against the project's design source and `design.md` first; where
   the project's own system differs on purpose, record it, do not "fix" it.
4. After approval fix `FAIL`s, then `REFLEX`es, as small edits in the project's own tokens and
   components, test-first where behaviour is touched (`go` handles it as a normal `chore`).
   Never run hallmark's `redesign`, never replace the project's fonts, palette or layout, and
   never invent metrics, testimonials or logos to fill a gap: ask the user for real material.
5. Re-run the linter on the changed files and report the before and after counts.
