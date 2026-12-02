# Roadmap

Plans, roughly in order. Ideas and pull requests are welcome; open an issue first for anything
large.

## Next

- **Official marketplace listing.** Submit to the Claude Code plugin directory so it installs
  without adding a marketplace first.
- **Published numbers.** Replay a corpus of risky commands through the guard and publish the
  catch rate; publish token-per-task numbers from `metrics.csv` across real projects.
- **Session diagnosis.** A command that reads `metrics.csv` and a transcript and explains where a
  session spent its tokens or went wrong.
- **Token budget table.** State the resting cost of each part in the README and keep it checked
  by CI.

## Later

- **Fast lane.** A one-line path for trivial changes that skips the handoff file entirely.
- **Learnings that compound.** Turn repeated `lessons.md` lines into project rules automatically,
  with approval.
- **More departments.** Data engineering, search, accessibility auditing, infrastructure cost,
  embedded and game development.
- **`npx` installer.** A one-command installer that also adds the optional working rules.
- **Other harnesses.** Investigate whether the playbooks can serve other AI coding tools.

## Needs real use first

- Compare what the Opus reviewer and the Sonnet cross-check each find after about 20 tasks, and
  decide whether the cross-check earns its cost.
- Decide on further output trimming from the `tool_output_kb` numbers in `metrics.csv`.
- Confirm the rule for settling disagreements between the two reviewers.
