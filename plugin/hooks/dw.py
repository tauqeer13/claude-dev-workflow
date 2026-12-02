#!/usr/bin/env python3
"""dev-workflow hooks: trim, guard, nudge.

Every hook is a no-op unless the project opted in with `.claude/dev-workflow.json`
(searched from the hook's cwd up to the filesystem root). trim and nudge fail open:
their errors never block work. guard fails closed in an opted-in project: if it
cannot read its input or hits an internal error it blocks (exit 2), because a
guard that lets the action through when it breaks protects nothing.

guard is one layer, not a wall. It matches common read commands and git forms; a
script or interpreter that opens a file itself gets past it. Pair it with deny
rules and, where the stakes are high, the sandbox.

  dw.py trim   PostToolUse(Bash): long test/build/lint output -> failures + summary.
               Failed commands go to PostToolUseFailure, whose output a hook cannot
               replace; the project's BASH_MAX_OUTPUT_LENGTH caps those instead.
  dw.py guard  PreToolUse(Bash|Read|Edit|Write): secrets and protected-branch rules, and
               protectedPaths for the Edit and Write tools only (a shell command that
               writes a protected file is not caught).
  dw.py version SessionStart: tells the user (not the model) when Claude Code has changed
               since this project's workflow was last checked and the check is overdue.
  dw.py skill  Not a hook: `dw.py skill <plugin> [<skill>]` prints the path of an installed
               plugin's skill file, so a task can read it on demand.
  dw.py nudge  Stop: tells the user (not the model) to hand off and /clear when the
               transcript grows large.
  dw.py metrics SessionEnd: one row per session in ~/.claude/dev-workflow/metrics.csv: tokens,
               list-price cost, and the task (the handoff file the session edited).
  dw.py budget Run by guard after it allows a call: with `budget.taskUSD` set, tells the user
               (never the model) when a task nears its dollar ceiling and asks them before going
               past it. Fails open.
  dw.py models Not a hook: `dw.py models [--project DIR]` prints the model for each kind of work:
               the defaults, overridden by ~/.claude/dev-workflow/defaults.json, then by the
               project's `models` key. Skills run it before starting an agent.
  dw.py cost   Not a hook: `dw.py cost [--days N] [--project P] [--task SLUG]` reports spend.
  dw.py estimate Not a hook: `dw.py estimate --type T --size S [--exclude SLUG]` prints the
               plan's `Expected cost:` line from past tasks of the same type and size.
"""

from __future__ import annotations

import csv
import fnmatch
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

MARKER = Path(".claude") / "dev-workflow.json"

TOOLS = {
    "pytest", "py.test", "tox", "nox", "mypy", "ruff", "pyright", "flake8", "pylint", "black",
    "jest", "vitest", "mocha", "playwright", "cypress", "eslint", "tsc", "prettier", "biome",
    "knip", "ctest", "phpunit", "phpstan", "phpcs", "rspec", "rubocop", "xcodebuild", "gradle",
    "gradlew", "./gradlew", "mvn", "./mvnw",
}
SUBCMD_TOOLS = {  # these count only with a check-like subcommand
    "go": {"test", "vet", "build"}, "cargo": {"test", "build", "check", "clippy", "nextest"},
    "swift": {"test", "build"}, "dotnet": {"test", "build"}, "make": None,
    "npm": None, "pnpm": None, "yarn": None, "bun": None,
}
CHECK_WORDS = {"test", "tests", "lint", "check", "build", "typecheck", "e2e", "ci", "verify"}
WRAPPERS = {"uv", "uvx", "npx", "poetry", "pipenv", "bundle", "time", "env", "nice", "pnpx", "bunx"}


def is_check_command(cmd: str) -> bool:
    """True if any segment *starts* with a test/lint/build tool (after wrappers)."""
    for toks in split_segments(cmd):
        while toks and (re.match(r"^\w+=", toks[0]) or toks[0] in WRAPPERS or toks[0] in ("run", "exec", "--")
                        or toks[0].startswith("-")):
            if toks[0] in ("-C", "--directory", "--project", "--dir", "--prefix") and len(toks) > 1:
                toks = toks[1:]
            toks = toks[1:]
        if len(toks) >= 3 and re.match(r"^python[\d.]*$", toks[0]) and toks[1] == "-m":
            toks = toks[2:]
        if not toks:
            continue
        name = toks[0].rsplit("/", 1)[-1] if toks[0] not in TOOLS else toks[0]
        if name in TOOLS:
            return True
        if name in SUBCMD_TOOLS:
            rest, skip = [], False
            for t in toks[1:]:
                if skip:
                    skip = False
                elif t in ("-C", "--dir", "--prefix", "--filter", "--cwd", "--workspace", "-w"):
                    skip = True
                elif not t.startswith("-"):
                    rest.append(t)
            words = SUBCMD_TOOLS[name] or CHECK_WORDS
            if name in ("npm", "pnpm", "yarn", "bun"):
                rest = [t for t in rest if t not in ("run", "exec")]
            if rest and (rest[0] in words or rest[0].split(":")[0] in words):
                return True
    return False


FAIL_LINE = re.compile(
    r"(FAIL|ERROR|Error|error[:\[]|FAILED|Traceback|AssertionError|assert |panic|"
    r"\bE\s{2,}|✗|✖|×|exception|Exception|warning: unused|not ok|--> )"
)
TAIL = 15


def load_config(cwd: str) -> dict | None:
    p = Path(cwd).resolve()
    for d in (p, *p.parents):
        f = d / MARKER
        if f.is_file():
            try:
                cfg = json.loads(f.read_text())
            except (OSError, ValueError):
                cfg = {}
            cfg["_root"] = str(d)
            return cfg
    return None


# ---------------------------------------------------------------- trim


def trim_text(text: str, max_lines: int) -> tuple[str, int, int] | None:
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return None
    keep: list[int] = []
    for i, line in enumerate(lines[:-TAIL]):
        if FAIL_LINE.search(line):
            keep.extend((i, i + 1, i + 2))
    budget = max(max_lines - TAIL - 2, 10)
    seen: set[int] = set()
    picked = []
    for i in keep:
        if i < len(lines) - TAIL and i not in seen:
            seen.add(i)
            picked.append(i)
    dropped_fail = max(len(picked) - budget, 0)
    picked = picked[:budget]
    out, prev = [], -2
    for i in picked:
        if i != prev + 1:
            out.append("  ...")
        out.append(lines[i])
        prev = i
    if dropped_fail:
        out.append(f"  ... ({dropped_fail} more matching lines)")
    out.append("  ... (tail)")
    out.extend(lines[-TAIL:])
    return "\n".join(out), len(out), len(lines)


def do_trim(d: dict, cfg: dict) -> None:
    t = cfg.get("trim", {})
    if t.get("enabled", True) is False:
        return
    cmd = (d.get("tool_input") or {}).get("command", "")
    if not is_check_command(cmd):
        return
    resp = d.get("tool_response")
    if not isinstance(resp, dict) or not isinstance(resp.get("stdout"), str):
        return
    max_lines = int(t.get("maxLines", 60))
    full = resp["stdout"] + (("\n" + resp["stderr"]) if resp.get("stderr") else "")
    r = trim_text(full, max_lines)
    if r is None:
        return
    body, kept, total = r
    log_dir = Path(tempfile.gettempdir()) / "dev-workflow-output"
    log_dir.mkdir(exist_ok=True)
    name = d.get("tool_use_id") or hashlib.sha1(full.encode()).hexdigest()[:12]
    log = log_dir / f"{name}.log"
    log.write_text(full)
    new = dict(resp)
    new["stdout"] = (
        f"[dev-workflow trimmed {total} lines to {kept}: failure lines + last {TAIL}. "
        f"Full output: {log} (grep or tail it; do not read it whole)]\n{body}"
    )
    new["stderr"] = ""
    emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": new}})


# ---------------------------------------------------------------- guard

SECRET_FILE = re.compile(
    r"(^|/)([\w-]*\.env(\.[\w.-]+)?|id_rsa[\w.]*|id_ed25519[\w.]*|[\w.-]+\.pem|[\w.-]+\.p12|"
    r"[\w.-]+\.keystore|credentials\.json|\.netrc|\.npmrc|\.pypirc)$"
)
SECRET_OK = re.compile(r"\.env\.(example|sample|template|dist)$")
EXTRA_SECRETS: list[str] = []  # secretFiles globs from the project configuration
ALLOWED_SECRETS: list[str] = []  # secretAllow globs: files the owner exempted, by decision
SECRET_VALUE = re.compile(
    r"(AKIA[0-9A-Z]{16}|sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|"
    r"github_pat_[A-Za-z0-9_]{30,}|xox[baprs]-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{35}|"
    r"-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----)"
)
READERS = {"cat", "less", "more", "head", "tail", "bat", "source", ".", "grep", "rg", "sed", "awk", "cp", "scp", "xxd", "strings",
           "base64", "od", "hexdump", "nl", "tac", "open"}
PREFIXES = {"sudo", "command", "exec", "nohup", "time", "xargs", "env", "nice"}
PREFIX_ARG_FLAGS = {"-u", "-g", "-n", "-I", "-L", "-P"}  # prefix options that take a value


def strip_prefixes(toks: list[str]) -> list[str]:
    """Drop leading VAR=value words and wrappers such as sudo, with the wrappers' own options."""
    seen_prefix = False
    while toks:
        t = toks[0]
        if re.match(r"^\w+=", t):
            toks = toks[1:]
        elif t in PREFIXES:
            seen_prefix, toks = True, toks[1:]
        elif seen_prefix and t.startswith("-"):
            toks = toks[2:] if t in PREFIX_ARG_FLAGS else toks[1:]
        else:
            break
    return toks


def is_protected_path(path: str, cfg: dict) -> bool:
    """True if path matches a protectedPaths glob (relative to the project root)."""
    globs = cfg.get("protectedPaths") or []
    if not globs or not path:
        return False
    root = Path(cfg["_root"]).resolve()
    p = Path(path.strip("'\"")).expanduser()
    p = p if p.is_absolute() else root / p
    fold = sys.platform == "darwin"  # case-insensitive filesystem by default
    # the name as written (a symlink keeps its own name) and the file it resolves to
    for cand, base in ((Path(os.path.normpath(p)), Path(os.path.normpath(Path(cfg["_root"])))),
                       (p.resolve(), root)):
        for b in {base, root}:
            try:
                rel = cand.relative_to(b).as_posix()
            except ValueError:
                continue
            for g in globs:
                if fnmatch.fnmatchcase(rel.lower() if fold else rel, g.lower() if fold else g):
                    return True
    return False


def is_allowed_secret(p: str) -> bool:
    p = p.strip("'\"")
    return any(fnmatch.fnmatch(p, g) or fnmatch.fnmatch(p, "*/" + g) for g in ALLOWED_SECRETS)


def reads_secret(toks: list[str]) -> bool:
    """True if a read command names a secrets file. The destination of a copy is written, not
    read, so only its sources count (creating an env file from its example is fine)."""
    args = [t for t in toks[1:] if not t.startswith("-")]
    if toks[0] in ("cp", "scp") and len(args) >= 2:
        args = args[:-1]
    return any(is_secret_path(a) for a in args)


def is_secret_path(p: str) -> bool:
    p = p.strip("'\"")
    if any(fnmatch.fnmatch(p, g) or fnmatch.fnmatch(p, "*/" + g) for g in ALLOWED_SECRETS):
        return False
    if any(fnmatch.fnmatch(p, g) or fnmatch.fnmatch(p, "*/" + g) for g in EXTRA_SECRETS):
        return True
    return bool(SECRET_FILE.search(p)) and not SECRET_OK.search(p)


def current_branch(root: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", root, "branch", "--show-current"],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def split_segments(cmd: str) -> list[list[str]]:
    segs: list[list[str]] = []
    for part in re.split(r"&&|\|\||;|\||\n", cmd):
        try:
            toks = shlex.split(part, comments=True)
        except ValueError:
            toks = part.split()
        if toks:
            segs.append(toks)
    return segs


READONLY_GIT = {"commit", "push", "merge", "rebase", "reset", "add", "rm", "mv", "cherry-pick",
                "revert", "apply", "am", "clean", "stash"}


def repo_settings(cfg: dict, path: str) -> dict:
    """Per-repository settings from cfg['repos'], keyed by folder relative to the root.
    Used when the root is a workspace folder holding several repositories."""
    repos = cfg.get("repos") or {}
    if not repos or not path:
        return {}
    root = Path(cfg["_root"]).resolve()
    p = Path(path.strip("'\"")).expanduser()
    p = (p if p.is_absolute() else root / p).resolve()
    try:
        rel = p.relative_to(root).as_posix()
    except ValueError:
        return {}
    for name, rs in repos.items():
        n = str(name).strip("/")
        if isinstance(rs, dict) and (rel == n or rel.startswith(n + "/")):
            return rs
    return {}


def check_bash(cmd: str, cfg: dict, cwd: str) -> str | None:
    workdir = cwd  # follows `cd` through the command, so the right repository is checked
    for toks in split_segments(cmd):
        toks = strip_prefixes(toks)
        if not toks:
            continue
        if toks[0] == "cd" and len(toks) > 1:
            workdir = os.path.normpath(os.path.join(workdir, os.path.expanduser(toks[1])))
            continue
        if toks[0] in READERS and reads_secret(toks):
            return "reads a secrets file (.env, key or credentials). Ask the user for the value they want used instead."
        if toks[0] != "git":
            continue
        args = [t for t in toks[1:]]
        gitdir = workdir
        # git global options; -C <dir> names the repository the command acts on
        while args and args[0].startswith("-"):
            if args[0] == "-C" and len(args) > 1:
                gitdir = os.path.normpath(os.path.join(gitdir, os.path.expanduser(args[1])))
            args = args[2:] if args[0] in ("-C", "-c") else args[1:]
        if not args:
            continue
        sub, rest = args[0], args[1:]
        rs = repo_settings(cfg, gitdir)
        if rs.get("readOnly") and sub in READONLY_GIT:
            return f"git {sub} in a read-only repository (repos in .claude/dev-workflow.json). Changes there are the user's."
        protected = set(rs.get("protectedBranches", cfg.get("protectedBranches", ["main", "master"])))
        allowed = set(rs.get("allowPushTo", cfg.get("allowPushTo", [])))
        if "--no-verify" in rest or (sub == "commit" and "-n" in rest):
            return "--no-verify skips the project's hooks; fix the failing check instead."
        if sub == "push":
            if "--force" in rest or "-f" in rest or any(r.startswith("+") for r in rest):
                return "force push is blocked; use --force-with-lease on your own branch only if the user asked."
            pos = [r for r in rest if not r.startswith("-")]
            remotes = rs.get("protectedRemotes", cfg.get("protectedRemotes"))
            if remotes and (pos[0] if pos else "origin") not in remotes:
                continue  # branch rules apply only to the named remotes (a fork is the owner's)
            if len(pos) >= 2:
                targets = [r.split(":")[-1].removeprefix("refs/heads/") for r in pos[1:]]
            else:
                targets = [current_branch(gitdir)]
            for t in targets:
                if t == "HEAD":
                    t = current_branch(gitdir)
                if t in protected and t not in allowed:
                    return f"push to protected branch '{t}'. Push a feature branch and open a PR, or add it to allowPushTo in .claude/dev-workflow.json."
    return None


def do_guard(d: dict, cfg: dict) -> None:
    EXTRA_SECRETS[:] = [str(g) for g in (cfg.get("secretFiles") or [])]
    ALLOWED_SECRETS[:] = [str(g) for g in (cfg.get("secretAllow") or [])]
    tool = d.get("tool_name", "")
    ti = d.get("tool_input") or {}
    reason = None
    if tool == "Bash":
        reason = check_bash(ti.get("command", ""), cfg, d.get("cwd") or cfg["_root"])
    elif tool in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = ti.get("file_path") or ti.get("notebook_path") or ""
        if is_secret_path(path):
            reason = (f"{path} looks like a secrets file; it is never read or edited. Do not retry "
                      "another way: read the matching .example file, or ask the user for the value.")
        elif tool != "Read" and repo_settings(cfg, path).get("readOnly"):
            reason = (f"{path} is in a read-only repository (repos in .claude/dev-workflow.json). "
                      "Changes there are the user's.")
        elif tool != "Read" and is_protected_path(path, cfg):
            reason = (f"{path} is a protected path (protectedPaths in .claude/dev-workflow.json). "
                      "Show the user the change as a diff and let them apply it.")
        elif tool != "Read":
            text = " ".join(
                str(ti.get(k, "")) for k in ("content", "new_string", "new_source")
            ) + " ".join(str(e.get("new_string", "")) for e in ti.get("edits", []) or [])
            if SECRET_VALUE.search(text):
                reason = "the new text contains what looks like a live secret; use an env var or a placeholder."
    if reason:
        print(f"dev-workflow guard: blocked, {reason}", file=sys.stderr)
        sys.exit(2)
    try:  # the budget shares this process; it fails open, unlike the guard
        do_budget(d, cfg)
    except Exception as e:
        print(f"dev-workflow budget: hook error ignored: {e}", file=sys.stderr)


# ---------------------------------------------------------------- nudge


def do_nudge(d: dict, cfg: dict) -> None:
    tp = d.get("transcript_path")
    if not tp or not os.path.isfile(tp):
        return
    kb = os.path.getsize(tp) // 1024
    limit = int(cfg.get("clearNudgeKB", 900))
    if kb < limit:
        return
    state = Path(tempfile.gettempdir()) / "dev-workflow-nudge"
    state.mkdir(exist_ok=True)
    f = state / (d.get("session_id") or "x")
    last = int(f.read_text()) if f.is_file() else 0
    if kb < max(limit, last * 2):
        return
    f.write_text(str(kb))
    emit({"systemMessage": f"dev-workflow: this session's transcript is {kb} KB. "
          "Finish or run /dev-workflow:handoff, then /clear to stop paying for old context."})


# ---------------------------------------------------------------- metrics

METRICS_FIELDS = ["ended", "project", "workflow", "session", "turns", "models", "input", "output",
                  "cache_read", "cache_write", "agents", "sub_models", "sub_input", "sub_output",
                  "sub_cache_read", "sub_cache_write", "guard_blocks", "tool_output_kb",
                  "largest_output_kb", "cost_usd", "sub_cost_usd", "models_usd", "unpriced",
                  "task", "task_type", "task_size", "task_expected"]
GUARD_BLOCK = "]: dev-workflow guard: blocked"  # as a blocked call's error result shows it
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
_PRICES: dict | None = None


def metrics_file() -> Path:
    return Path(os.environ.get("DW_METRICS_FILE") or Path.home() / ".claude" / "dev-workflow" / "metrics.csv")


def price_for(model: str) -> dict | None:
    """The price line whose key is the longest prefix of the model id; None for an unknown model."""
    global _PRICES
    if _PRICES is None:
        _PRICES = json.loads((Path(__file__).with_name("prices.json")).read_text())["models"]
    m = re.fullmatch(r"(.+?)(?:-\d{8,})?(?:\[[^\]]*\])?", model)  # a dated snapshot or [1m]
    return _PRICES.get(m.group(1)) if m else None


def message_cost(model: str, u: dict) -> float | None:
    """List price in dollars of one reply's usage. Cache writes split into 5-minute and 1-hour
    when the usage says so (all 5-minute otherwise)."""
    p = price_for(model or "")
    if p is None:
        return None
    inp = int(u.get("input_tokens") or 0)
    out = int(u.get("output_tokens") or 0)
    cr = int(u.get("cache_read_input_tokens") or 0)
    cw = int(u.get("cache_creation_input_tokens") or 0)
    cc = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else {}
    w1 = min(cw, int(cc.get("ephemeral_1h_input_tokens") or 0))
    w5 = cw - w1
    pin, pout, pcr = p["input"], p["output"], p.get("cache_read", p["input"] * 0.1)
    above = p.get("above")  # a higher price for long prompts
    if above and inp + cr + cw > above["tokens"]:
        pin, pout = above["input"], above["output"]
        pcr = pin * 0.1
    return (inp * pin + out * pout + cr * pcr + w5 * pin * 1.25 + w1 * pin * 2) / 1_000_000


def is_handoff(path: str, handoff_dir: str) -> bool:
    hd = "/" + handoff_dir.strip("/") + "/"
    return path.endswith(".md") and hd in "/" + path.replace(os.sep, "/").lstrip("/")


def new_counts() -> dict:
    return {"turns": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "guard_blocks": 0,
            "models": {}, "agents": {}, "out_total": 0, "out_max": 0, "cost": 0.0, "models_usd": {},
            "unpriced": 0, "handoff": ""}


def count_line(m: dict, line: str, seen: set, handoff_dir: str) -> None:
    """Add one transcript line to the counts. One reply is written as several lines sharing
    `message.id` and its usage: count it once."""
    try:
        o = json.loads(line)
    except ValueError:
        return
    msg = o.get("message") if isinstance(o, dict) else None
    if not isinstance(msg, dict):
        return
    content = msg.get("content")
    blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
    if o.get("type") == "assistant":
        mid = msg.get("id")
        if not mid or mid not in seen:
            seen.add(mid)
            u = msg.get("usage") or {}
            m["input"] += int(u.get("input_tokens") or 0)
            m["output"] += int(u.get("output_tokens") or 0)
            m["cache_read"] += int(u.get("cache_read_input_tokens") or 0)
            m["cache_write"] += int(u.get("cache_creation_input_tokens") or 0)
            model = msg.get("model") or ""
            if model:
                m["models"][model] = m["models"].get(model, 0) + 1
            c = message_cost(model, u) if isinstance(u, dict) else None
            if c is None:
                if any(int(u.get(k) or 0) for k in ("input_tokens", "output_tokens")):
                    m["unpriced"] += 1
            elif c:
                m["cost"] += c
                m["models_usd"][model] = m["models_usd"].get(model, 0.0) + c
        for b in blocks:
            if b.get("type") != "tool_use":
                continue
            if b.get("name") in ("Agent", "Task"):
                t = str((b.get("input") or {}).get("subagent_type") or "general")
                m["agents"][t] = m["agents"].get(t, 0) + 1
            elif b.get("name") in EDIT_TOOLS:
                p = str((b.get("input") or {}).get("file_path") or (b.get("input") or {}).get("notebook_path") or "")
                if is_handoff(p, handoff_dir):
                    m["handoff"] = p
    elif o.get("type") == "user":
        if o.get("isMeta") or o.get("isCompactSummary"):
            return
        if isinstance(content, str) or any(b.get("type") == "text" for b in blocks):
            m["turns"] += 1
        for b in blocks:
            if b.get("type") == "tool_result":
                c = b.get("content")
                text = c if isinstance(c, str) else json.dumps(c)
                m["out_total"] += len(text)
                m["out_max"] = max(m["out_max"], len(text))
                if b.get("is_error") and GUARD_BLOCK in text:
                    m["guard_blocks"] += 1


def transcript_metrics(tp: Path, handoff_dir: str = "docs/handoff") -> dict:
    """Numbers from one transcript file, streamed line by line; no message text is kept."""
    m, seen = new_counts(), set()
    with open(tp, encoding="utf-8", errors="replace") as f:
        for line in f:
            count_line(m, line, seen, handoff_dir)
    return m


def counts(d: dict) -> str:
    return ";".join(f"{k}={v}" for k, v in sorted(d.items()))


def session_metrics(tp: str, handoff_dir: str = "docs/handoff") -> dict:
    """The main transcript, plus its subagents' transcripts (`<session>/subagents/*.jsonl`)."""
    main = transcript_metrics(Path(tp), handoff_dir)
    sub = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    sub_models: dict = {}
    sub_cost = 0.0
    for p in sorted((Path(tp).with_suffix("") / "subagents").glob("*.jsonl")):
        s = transcript_metrics(p, handoff_dir)
        for k in sub:
            sub[k] += s[k]
        for k, v in s["models"].items():
            sub_models[k] = sub_models.get(k, 0) + v
        for k, v in s["models_usd"].items():
            main["models_usd"][k] = main["models_usd"].get(k, 0.0) + v
        sub_cost += s["cost"]
        main["guard_blocks"] += s["guard_blocks"]
        main["unpriced"] += s["unpriced"]
        main["handoff"] = main["handoff"] or s["handoff"]
    row = {k: main[k] for k in ("turns", "input", "output", "cache_read", "cache_write", "guard_blocks",
                                "unpriced")}
    row.update({f"sub_{k}": v for k, v in sub.items()})
    row.update(models=counts(main["models"]), agents=counts(main["agents"]), sub_models=counts(sub_models),
               tool_output_kb=main["out_total"] // 1024, largest_output_kb=main["out_max"] // 1024,
               cost_usd=f"{main['cost']:.4f}", sub_cost_usd=f"{sub_cost:.4f}",
               models_usd=counts({k: f"{v:.4f}" for k, v in main["models_usd"].items()}))
    row["_handoff"] = main["handoff"]
    return row


def handoff_field(text: str, name: str) -> str:
    """A handoff heading's value: `Name: value`, or `## Name` and the next non-empty line."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        mm = re.match(rf"^\s*(?:#+\s*{name}\s*:?|{name}\s*:)\s*(.*)$", line, re.I)
        if mm:
            return mm.group(1).strip() or next((x.strip() for x in lines[i + 1:] if x.strip()), "")
    return ""


def handoff_info(path: str, root: str) -> dict:
    """The task a session worked on: the handoff file's name, type, size and expected cost."""
    if not path:
        return {}
    p = Path(path) if os.path.isabs(path) else Path(root) / path
    info = {"task": p.stem}
    try:
        text = p.read_text(errors="replace")
    except OSError:
        return info
    def word(s: str) -> str:
        return (re.findall(r"[a-z]+", s.lower()) or [""])[0]
    info["task_type"] = word(handoff_field(text, "Type"))
    info["task_size"] = word(handoff_field(text, "Size"))
    money = re.search(r"\$\s*(\d+(?:\.\d+)?)", handoff_field(text, "Expected cost"))
    info["task_expected"] = money.group(1) if money else ""
    return info


def write_row(out: Path, row: dict) -> None:
    """Append a row. A file written by an older version, with fewer columns, is first rewritten
    under the current header so every value stays under its name."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with locked(out.with_name(out.name + ".lock")):  # sessions can end at the same moment
        fields = METRICS_FIELDS
        if out.is_file():
            with open(out, newline="") as f:
                header = next(csv.reader(f), [])
            fields = METRICS_FIELDS + [h for h in header if h not in METRICS_FIELDS]  # keep a newer file's
            if header != fields:
                with open(out, newline="") as f:
                    old = list(csv.DictReader(f))
                fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".tmp")
                with os.fdopen(fd, "w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields)
                    w.writeheader()
                    w.writerows(old)
                os.replace(tmp, out)
        new = not out.is_file()
        with open(out, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(row)


def do_metrics(d: dict, cfg: dict) -> None:
    """SessionEnd: append one row per session to a CSV outside every repository."""
    if cfg.get("metrics") is False:
        return
    tp = d.get("transcript_path")
    if not tp or not os.path.isfile(tp):
        return
    row = session_metrics(tp, cfg.get("handoffDir") or "docs/handoff")
    row.update(handoff_info(row.pop("_handoff"), cfg["_root"]))
    row.update(ended=time.strftime("%Y-%m-%dT%H:%M:%S"), project=os.path.basename(cfg["_root"]),
               workflow=cfg.get("taskWorkflow", "dev-workflow"), session=d.get("session_id", ""))
    write_row(metrics_file(), row)


# ---------------------------------------------------------------- models

MODEL_CHOICES = ("haiku", "sonnet", "opus", "fable")
SIZES = ("straightforward", "standard", "hard")
DEFAULT_MODELS = {"scout": "haiku", "build.straightforward": "sonnet", "build.standard": "opus",
                  "build.hard": "opus", "review": "opus", "crossCheck": "sonnet", "advisor": "opus",
                  "architect": "fable"}


def flat_models(m) -> dict:
    """`{"build": "opus"}` sets every size; `{"build": {"hard": "fable"}}` one of them."""
    out = {}
    for k, v in (m.items() if isinstance(m, dict) else []):
        if k == "build" and isinstance(v, dict):
            out.update({f"build.{s}": x for s, x in v.items()})
        elif k == "build":
            out.update({f"build.{s}": v for s in SIZES})
        else:
            out[k] = v
    return out


def resolve_models(cfg: dict | None) -> tuple[dict, dict, list]:
    """(model per kind of work, where each came from, warnings). An unknown key or model is
    reported and ignored, so a typo never leaves work without a model."""
    models, source, warn = dict(DEFAULT_MODELS), {k: "default" for k in DEFAULT_MODELS}, []
    user = Path(os.environ.get("DW_DEFAULTS_FILE") or Path.home() / ".claude" / "dev-workflow" / "defaults.json")
    try:
        mine = json.loads(user.read_text()).get("models") if user.is_file() else None
    except (OSError, ValueError, AttributeError) as e:
        mine = None
        warn.append(f"{user}: not read ({e})")
    for label, layer in (("you", mine), ("project", (cfg or {}).get("models"))):
        if layer is not None and not isinstance(layer, dict):
            warn.append(f"models ({label}): not an object of kind: model, ignored")
        for k, v in flat_models(layer).items():
            v = str(v).lower()
            ok = MODEL_CHOICES + (("off",) if k == "crossCheck" else ())
            if k not in models:
                warn.append(f"models.{k} ({label}): unknown kind of work, ignored")
            elif v not in ok:
                warn.append(f"models.{k} ({label}): '{v}' is not one of {', '.join(ok)}; ignored")
            else:
                models[k], source[k] = v, label
    return models, source, warn


def do_models(args: list[str]) -> int:
    opts = dict(zip(args[::2], args[1::2]))
    cfg = load_config(opts.get("--project") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    models, source, warn = resolve_models(cfg)
    for k, v in models.items():
        print(f"{k}: {v} ({source[k]})")
    for w in warn:
        print(f"warning: {w}")
    return 0


# ---------------------------------------------------------------- cost report and estimate


def read_rows() -> list[dict]:
    try:
        with open(metrics_file(), newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def usd(row: dict, key: str) -> float | None:
    try:
        return float(row.get(key) or "")
    except ValueError:
        return None


def task_costs(rows: list[dict]) -> dict:
    """(project, task) -> {"usd", "sessions", "type", "size", "expected"}, summed over sessions."""
    latest = {r.get("session") or id(r): r for r in rows}  # a session that ended twice: its last row
    out: dict = {}
    for r in latest.values():
        if not r.get("task") or usd(r, "cost_usd") is None:
            continue
        t = out.setdefault((r.get("project", ""), r["task"]), {"usd": 0.0, "sessions": 0})
        t["usd"] += usd(r, "cost_usd") + (usd(r, "sub_cost_usd") or 0.0)
        t["sessions"] += 1
        for k in ("type", "size", "expected"):  # the latest session's values
            if r.get(f"task_{k}"):
                t[k] = r[f"task_{k}"]
    return out


def percentile(xs: list[float], q: float) -> float:
    xs = sorted(xs)  # nearest rank
    return xs[max(0, min(len(xs), -(-int(q * 100) * len(xs) // 100)) - 1)]


MIN_TASKS = 3


def do_estimate(args: list[str]) -> int:
    """Print the plan's `Expected cost:` line from finished tasks of the same type and size."""
    opts = dict(zip(args[::2], args[1::2]))
    typ, size, skip = opts.get("--type", "").lower(), opts.get("--size", "").lower(), opts.get("--exclude", "")
    if not typ or not size:
        print("usage: dw.py estimate --type T --size S [--exclude SLUG]", file=sys.stderr)
        return 1
    xs = [t["usd"] for (proj, task), t in task_costs(read_rows()).items()
          if task != skip and t.get("type") == typ and t.get("size") == size]
    if len(xs) < MIN_TASKS:
        print(f"Expected cost: none yet ({len(xs)} past {typ}/{size} tasks; {MIN_TASKS} needed)")
    else:
        print(f"Expected cost: ${percentile(xs, 0.5):.2f} typical, up to ${percentile(xs, 0.8):.2f} "
              f"(from {len(xs)} past {typ}/{size} tasks, list prices; for the user, not a limit: "
              "do not cut work to meet it)")
    return 0


def table(title: str, groups: dict, limit: int = 12) -> list[str]:
    if not groups:
        return []
    lines = [f"\n{title}", "", "| | Cost | Sessions |", "|---|---:|---:|"]
    for k, (c, n) in sorted(groups.items(), key=lambda kv: -kv[1][0])[:limit]:
        lines.append(f"| {k or '(none)'} | ${c:.2f} | {n} |")
    return lines


def do_cost(args: list[str]) -> int:
    """A spend report over metrics.csv, in Markdown."""
    opts = dict(zip(args[::2], args[1::2]))
    try:
        days = int(opts.get("--days", "7"))
    except ValueError:
        print("usage: dw.py cost [--days N] [--project NAME] [--task SLUG]", file=sys.stderr)
        return 1
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days * 86400))
    latest = {r.get("session") or id(r): r for r in read_rows()}  # a session that ended twice: its last row
    rows = [r for r in latest.values() if r.get("ended", "") >= since
            and opts.get("--project", r.get("project")) == r.get("project")
            and opts.get("--task", r.get("task")) == r.get("task")]
    priced = [r for r in rows if usd(r, "cost_usd") is not None]
    if not rows:
        print(f"No sessions in the last {days} days in {metrics_file()}.")
        return 0
    main = sum(usd(r, "cost_usd") for r in priced)
    sub = sum(usd(r, "sub_cost_usd") or 0.0 for r in priced)
    out = [f"# Spend, last {days} days (list prices)", "",
           f"${main + sub:.2f} in {len(priced)} sessions: main sessions ${main:.2f}, subagents ${sub:.2f}."]
    if len(rows) > len(priced):
        out.append(f"{len(rows) - len(priced)} older sessions have no cost recorded (before plugin 0.4.8).")
    unpriced = sum(int(r.get("unpriced") or 0) for r in priced)
    if unpriced:
        out.append(f"{unpriced} replies were on a model missing from prices.json and are not counted.")
    def group(key) -> dict:
        g: dict = {}
        for r in priced:
            c, n = g.get(key(r), (0.0, 0))
            g[key(r)] = (c + usd(r, "cost_usd") + (usd(r, "sub_cost_usd") or 0.0), n + 1)
        return g
    out += table("## By project", group(lambda r: r.get("project", "")))
    out += table("## By task type and size", group(lambda r: f"{r.get('task_type') or '-'} / {r.get('task_size') or '-'}"))
    models: dict = {}
    for r in priced:
        for part in filter(None, (r.get("models_usd") or "").split(";")):
            k, _, v = part.partition("=")
            c, n = models.get(k, (0.0, 0))
            models[k] = (c + float(v or 0), n + 1)
    out += table("## By model (main and subagents)", models)
    tasks = task_costs(priced)
    if tasks:
        out += ["\n## Tasks: estimate against actual", "", "| Task | Type / size | Sessions | Expected | Actual |",
                "|---|---|---:|---:|---:|"]
        for (proj, task), t in sorted(tasks.items(), key=lambda kv: -kv[1]["usd"])[:15]:
            exp = f"${float(t['expected']):.2f}" if t.get("expected") else "-"
            out.append(f"| {proj}/{task} | {t.get('type', '-')} / {t.get('size', '-')} | {t['sessions']} | {exp} | ${t['usd']:.2f} |")
    print("\n".join(out))
    return 0


# ---------------------------------------------------------------- budget


class OrderedIds(dict):
    """A set that remembers insertion order, so the oldest ids can be dropped."""
    def __init__(self, ids=()):
        super().__init__((i, None) for i in ids)

    def add(self, i) -> None:
        self[i] = None

    def last(self, n: int) -> list:
        return list(self)[-n:]


def main_transcript(tp: str) -> Path:
    """A subagent's hook may be given its own transcript: the session's is two folders up."""
    p = Path(tp)
    return p.parent.parent.with_suffix(".jsonl") if p.parent.name == "subagents" else p


READ_CAP = 32 * 1024 * 1024


def private_dir(name: str) -> Path:
    """A folder of this user's own under the temp folder, which may be shared on Linux."""
    p = Path(tempfile.gettempdir()) / f"{name}-{os.getuid() if hasattr(os, 'getuid') else 'u'}"
    p.mkdir(mode=0o700, exist_ok=True)
    if hasattr(os, "getuid") and (p.is_symlink() or p.stat().st_uid != os.getuid()):
        raise OSError(f"{p} is not this user's folder")
    return p


class LockBusy(Exception):
    pass


def locked(path: Path, wait: float = 10.0):
    """An exclusive lock on `path` (created without following a link), waiting at most `wait`
    seconds before raising LockBusy; a no-op without fcntl."""
    fd = os.open(path, os.O_CREAT | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        import fcntl
    except ImportError:
        return os.fdopen(fd, "w")
    give_up = time.monotonic() + wait
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return os.fdopen(fd, "w")
        except OSError:
            if time.monotonic() >= give_up:
                os.close(fd)
                raise LockBusy(str(path))
            time.sleep(0.05)


def do_budget(d: dict, cfg: dict) -> None:
    """PreToolUse: count the task's spend and tell the user, never the model. Past sessions of the
    task come from metrics.csv; this session's transcripts are read from where the last call stopped."""
    b = cfg.get("budget") if isinstance(cfg.get("budget"), dict) else {}
    limit = float(b.get("taskUSD") or 0)
    tp = d.get("transcript_path")
    if limit <= 0 or not tp:
        return
    mt = main_transcript(tp)
    sid = d.get("session_id") or mt.stem
    sdir = private_dir("dev-workflow-budget")
    sf = sdir / (re.sub(r"[^\w.-]", "_", sid) + ".json")
    try:  # this session's subagents' hooks can run at the same time; never hold up the guard
        lock = locked(sf.with_suffix(".lock"), wait=2.0)
    except LockBusy:
        return
    with lock:
        try:
            st = json.loads(sf.read_text())
        except (OSError, ValueError):
            st = {"files": {}, "cost": 0.0, "handoff": "", "noticed": False, "asked": 0.0}
        hd = cfg.get("handoffDir") or "docs/handoff"
        for p in [mt, *sorted((mt.with_suffix("") / "subagents").glob("*.jsonl"))]:
            if not p.is_file():
                continue
            fs = st["files"].setdefault(str(p), {"off": 0, "seen": []})
            with open(p, "rb") as f:
                f.seek(fs["off"])
                data = f.read(READ_CAP)  # a long resumed session is caught up over several calls
            end = data.rfind(b"\n") + 1  # whole lines only: the last one may still be being written
            if not end:
                if len(data) == READ_CAP:  # one line longer than the cap: step past it
                    fs["off"] += len(data)
                continue
            m, seen = new_counts(), OrderedIds(fs["seen"])
            for line in data[:end].decode("utf-8", "replace").splitlines():
                count_line(m, line, seen, hd)
            fs["off"] += end
            fs["seen"] = seen.last(50)  # a reply's lines are written together: recent ids suffice
            st["cost"] += m["cost"]
            st["handoff"] = m["handoff"] or st["handoff"]
        task = Path(st["handoff"]).stem if st["handoff"] else ""
        if task and st.get("past_task") != task:
            proj = os.path.basename(cfg["_root"])
            st["past"] = sum(t["usd"] for (pj, tk), t in task_costs(
                [r for r in read_rows() if r.get("session") != sid]).items() if pj == proj and tk == task)
            st["past_task"] = task
        spent = st["cost"] + (st.get("past", 0.0) if task else 0.0)
        what = f"task {task}" if task else "this session (no handoff file yet)"
        msg = None
        if spent >= limit and spent >= st["asked"] + 0.1 * limit:
            st["asked"] = spent
            reason = (f"dev-workflow budget: {what} has used ${spent:.2f} of its ${limit:.2f} budget "
                      "(list prices). Allow to go on; you are asked again after each further 10%. To stop, "
                      "deny and tell Claude to hand off. Claude is not shown these numbers.")
            msg = {"systemMessage": reason, "hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}}
        elif spent >= limit * float(b.get("noticeAt", 0.8)) and not st["noticed"] and spent < limit:
            st["noticed"] = True
            msg = {"systemMessage": f"dev-workflow budget: {what} has used ${spent:.2f} of its "
                                    f"${limit:.2f} budget (list prices). You will be asked before it goes past."}
        tmp = sf.with_suffix(".tmp")
        tmp.write_text(json.dumps(st))
        os.replace(tmp, sf)
    if msg:
        emit(msg)


# ---------------------------------------------------------------- version


def installed_version() -> str:
    v = os.environ.get("DW_CLAUDE_VERSION")
    if v is None:
        try:
            v = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=4).stdout
        except (OSError, subprocess.SubprocessError):
            return ""
    m = re.search(r"\d+\.\d+\.\d+", v or "")
    return m.group(0) if m else ""


def do_version(d: dict, cfg: dict) -> None:
    """Remind once refreshDays have passed and the installed version differs. It repeats at
    each new session until /dev-workflow:refresh records a new check. Silent if `claude`
    is not on the hook's PATH."""
    f = Path(cfg["_root"]) / ".claude" / "dev-workflow.state.json"
    try:
        chk = json.loads(f.read_text()).get("checkedAgainst") or {}
    except (OSError, ValueError, AttributeError):
        return
    seen = chk.get("claudeCode")
    days = int(cfg.get("refreshDays", 30))
    if not seen or days <= 0:
        return
    try:
        age = (date.today() - date.fromisoformat(str(chk.get("date", "")))).days
    except ValueError:
        return
    if age < days:
        return
    now = installed_version()
    if now and now != seen:
        emit({"systemMessage": f"dev-workflow: Claude Code is now {now}; this project's workflow was last "
              f"checked against {seen}, {age} days ago. Run /dev-workflow:refresh to review what changed."})


# ----------------------------------------------------------------


def do_skill(args: list[str]) -> int:
    """Print the path of an installed plugin's skill file (or list its skills). Lets a task read
    one skill on demand while the plugin itself stays switched off and adds nothing to context."""
    if not args or not all(re.fullmatch(r"[\w.-]+", a) and ".." not in a for a in args[:2]):
        print("usage: dw.py skill <plugin> [<skill>]", file=sys.stderr)
        return 1
    try:
        plugins = json.loads((Path.home() / ".claude" / "plugins" / "installed_plugins.json").read_text())["plugins"]
    except (OSError, ValueError, KeyError):
        plugins = {}
    for key, installs in plugins.items():
        if key.split("@")[0] != args[0] or not installs:
            continue
        root = Path(installs[0].get("installPath", ""))
        if len(args) == 1:
            names = sorted(p.parent.name for p in root.glob("skills/*/SKILL.md"))
            print("\n".join(names))
            return 0 if names else 1
        f = root / "skills" / args[1] / "SKILL.md"
        if f.is_file():
            print(f)
            return 0
    print(f"not installed: {' '.join(args[:2])}", file=sys.stderr)
    return 1


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj))


def ensure_standards() -> None:
    """A plugin installed from the marketplace (without install.sh) still gets the standards file
    the skills read. Created only when missing: a copy the user edited is never replaced."""
    dst = Path(os.environ.get("DW_STANDARDS_FILE") or Path.home() / ".claude" / "dev-workflow" / "standards.md")
    if dst.exists():
        return
    src = Path(__file__).resolve().parents[1] / "standards" / "engineering.md"
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    tmp.write_text(src.read_text())
    os.replace(tmp, dst)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "version":
        try:
            ensure_standards()  # in every folder: setup runs before a project is opted in
        except Exception as e:
            print(f"dev-workflow: could not write the standards file: {e}", file=sys.stderr)
    if mode == "skill":
        sys.exit(do_skill(sys.argv[2:]))
    if mode in ("cost", "estimate", "models"):
        sys.exit({"cost": do_cost, "estimate": do_estimate, "models": do_models}[mode](sys.argv[2:]))
    try:
        d = json.load(sys.stdin)
    except ValueError:
        d = None
    cwd = d.get("cwd") if isinstance(d, dict) else None
    cfg = load_config(cwd or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if cfg is None:
        return
    try:
        if not isinstance(d, dict):
            raise ValueError("hook input is not a JSON object")
        {"trim": do_trim, "guard": do_guard, "nudge": do_nudge, "version": do_version,
         "metrics": do_metrics, "budget": do_budget}[mode](d, cfg)
    except SystemExit:
        raise
    except Exception as e:
        if mode == "guard":  # fail closed
            print(f"dev-workflow guard: blocked, hook error: {e}. Tell the user; do not work around it.",
                  file=sys.stderr)
            sys.exit(2)
        print(f"dev-workflow {mode}: hook error ignored: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
