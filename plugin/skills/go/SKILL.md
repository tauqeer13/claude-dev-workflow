---
name: go
description: Use whenever the user asks in plain words to build, fix, change, refactor, upgrade, migrate, document or ship something in a project that has .claude/dev-workflow.json - no slash command needed. Classifies the request, then plans, builds test-first, reviews and commits it, stopping only for decisions that are the user's. Not for questions, explanations or a follow-up to the task already in progress.
argument-hint: "<what to build or fix>  (empty: the next task from the open spec)"
---

The request is: `$ARGUMENTS` (when this skill was started from a plain message, it is that
message).

## First, decide what kind of request it is

The user does not type commands; route from their words. Say in one line what you took it
as (and for a task its type and size), so they can correct you, then act.

| The request is | Do this |
|---|---|
| A question, an explanation, "look at", "what do you think" | Answer it. No handoff file, no workflow |
| A correction or follow-up to the task in progress | Continue that task and its handoff file |
| "Continue", "next", "carry on" | The next task from the open spec, or the unfinished handoff file |
| A large feature, a new app, or scope you could not build in one sitting | Follow `../spec/SKILL.md`: interview, spec, task list, one approval |
| Shipping: "release", "deploy", "ship it" | Follow `../release/SKILL.md`. The live step stays the user's |
| Pausing or stopping for now | Follow `../handoff/SKILL.md` |
| Wanting a second opinion on a design or a stuck bug | Follow `../advise/SKILL.md` |
| Certification readiness, a compliance or security audit of the whole project | Follow `../audit/SKILL.md` |
| Setting up or repairing the workflow in this project | Follow `../setup/SKILL.md` |
| Checking the setup against new Claude Code releases | Follow `../refresh/SKILL.md` |
| Anything else that changes the project | A task: the steps below |

If `.claude/dev-workflow.json` has `"taskWorkflow": "project"`, the project has its own way of
doing tasks (its own agents, records and gates, described in its CLAUDE.md). A task then
follows the project's workflow, not the steps below: do not write a handoff file, start this
plugin's builder or reviewer, or commit through the finish step. What still applies from this
plugin is the guard, the risk tiers, the design gate, the engineering standards, the lessons file, the routes above
for questions, setup and refresh, and the on-demand skills table in `../plan/tracks.md`
(read that one section when the task is a design, a visual change, a hard bug, an incident
or a release).

If the project has no `.claude/dev-workflow.json`, say the workflow is not set up here and
offer to set it up; if the user declines, do the task under the project's own rules. If a
new, unrelated task arrives while another is unfinished, pause the first into its handoff
file before starting. After a task is finished, remind the user that `/clear` before the next
one keeps the cost down; that one step cannot be done for them.

## A task

Carry it from request to finished without stopping between steps. With no argument,
take the next unticked task from the newest spec in `<workflowDir>/specs/`, or resume the
handoff file whose Status is not `done`, and say which.

The steps are the plan, build, review and finish commands. Their instructions are in the
sibling folders of this file (`../plan/SKILL.md` with `tracks.md`, `../build/SKILL.md`,
`../review/SKILL.md`, `../finish/SKILL.md`). Read each one when you reach it, not all at the
start, and follow it as written. Where one says "report and name the next command", go on to
the next step instead.

**Chore fast path.** If the request is plainly a `chore` (docs, copy, comments, formatting,
configuration with no change in behaviour), do not read the build or review instructions.
Write the handoff file with `Type`, `Goal`, one `Acceptance criteria` line, `Files` and
`Status`; get on a task branch; make the change yourself; run the checks; commit; update the
handoff file; report. A chore above the lowest risk tier still gets a review.

1. **Plan.** Type, departments, size, handoff file. Then get on a task branch (see finish, step 4) before
   the first change. If the request is a feature too large for one sitting,
   follow `../spec/SKILL.md` instead, stop for the user's approval of the spec, and end the
   run there: the tasks are built one per session.
2. **Build.** Test-first, on the model the size picks, inside the plan's `Files`.
3. **Review.** By the separate reviewer, with the cross-check and a security review where the
   size, track or paths ask for them. Fix real findings and run the second and last review round.
4. **Finish.** Checks, evidence, risk tier, commit, lessons.

Keep going through all four. Stop and ask only when:

- the decision is the user's: something that costs money, needs credentials, cannot be undone,
  or changes what was asked for;
- the request is unclear in a way the code and the project profile do not settle (ask once,
  with a recommended answer, then continue);
- the risk tier needs a person before the change is merged or shipped;
- a fix has failed twice and the advice has not resolved it;
- the second review round fails (the handoff file is then `paused` with the findings);
- a guard or a deny rule refuses a step: report it, do not work around it.

Risk tiers come from `<workflowDir>/risk.md`; if it is missing, from the project profile; if
neither exists, docs, copy and comments are the lowest tier and everything else needs one
person before it is merged.

When you stop, say exactly what you need and what happens after the answer. The handoff file
holds the state, so a later `/dev-workflow:go` with no argument picks up where this stopped.

At the end report in at most 6 lines: what is now true, the evidence (check summary, verdict,
commit and the branch it is on, merged or not), anything left for the user, and the next
task if a spec is open. Then ask the user to
type `/clear` before the next one.
