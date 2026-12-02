#!/usr/bin/env python3
"""Reapply the plugin's current defaults to a project that is already set up.

    python3 scripts/sync_project.py <project-dir> [--check]

Changes only what the plugin owns, and only by merging:
- CLAUDE.md: an `## Engineering standards` section is added once, pointing to the standards file;
  the `## Models` table is replaced by the template's when it is the plugin's table
  (it names `dev-workflow:` agents) and the project uses the plugin's task workflow;
- .claude/settings.json: output caps lowered to the template's where they are higher;
- .claude/settings.json and settings.local.json: the plugin entry under the marketplace's old
  name (`dev-workflow@tauqeer-local`) in `enabledPlugins` moves to the current name.
Nothing else is removed.
Reports, never changes: missing template secret deny rules, own-written routing lines that contradict the policy, a project
`model`/`advisorModel`, unknown keys in .claude/dev-workflow.json.

Exit 0 when up to date (or after writing), 1 with --check when something would change,
2 when the project is not set up.
"""

import json
import os
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "plugin" / "template"
MARKET = json.loads((TEMPLATE.parents[1] / ".claude-plugin" / "marketplace.json").read_text())["name"]
OLD_PLUGIN_IDS = ("dev-workflow@tauqeer-local",)  # names before the 0.4.0 rename
SECRET_DENY = ("Read(**/.env)", "Read(**/.env.*)", "Read(**/*.pem)", "Read(**/*.key)", "Read(**/secrets/**)")
STANDARDS_SECTION = """## Engineering standards

The owner's engineering, security and certification standards apply to every change in behaviour,
for the main session and every agent: read the sections of `~/.claude/dev-workflow/standards.md`
the change touches (its first table says which). They are a floor that rules here may add to,
never lower.
"""
STALE = re.compile(r"review\w*\s*[=:]?\s*sonnet|main( session)?\s*[=:]\s*(opus|fable)|fable decides"
                   r"|reviewed on sonnet|main session or `dev-workflow:builder`", re.I)


def write(path, text):  # atomic: a crash never leaves a half-written file
    tmp = f"{path}.tmp"
    Path(tmp).write_text(text)
    os.replace(tmp, path)


def models_section(text):
    """(start, end) of the body of `## Models`, up to the next `## ` heading."""
    m = re.search(r"^## Models\n", text, re.M)
    if not m:
        return None
    nxt = re.search(r"^## ", text[m.end():], re.M)
    return m.end(), m.end() + nxt.start() if nxt else len(text)


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__.strip().splitlines()[2]); return 2
    d, check = Path(argv[0]).expanduser().resolve(), "--check" in argv
    cfg_path = d / ".claude" / "dev-workflow.json"
    if not cfg_path.is_file():
        print(f"{d}: not set up (no .claude/dev-workflow.json). Run there: claude \"/dev-workflow:setup\"")
        return 2
    cfg = json.loads(cfg_path.read_text())
    changes, notes, writes = [], [], {}

    known = set(json.loads((TEMPLATE / ".claude" / "dev-workflow.json").read_text()))
    if unknown := sorted(set(cfg) - known):
        notes.append(f"dev-workflow.json: unknown keys {unknown}")

    md_path = d / "CLAUDE.md"
    if md_path.is_file():
        md = md_path.read_text()
        sec = models_section(md)
        own = cfg.get("taskWorkflow") == "project"
        if sec and not own and "dev-workflow:" in md[sec[0]:sec[1]]:
            tpl = (TEMPLATE / "CLAUDE.md").read_text()
            body = tpl[slice(*models_section(tpl))]
            if md[sec[0]:sec[1]] != body:
                md = md[:sec[0]] + body + md[sec[1]:]
                writes[md_path] = md
                changes.append("CLAUDE.md: Models table updated to the plugin's")
        if "dev-workflow/standards.md" not in md:  # the project's own agents read CLAUDE.md, not the user file
            md = md.rstrip("\n") + "\n\n" + STANDARDS_SECTION
            writes[md_path] = md
            changes.append("CLAUDE.md: engineering standards section added")
        for n, line in enumerate(md.splitlines(), 1):  # md now holds the updated table
            if STALE.search(line):
                notes.append(f"CLAUDE.md:{n}: routing contradicts the policy, check by hand: {line.strip()[:90]}")

    st_path = d / ".claude" / "settings.json"
    s = json.loads(st_path.read_text()) if st_path.is_file() else {}
    before = json.dumps(s, sort_keys=True)
    tpl_env = json.loads((TEMPLATE / ".claude" / "settings.json").read_text())["env"]
    for k, v in tpl_env.items():
        cur = s.get("env", {}).get(k)
        if cur is not None and str(cur).isdigit() and int(cur) > int(v):
            s["env"][k] = v
            changes.append(f"settings.json: env {k} {cur} -> {v}")
    deny = s.get("permissions", {}).get("deny", [])
    missing = [r for r in SECRET_DENY if r not in deny]  # deny rules are setup's decision
    if any(str(a).startswith(".env.") for a in cfg.get("secretAllow", [])):
        missing = [r for r in missing if r != "Read(**/.env.*)"]  # a blanket rule would block the allowed file
    if missing:
        notes.append(f"settings.json: template secret deny rules not present {missing}")
    if json.dumps(s, sort_keys=True) != before:
        writes[st_path] = json.dumps(s, indent=2) + "\n"
    for path in (st_path, d / ".claude" / "settings.local.json"):
        doc = s if path == st_path else (json.loads(path.read_text()) if path.is_file() else {})
        plugins = doc.get("enabledPlugins", {})
        for old in OLD_PLUGIN_IDS:
            if old in plugins:
                new = f"dev-workflow@{MARKET}"
                val = plugins.pop(old)
                plugins.setdefault(new, val)
                changes.append(f"{path.name}: enabledPlugins {old} -> {new}")
                writes[path] = json.dumps(doc, indent=2) + "\n"
    if s.get("model") in ("opus", "fable"):
        notes.append(f"settings.json: model: {s['model']} (policy: main session sonnet)")
    if "advisorModel" in s:
        notes.append(f"settings.json: advisorModel {s['advisorModel']} (policy: advisor tool off)")

    for line in changes:
        print(("would change  " if check else "changed  ") + line)
    for line in notes:
        print("note  " + line)
    if check:
        return 1 if changes else 0
    for path, text in writes.items():
        write(path, text)
    if not changes:
        print(f"{d.name}: up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
