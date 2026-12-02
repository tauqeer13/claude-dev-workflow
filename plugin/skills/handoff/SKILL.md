---
name: handoff
description: Saves the work in progress to the handoff file so a fresh session can resume from files alone.
argument-hint: "[next step]"
disable-model-invocation: true
---

Pause the current task so a fresh session can continue it without this chat.

1. In its handoff file (create it with the `plan` headings if missing): tick criteria already
   met with evidence; under `Notes` add only what the code cannot tell a newcomer (decisions,
   dead ends, failing test names, commands that matter). A few lines.
2. Set `Status` to `paused` and `Next step` to the first concrete action (`$ARGUMENTS` if
   given).
3. Leave uncommitted work as it is unless the project's rules say to commit work in progress.
4. Report the handoff path and next step in 2 lines and ask the user to type `/clear`. The next
   session starts with "resume <handoff path>".
