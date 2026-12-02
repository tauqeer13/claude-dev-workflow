<!-- dev-workflow: lean defaults (managed by the dev-workflow install.sh; edit there) -->
## Lean working rules (all projects)

The project's own CLAUDE.md, agents and commands win wherever they differ from these.

- One task per session. Finish it or hand it off, then the user types `/clear`. Never resume old
  chats to continue work; state lives in files (handoff file, task file), not chat.
- Find, then read a range: Grep or headings first, then only the lines needed. Never read whole
  large files or folders "for context", and never re-read an unchanged file.
- While iterating run one test file; run the full checks once at the end. Report the failing
  lines and the summary line, not the log.
- Edit, don't rewrite files. Replies are short: result first, no recap of what was just done.
  If something is left for the user, end with the one next action.
- Wide searches and log reading go to a cheap read-only agent that returns conclusions and
  paths, never dumps; detail goes in files.
- After two failed fixes, stop and get advice instead of a third attempt.
- Do not call the built-in advisor tool for routine steps; architecture decisions go to
  `dev-workflow:architect`.
- Engineering standards apply in every project as a floor no project rule lowers: before planning
  or building a change in behaviour, read the sections of `~/.claude/dev-workflow/standards.md`
  that the change touches (its first table says which).
- Tell the user when it is a good point to `/clear` (a task finished, or before a session closes).
- No long-lived supervising sessions: hand state to files and start fresh short sessions.

In a project that has `.claude/dev-workflow.json`, a plain request to build, fix, change or
ship something is handled through the dev-workflow `go` skill, which picks the type, size,
phases and models from the request; no slash command is needed. Questions are just answered.
<!-- end dev-workflow -->
