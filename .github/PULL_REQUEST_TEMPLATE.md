## What and why

<!-- One change per pull request. Link the issue it closes. -->

## Checklist

- [ ] `python -m pytest -q tests` passes
- [ ] `plugin/.claude-plugin/plugin.json` version is bumped if anything under `plugin/` changed
- [ ] `python scripts/build_prompt.py` was run if a setup file changed
- [ ] A new or changed department has `Applies to`, `Checklist`, `Done when`, a line in
      `plugin/departments/index.md` and a row in `signals.md`, and stays under 1.5 KB
- [ ] `CHANGELOG.md` has an entry under "Unreleased"
- [ ] Commits are signed off (`git commit -s`, see CONTRIBUTING.md)
