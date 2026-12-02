---
name: advise
description: Gets a second opinion from the advisor agent (or the architect, for an architecture decision) on a design, a decision or a stuck bug.
argument-hint: "<question>"
disable-model-invocation: true
---

Ask about `$ARGUMENTS`. Pick the agent by the kind of question:

- `dev-workflow:advisor` (Opus by default), the default: a stuck bug, a plan review, a design
  trade-off inside one module.
- `dev-workflow:architect` (Fable by default), only for an architecture decision: a choice that
  crosses modules or services, or outlives the task. Say why it is one.

Pass it its model: run `python3 <plugin folder>/hooks/dw.py models --project <project root>` (the plugin folder is two levels above this file) and use the model it prints for `advisor` or `architect`.

Brief it in at most 12 lines: the question, the options you see, the evidence so far as file
paths and short error lines (not dumps), and what has already been tried. Relay its
recommendation in at most 8 lines, say whether you agree, and record a decision that changes
the plan in the handoff file. It advises only; you or the builder do the work.
