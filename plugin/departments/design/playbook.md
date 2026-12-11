# Design playbook

Applies to: anything a user sees: screens, layout, visual style, motion, copy, accessibility.
How the UI is coded is the frontend department's. Runs on: the builder for the change; the
reviewer judges screenshots against `<workflowDir>/design-gate.md` when `designGate` is on; the
on-demand skills in `skills/plan/tracks.md` (`frontend-design`; `design-critique`,
`accessibility-review`, `ux-copy`) and `apple-design`, if installed, for Apple platforms.

Checklist:
1. Follow the project's design source (tokens, components, reference screens); a new pattern
   is proposed in the handoff before it is built.
2. Judge the built screen, not the plan: screenshots at the smallest and largest supported
   width, in each theme, in every state (empty, loading, error, full).
3. Accessibility to WCAG 2.2 AA: text contrast 4.5:1 (3:1 for large text and controls), full
   keyboard use with visible focus, targets at least 24 by 24 px, reflow at 400% zoom without
   sideways scrolling; also reduce motion when the user asks (AAA, recommended).
4. No unexamined defaults: stock fonts, placeholder copy or default component styling count
   as findings when the design source says otherwise.
5. Read every string as a customer would: plain words, one name per thing, errors that say
   what to do next.
6. Slop linter (`tracks.md`) on changed pages: no `FAIL`. Old pages: `/dev-workflow:slop`.

Done when: screenshots and accessibility checks are in the handoff, the slop check is clean and
the design gate passed.
