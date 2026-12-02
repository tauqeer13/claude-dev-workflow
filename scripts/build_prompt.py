#!/usr/bin/env python3
"""Builds SETUP_PROMPT.md, the paste-in copy of the setup command, from the skill files.

  python3 scripts/build_prompt.py           write SETUP_PROMPT.md
  python3 scripts/build_prompt.py --check   exit 1 if SETUP_PROMPT.md is out of date
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugin" / "skills" / "setup"
OUT = ROOT / "SETUP_PROMPT.md"

HEADER = """# Claude Code workflow setup prompt

Generated from the `dev-workflow` plugin's setup command by `scripts/build_prompt.py`; edit the
skill files, not this one.

Use this copy on a machine where the plugin is not installed. Paste everything below the line
into a new Claude Code session opened at the root of the project. It runs in three stages, one
session each: after each stage type `/clear`, paste it again and say which stage to run (or
just paste it; it continues from its status file). The stage texts it refers to as files are
included below. Without the plugin, only the parts that need no hooks are built, and the
report says which protections are missing.

---

"""


def body(path: Path) -> str:
    s = path.read_text()
    return re.sub(r"\A---\n.*?\n---\n", "", s, flags=re.S).strip() + "\n"


def build() -> str:
    main = body(SKILL / "SKILL.md").replace(
        "Arguments given with the command: `$ARGUMENTS`\n\n", "")
    main = main.replace(
        "Read only the stage file you are running, from the `stages/` folder beside this file:\n"
        "`1-discover.md`, `2-build.md`, `3-prove.md`.",
        "The three stages follow below; act only on the one you are running.")
    assert "stages/` folder" not in main
    parts = [HEADER, main]
    for name in ("1-discover.md", "2-build.md", "3-prove.md"):
        stage = body(SKILL / "stages" / name).replace(
            "Start from the plugin's template\n(`template/CLAUDE.md` in the plugin folder) for a new file",
            "For a new file use these headings: Commands, Rules, Domain notes, Models, Workflow")
        parts.append("\n---\n\n" + stage)
    parts.append("\n---\n\n" + body(SKILL / "project-types.md"))
    parts.append("\n---\n\n" + body(SKILL / "plugins.md"))
    parts.append("\n---\n\n" + body(SKILL.parents[1] / "departments" / "signals.md"))
    return "".join(parts).replace(
        "Read `plugins.md` beside SKILL.md.", "Use the plugin list at the end of this prompt."
    ).replace("`project-types.md` beside SKILL.md", "the project-types table near the end of this prompt"
    ).replace("`departments/signals.md` in the\n  plugin folder", "the department signals table at\n  the end of this prompt")


def main() -> int:
    text = build()
    if "--check" in sys.argv:
        if not OUT.is_file() or OUT.read_text() != text:
            print("SETUP_PROMPT.md is out of date: run python3 scripts/build_prompt.py")
            return 1
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.name}: {len(text.splitlines())} lines, {len(text)} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
