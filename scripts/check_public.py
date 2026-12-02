#!/usr/bin/env python3
"""Fails if files meant for the public repo hold private details or AI attribution: a home-folder
path, an email address, a name the owner keeps private, or an AI co-author or "generated with"
line. Private names are read from outside the repo, so
the list itself never ships: the basenames in ~/.claude/dev-workflow/projects.txt and the lines
of ~/.claude/dev-workflow/private-names.txt (or the file in DW_PRIVATE_NAMES).

  python3 scripts/check_public.py            tracked files (every file outside git), without private/
  python3 scripts/check_public.py <dir>      every file under <dir> (an export)
"""
import os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME_PATH = re.compile(r"/(?:Users|home)/(?!you\b|me\b|<)[A-Za-z0-9._-]+")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"(?:@example\.(?:com|org)|@users\.noreply\.github\.com)$")
AI_WORDS = r"(?:claude|anthropic|chatgpt|openai|copilot|gemini|cursor|codex|\bai\b|assistant)"
AI_TOOLS = r"(?:claude|chatgpt|copilot|gemini|cursor|codex|an? ai\b|an? llm|assistant)"  # not companies
AI_CREDIT = re.compile(r"(?i)co-authored-by:[^\n]*" + AI_WORDS + r"|generated (?:with|by) " + AI_TOOLS
                       + r"|written (?:with|by) " + AI_TOOLS + r"|\U0001F916")


def private_names():
    d = Path.home() / ".claude" / "dev-workflow"
    names = set()
    projects = d / "projects.txt"
    if projects.exists():
        names |= {Path(l.strip()).name for l in projects.read_text().splitlines() if l.strip()}
    extra = Path(os.environ.get("DW_PRIVATE_NAMES", d / "private-names.txt"))
    if extra.exists():
        names |= {l.strip() for l in extra.read_text().splitlines() if l.strip() and not l.startswith("#")}
    return {n for n in names if len(n) >= 4}


def files(target):
    if target:
        base = Path(target)
        return base, [p.relative_to(base) for p in base.rglob("*")
                      if p.is_file() and not {".git", "__pycache__"} & set(p.relative_to(base).parts)]
    p = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True)
    if p.returncode or not p.stdout:  # no repo or nothing tracked yet (an export): every file
        rels = [q.relative_to(ROOT) for q in ROOT.rglob("*")
                if q.is_file() and not {".git", "__pycache__"} & set(q.relative_to(ROOT).parts)]
    else:
        rels = [Path(f) for f in p.stdout.splitlines()]
    return ROOT, [r for r in rels if r.parts[0] != "private"]


def problems(target=None):
    base, rels = files(target)
    names = private_names()
    name_re = re.compile(r"(?i)(?<![A-Za-z0-9-])(" + "|".join(map(re.escape, sorted(names))) + r")(?![A-Za-z0-9-])") if names else None
    found = []
    for rel in rels:
        try:
            text = (base / rel).read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            hits = [m.group(0) for m in HOME_PATH.finditer(line)]
            hits += [m.group(0) for m in EMAIL.finditer(line) if not EMAIL_OK.search(m.group(0))]
            hits += [m.group(0) for m in AI_CREDIT.finditer(line)]
            if name_re:
                hits += [m.group(0) for m in name_re.finditer(line)]
            found += [f"{rel}:{n}: {h}" for h in hits]
    return found


if __name__ == "__main__":
    found = problems(sys.argv[1] if len(sys.argv) > 1 else None)
    print("\n".join(found) or "clean: no private paths, emails, names or AI attribution")
    sys.exit(1 if found else 0)
