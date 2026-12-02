# Frontend playbook

Applies to: web UI code (components, state, routing, styling, client data fetching). Looks and
copy are the design department's; this one is how the UI is built. Runs on: `dev-workflow:builder`.

Checklist:
1. Use the project's existing components and tokens before writing a new one; no one-off
   colours, spacings or fonts.
2. Semantic HTML first: real buttons, links, labels and headings; every control reachable and
   usable by keyboard, with a visible focus.
3. Every data view handles loading, empty, error and slow-network states.
4. Keep within the page budget: no new dependency for what the platform does, images sized and
   lazy-loaded, code split by route.
5. Secrets never reach the client bundle: check what public env prefixes expose.
6. Test behaviour the user sees (roles, labels, text), not component internals.
7. With a mock or reference screen: build, screenshot at the same size, compare, and repeat
   until it matches (usually two or three rounds; after three, stop and report the gap). Put the
   last screenshot in the handoff; the reviewer still judges it against the design gate.

Done when: the states above render in a test or screenshot, keyboard use works, and the bundle
size did not grow without a stated reason.
