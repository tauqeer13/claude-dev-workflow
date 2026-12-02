# How it compares

There are many good open-source projects for working with Claude Code. This page says where
claude-dev-workflow fits among them, so you can pick what suits you, or combine them. Facts about
other projects come from their own READMEs as of December 2026; follow the links for the
current state, and open an issue if something here is out of date.

## The landscape

| Project | Main idea | Licence |
|---|---|---|
| [superpowers](https://github.com/obra/superpowers) | A full development method as auto-triggering skills: brainstorm, plan, strict TDD, review, finish | MIT |
| [mattpocock/skills](https://github.com/mattpocock/skills) | Small, composable engineering skills you combine yourself, deliberately not a process framework | MIT |
| [ECC](https://github.com/affaan-m/ECC) | A very broad harness: many agents, skills, commands, hooks, memory and security scanning, for several AI tools | MIT |
| [agency-agents](https://github.com/msitarzewski/agency-agents) | A large roster of specialist persona agents grouped into divisions | MIT |
| [wshobson/agents](https://github.com/wshobson/agents) | A marketplace of plugins, agents and skills with published evaluations | MIT |
| [spec-kit](https://github.com/github/spec-kit), [OpenSpec](https://github.com/Fission-AI/OpenSpec), [cc-sdd](https://github.com/gotalab/cc-sdd) | Spec-driven development: requirements, design and tasks before code | MIT |
| [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | Agile planning with specialist agents and a fast lane for small work | MIT |
| [Task Master](https://github.com/eyaltoledano/claude-task-master) | A task graph built from a product requirements document, served over MCP | MIT with Commons Clause |
| [gstack](https://github.com/garrytan/gstack) | Review, QA and a destructive-command guard with a published catch rate | MIT |
| [compound-engineering](https://github.com/EveryInc/compound-engineering-plugin) | Plan, build, review, then capture what was learned so the next task is easier | MIT |
| [claude-mem](https://github.com/thedotmack/claude-mem) | Memory that persists across sessions | Apache-2.0 |
| [ruflo](https://github.com/ruvnet/ruflo), [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) | Multi-agent orchestration and swarms | MIT |
| [SuperClaude](https://github.com/SuperClaude-Org/SuperClaude_Framework), [claude-code-templates](https://github.com/davila7/claude-code-templates) | Large command and component collections to install | MIT |
| [awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) | A curated directory of all of the above and more | CC BY-NC-ND 4.0 |

## Where claude-dev-workflow is different

1. **It is built around cost.** One skill and five agent descriptions, about 330 tokens, are
   loaded in every session. The 16 department playbooks, the commands and the standards are read only when a task needs them.
   Breadth-first projects give you far more content, but much of it is listed in every session.
2. **The model follows the task.** Each task is sized before it is built: simple work is built on
   Sonnet, anything with real risk on Opus, lookups on Haiku, and every review on Opus with a
   second reviewer on another model for risky changes. Most workflows leave the model choice to
   you.
3. **The review is independent by design.** The reviewer did not write the code, never sees the
   builder's notes, runs the tests itself, and must cite a line and a concrete failure for each
   finding. Findings are settled by reproduction, not by the session's opinion.
4. **Safety is enforced, not requested.** A hook blocks reading secrets, writing live secrets,
   force pushes, `--no-verify` and pushes to protected branches, and it blocks when it fails.
5. **Each project gets its own setup.** An interview turns your answers into rules, deny lists,
   risk tiers and a design gate that fit that project, then proves the protections work.
6. **It keeps up and keeps score.** `refresh` checks your setup against new Claude Code releases,
   `audit` checks readiness for SOC 2, ISO 27001 and 42001, WCAG, OWASP ASVS and SLSA, and a hook
   records each session's tokens and models so you can see what the workflow costs.

## What others do better today

We would rather you choose well than choose us:

- **Licence.** This project is free for noncommercial use only. Nearly all the projects above
  are MIT and can be used at work without asking.
- **Breadth.** ECC, wshobson/agents and agency-agents offer hundreds of agents and skills; we
  offer 16 focused playbooks.
- **Other tools.** Several projects also support Codex, Cursor, Gemini and others. This one is
  for Claude Code only.
- **Published evaluations.** gstack and wshobson publish measured results. We collect metrics
  but have not published any yet.
- **Specs and memory as products.** Spec-kit, OpenSpec and Task Master go deeper on specs and
  task graphs; claude-mem on memory. We have a lighter spec step and file-based handoffs.

## Using it alongside others

The plugin's hooks act only in projects that have `.claude/dev-workflow.json` (apart from
creating the standards file once), and only `go`
can start on its own, so it coexists with other plugins. If a project already has its own task
process, set `"taskWorkflow": "project"` and keep only the guard, risk tiers, design gate and
refresh from this one.
