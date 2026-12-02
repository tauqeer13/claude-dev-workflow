"""Tests for plugin/hooks/dw.py. Run: python3 -m pytest -q tests (or python3 tests/test_dw.py)."""

import csv
import os
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DW = Path(__file__).resolve().parents[1] / "plugin" / "hooks" / "dw.py"


def run(mode, payload, cwd):
    payload.setdefault("cwd", str(cwd))
    p = subprocess.run([sys.executable, str(DW), mode], input=json.dumps(payload),
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def project(opt_in=True, cfg=None):
    d = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
    if opt_in:
        (d / ".claude").mkdir()
        (d / ".claude" / "dev-workflow.json").write_text(json.dumps(cfg or {}))
    return d


def long_pytest():
    lines = [f"tests/test_x.py::test_{i} PASSED" for i in range(300)]
    lines[120] = "tests/test_x.py::test_120 FAILED"
    lines += ["E       AssertionError: 1 != 2", "=== 1 failed, 299 passed in 2.1s ==="]
    return "\n".join(lines)


def test_noop_without_marker():
    d = project(opt_in=False)
    for mode, pl in [
        ("trim", {"tool_input": {"command": "pytest"}, "tool_response": {"stdout": long_pytest()}}),
        ("guard", {"tool_name": "Bash", "tool_input": {"command": "git push --force"}}),
        ("guard", {"tool_name": "Read", "tool_input": {"file_path": ".env"}}),
    ]:
        assert run(mode, pl, d) == (0, "", "")


def test_trim_keeps_failures_and_summary():
    d = project()
    rc, out, _ = run("trim", {"tool_use_id": "t1", "tool_input": {"command": "uv run pytest -v"},
                               "tool_response": {"stdout": long_pytest(), "stderr": "", "interrupted": False}}, d)
    assert rc == 0
    new = json.loads(out)["hookSpecificOutput"]["updatedToolOutput"]
    s = new["stdout"]
    assert "test_120 FAILED" in s and "AssertionError" in s and "1 failed, 299 passed" in s
    assert len(s.splitlines()) <= 62
    assert new["interrupted"] is False  # shape preserved
    assert "grep or tail it; do not read it whole" in s  # the log is not an invitation
    full = s.split("Full output: ")[1].split(" (")[0]
    assert Path(full).read_text().count("\n") >= 300


def test_trim_leaves_short_and_non_test_output():
    d = project()
    assert run("trim", {"tool_input": {"command": "pytest"}, "tool_response": {"stdout": "ok\n1 passed"}}, d)[1] == ""
    assert run("trim", {"tool_input": {"command": "cat big.txt"}, "tool_response": {"stdout": long_pytest()}}, d)[1] == ""


def test_trim_only_in_command_position():
    d = project()
    big = {"stdout": long_pytest()}
    for cmd in ["cat src/go/x.txt", "grep -rn foo tests/jest/", "git log --grep make", "go run .",
                "cargo run", "make deploy", "npm install", "sed -n 1,400p pytest.ini"]:
        assert run("trim", {"tool_input": {"command": cmd}, "tool_response": big}, d)[1] == "", cmd
    for cmd in ["uv run pytest -q", "cd a && python -m pytest", ".venv/bin/pytest", "npx jest",
                "npm run test", "pnpm -C web lint", "go test ./...", "cargo test", "make check",
                "FOO=1 uvx ruff check .", "yarn test:unit"]:
        assert run("trim", {"tool_use_id": "x", "tool_input": {"command": cmd}, "tool_response": big}, d)[1], cmd


def test_trim_disabled():
    d = project(cfg={"trim": {"enabled": False}})
    assert run("trim", {"tool_input": {"command": "pytest"}, "tool_response": {"stdout": long_pytest()}}, d)[1] == ""


def blocked(cmd, d):
    rc, _, err = run("guard", {"tool_name": "Bash", "tool_input": {"command": cmd}}, d)
    return rc == 2, err


def test_guard_git():
    d = project()
    assert blocked("git push --force origin feat", d)[0]
    assert blocked("git push origin +feat", d)[0]
    assert blocked("git commit --no-verify -m x", d)[0]
    assert blocked("git push origin main", d)[0]
    assert blocked("git push origin HEAD", d)[0]  # on main
    assert blocked("git push", d)[0]  # current branch is main
    assert blocked("cd x && git -C . push origin feat:main", d)[0]
    assert not blocked("git push -u origin feat", d)[0]
    assert not blocked("git push --force-with-lease origin feat", d)[0]
    assert not blocked("git status", d)[0]


def workspace(cfg):
    """A root folder that is not a repository, holding child repositories."""
    root = Path(tempfile.mkdtemp())
    (root / ".claude").mkdir()
    for name in ("frontend", "backend", "vendor-lib"):
        subprocess.run(["git", "init", "-q", "-b", "main", str(root / name)], check=True)
    (root / ".claude" / "dev-workflow.json").write_text(json.dumps(cfg))
    return root


def test_guard_workspace_child_repos():
    root = workspace({"repos": {
        "backend": {"protectedBranches": ["main", "dev"]},
        "frontend": {"allowPushTo": ["main"]},
        "vendor-lib": {"readOnly": True},
    }})
    # the branch that counts is the child repository's, not the root's
    assert blocked("git -C backend push", root)[0]
    assert blocked("cd backend && git push", root)[0]
    assert blocked("cd backend && git push origin dev", root)[0]  # per-repository protected branch
    assert not blocked("git -C backend push -u origin feat", root)[0]  # control
    assert not blocked("git -C frontend push", root)[0]  # per-repository allowPushTo
    # a repository with no entry falls back to the workspace defaults
    root2 = workspace({})
    assert blocked("git -C backend push", root2)[0]
    assert blocked("cd frontend && git push origin HEAD", root2)[0]
    assert not blocked("git -C backend status", root2)[0]  # control
    # a read-only repository takes no commits, pushes or edits
    rc, err = blocked("git -C vendor-lib push -u origin feat", root)
    assert rc and "read-only" in err
    assert blocked("cd vendor-lib && git commit -m x", root)[0]
    assert not blocked("git -C vendor-lib status", root)[0]  # control: reading is fine
    assert not blocked("git -C vendor-lib pull", root)[0]  # control: updating the reference is fine

    def edit(path):
        return run("guard", {"tool_name": "Edit", "tool_input": {"file_path": path, "new_string": "x"}}, root)[0]

    assert edit(str(root / "vendor-lib" / "a.py")) == 2
    assert edit("vendor-lib/src/a.py") == 2
    assert edit(str(root / "backend" / "a.py")) == 0  # control
    assert run("guard", {"tool_name": "Read", "tool_input": {"file_path": "vendor-lib/a.py"}}, root)[0] == 0


def test_guard_allow_push_to():
    d = project(cfg={"allowPushTo": ["main"]})
    assert not blocked("git push origin main", d)[0]


def test_guard_secrets():
    d = project()
    assert blocked("cat .env", d)[0]
    assert blocked("source config/.env.local && run", d)[0]
    assert not blocked("cat .env.example", d)[0]
    for path in [".env", "a/.env.production", "~/.ssh/id_rsa", "k.pem"]:
        assert run("guard", {"tool_name": "Read", "tool_input": {"file_path": path}}, d)[0] == 2
    assert run("guard", {"tool_name": "Read", "tool_input": {"file_path": "src/env.py"}}, d)[0] == 0
    key = "ghp_" + "a" * 36
    assert run("guard", {"tool_name": "Write", "tool_input": {"file_path": "x.py", "content": f"T='{key}'"}}, d)[0] == 2
    assert run("guard", {"tool_name": "Edit", "tool_input": {"file_path": "x.py", "new_string": "T=os.environ['T']"}}, d)[0] == 0


def test_nudge():
    d = project(cfg={"clearNudgeKB": 1})
    t = d / "t.jsonl"
    t.write_text("x" * 3000)
    pl = {"session_id": "s-nudge-test", "transcript_path": str(t)}
    Path(tempfile.gettempdir(), "dev-workflow-nudge", "s-nudge-test").unlink(missing_ok=True)
    out = run("nudge", dict(pl), d)[1]
    assert "/clear" in json.loads(out)["systemMessage"]
    assert run("nudge", dict(pl), d)[1] == ""  # once until it doubles


def test_guard_secret_names_and_extra_patterns():
    d = project(cfg={"secretFiles": ["config/prod-*.yaml"]})

    def read(path):
        return run("guard", {"tool_name": "Read", "tool_input": {"file_path": path}}, d)[0]

    for path in ["secrets.env", "infra/app.env", "secrets.env.backup-20260825", "config/prod-db.yaml"]:
        assert read(path) == 2, path
    for path in ["src/env.py", "docs/environment.md", "config/dev-db.yaml", "app.env.example"]:
        assert read(path) == 0, path  # controls
    assert blocked("cat secrets.env.back", d)[0]
    assert blocked("cat config/prod-db.yaml", d)[0]
    assert not blocked("cat config/dev-db.yaml", d)[0]  # control


def test_guard_secret_allow():
    d = project(cfg={"secretAllow": ["web/.env.local"]})
    assert not blocked("cp web/.env.local build/.env.local", d)[0]  # the owner allowed this one file
    assert run("guard", {"tool_name": "Read", "tool_input": {"file_path": "web/.env.local"}}, d)[0] == 0
    assert blocked("cat web/.env.production", d)[0]  # control: other secrets files stay blocked
    assert blocked("cat api/.env.local", d)[0]  # control: same name elsewhere stays blocked
    assert blocked("cat web/.env.local api/.env.production", d)[0]  # an allowed file does not waive others
    assert blocked("cp api/.env.production web/.env.local", d)[0]  # nor a blocked source
    d2 = project()
    assert blocked("cp web/.env.local build/.env.local", d2)[0]  # control: blocked without the setting


def test_guard_copy_destination_is_not_a_read():
    d = project()
    assert not blocked("cp infra.env.example infra.env", d)[0]  # creating an env file from its example
    assert not blocked("cp conf/app.env.example conf/app.env", d)[0]
    assert not blocked("cp infra.env.example infra.env    # set the profile here", d)[0]  # trailing comment
    assert blocked("cp infra.env /tmp/x", d)[0]  # control: a secrets file as the source is a read
    assert blocked("cp infra.env backup.env", d)[0]
    assert blocked("cat infra.env", d)[0]


def test_guard_protected_remotes():
    root = workspace({"repos": {"backend": {"protectedBranches": ["dev"], "protectedRemotes": ["upstream"]}}})
    assert blocked("git -C backend push upstream dev", root)[0]
    assert not blocked("git -C backend push origin dev", root)[0]  # the owner's fork is not protected
    assert not blocked("git -C backend push upstream feat", root)[0]  # control: other branch
    assert blocked("git -C backend push --force origin dev", root)[0]  # force push is refused on any remote


def test_guard_reader_wrappers():
    d = project()
    assert blocked("sudo cat .env", d)[0]
    assert blocked("base64 .env", d)[0]
    assert blocked("command cat a/.env.local", d)[0]
    assert not blocked("sudo ls", d)[0]  # control: the wrapper alone is not blocked
    assert blocked("sudo -u root cat config/.env.local", d)[0]
    assert blocked("xargs cat .env", d)[0]
    assert blocked("sudo git push --force origin feat", d)[0]
    assert blocked("time -p git push --force origin feat", d)[0]
    assert blocked("env FOO=1 git push origin main", d)[0]
    assert not blocked("sudo -u root git status", d)[0]  # control
    assert not blocked("env FOO=1 git push -u origin feat", d)[0]  # control


def test_guard_protected_paths():
    d = project(cfg={"protectedPaths": [".claude/settings*.json", ".github/workflows/*"]})

    def edit(path):
        return run("guard", {"tool_name": "Edit", "tool_input": {"file_path": path, "new_string": "x"}}, d)

    rc, _, err = edit(str(d / ".claude" / "settings.json"))
    assert rc == 2 and "protected" in err
    assert edit(".github/workflows/ci.yml")[0] == 2
    assert edit("src/app.py")[0] == 0  # control
    assert run("guard", {"tool_name": "Read", "tool_input": {"file_path": ".claude/settings.json"}}, d)[0] == 0
    # a protected name that is a symlink is still protected, and so is its target
    (d / "AGENTS.md").write_text("x")
    (d / "CLAUDE.md").symlink_to(d / "AGENTS.md")
    d3 = project(cfg={"protectedPaths": ["CLAUDE.md"]})
    (d3 / "AGENTS.md").write_text("x")
    (d3 / "CLAUDE.md").symlink_to(d3 / "AGENTS.md")
    assert run("guard", {"tool_name": "Edit", "tool_input": {"file_path": "CLAUDE.md", "new_string": "x"}}, d3)[0] == 2
    assert run("guard", {"tool_name": "Edit", "tool_input": {"file_path": "docs/../CLAUDE.md", "new_string": "x"}}, d3)[0] == 2
    assert run("guard", {"tool_name": "Edit", "tool_input": {"file_path": "README.md", "new_string": "x"}}, d3)[0] == 0
    if sys.platform == "darwin":  # case-insensitive filesystem
        assert run("guard", {"tool_name": "Edit", "tool_input": {"file_path": "claude.md", "new_string": "x"}}, d3)[0] == 2
    d2 = project()  # control: no protectedPaths configured
    assert run("guard", {"tool_name": "Edit", "tool_input": {"file_path": ".claude/settings.json", "new_string": "x"}}, d2)[0] == 0


def test_guard_fails_closed_trim_fails_open():
    d = project()
    for bad in ["not json", "[1, 2]"]:
        p = subprocess.run([sys.executable, str(DW), "guard"], input=bad, capture_output=True, text=True, cwd=d)
        assert p.returncode == 2 and "hook error" in p.stderr
        p = subprocess.run([sys.executable, str(DW), "trim"], input=bad, capture_output=True, text=True, cwd=d)
        assert p.returncode == 0
    # an internal error inside the guard blocks too
    rc, _, err = run("guard", {"tool_name": "Edit", "tool_input": {"file_path": "x.py", "edits": [1]}}, d)
    assert rc == 2 and "hook error" in err
    # control: without opt-in a bad payload does nothing
    d2 = project(opt_in=False)
    p = subprocess.run([sys.executable, str(DW), "guard"], input="not json", capture_output=True, text=True, cwd=d2)
    assert p.returncode == 0


def version_msg(d, installed):
    import os
    env = dict(os.environ, DW_CLAUDE_VERSION=installed,  # never touch the real home folder
               DW_STANDARDS_FILE=str(Path(tempfile.mkdtemp()) / "standards.md"))
    p = subprocess.run([sys.executable, str(DW), "version"], input=json.dumps({"cwd": str(d)}),
                       capture_output=True, text=True, env=env)
    assert p.returncode == 0
    return p.stdout


def test_version_reminder():
    d = project()
    state = d / ".claude" / "dev-workflow.state.json"
    assert version_msg(d, "2.2.0") == ""  # no state file yet: silent
    state.write_text(json.dumps({"checkedAgainst": {"claudeCode": "2.1.332", "date": "2020-01-01"}}))
    assert "/dev-workflow:refresh" in json.loads(version_msg(d, "2.2.0 (Claude Code)"))["systemMessage"]
    assert version_msg(d, "2.1.332") == ""  # control: same version, no reminder
    from datetime import date
    state.write_text(json.dumps({"checkedAgainst": {"claudeCode": "2.1.332", "date": date.today().isoformat()}}))
    assert version_msg(d, "2.2.0") == ""  # control: checked today, not due
    state.write_text("not json")
    assert version_msg(d, "2.2.0") == ""  # fails open


def test_hooks_file_names_current_tools():
    hooks = json.loads((DW.parent / "hooks.json").read_text())
    assert "MultiEdit" not in hooks["hooks"]["PreToolUse"][0]["matcher"]


def test_template_denies_secrets_at_any_depth():
    s = json.loads((DW.parents[1] / "template" / ".claude" / "settings.json").read_text())
    deny = s["permissions"]["deny"]
    assert "Read(**/.env)" in deny and "Read(**/.env.*)" in deny
    assert not any(r.startswith("Read(./.env") for r in deny)


def test_skill_resolver_finds_installed_plugin_skills():
    """`dw.py skill <plugin> <skill>` prints the path of an installed plugin's skill file, so a
    task can read it on demand while the plugin stays switched off."""
    import os
    home = Path(tempfile.mkdtemp())
    inst = home / ".claude" / "plugins" / "cache" / "m" / "engineering" / "1.0"
    (inst / "skills" / "debug").mkdir(parents=True)
    (inst / "skills" / "debug" / "SKILL.md").write_text("---\nname: debug\n---\nbody")
    (home / ".claude" / "plugins" / "installed_plugins.json").write_text(json.dumps(
        {"plugins": {"engineering@m": [{"installPath": str(inst)}]}}))
    env = dict(os.environ, HOME=str(home))

    def resolve(*a):
        p = subprocess.run([sys.executable, str(DW), "skill", *a], capture_output=True, text=True, env=env)
        return p.returncode, p.stdout.strip()

    rc, out = resolve("engineering", "debug")
    assert rc == 0 and out == str(inst / "skills" / "debug" / "SKILL.md")
    assert resolve("engineering", "nope")[0] == 1  # control: unknown skill
    assert resolve("design", "debug")[0] == 1  # control: plugin not installed
    assert resolve("engineering", "../../x")[0] == 1  # names only, no paths
    rc, out = resolve("engineering")
    assert rc == 0 and out.split() == ["debug"]  # lists the plugin's skills


def test_only_the_router_is_model_invocable():
    """One skill description in every turn, not eleven: only `go` may be started by the model."""
    skills = DW.parents[1] / "skills"
    for d in sorted(p for p in skills.iterdir() if p.is_dir()):
        front = (d / "SKILL.md").read_text().split("\n---", 1)[0]
        user_only = "disable-model-invocation: true" in front
        assert user_only == (d.name != "go"), d.name
    front = (skills / "go" / "SKILL.md").read_text().split("\n---", 1)[0]
    desc = [line for line in front.splitlines() if line.startswith("description:")][0]
    assert len(desc) < 520, len(desc)  # the always-loaded cost stays small
    lean = (DW.parents[2] / "global" / "CLAUDE.lean.md").read_text()
    assert "dev-workflow.json" in lean and "`go`" in lean


def test_paste_in_prompt_is_current():
    root = DW.parents[2]
    p = subprocess.run([sys.executable, str(root / "scripts" / "build_prompt.py"), "--check"],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr


ROOT = DW.parents[2]


def models_rows():
    """The Models table in the project template, as {work: (agent, model)}."""
    text = (ROOT / "plugin" / "template" / "CLAUDE.md").read_text().split("## Models", 1)[1]
    rows = [r.strip("|").split("|") for r in text.splitlines() if r.startswith("| ") and "---" not in r]
    return {w.strip(): (a.strip(), m.strip()) for w, a, m in rows[1:]}


def test_main_session_defaults_to_sonnet():
    """Policy: the main session (orchestration, chores) runs on Sonnet; development goes to agents."""
    install = (ROOT / "install.sh").read_text()
    assert 's.setdefault("model", "sonnet")' in install and '"opus"' not in install
    assert "`model: sonnet`" in (ROOT / "README.md").read_text()
    rows = models_rows()
    main = {w: m for w, (a, m) in rows.items() if "main session" in a}
    assert main and all(m.startswith("Sonnet") for m in main.values()), rows
    assert not any("mplementation" in w for w in main), rows  # development goes to the builder



def test_no_builtin_advisor_for_routine_steps():
    """Policy: Fable only for architecture decisions, so the per-task advisor tool stays off."""
    lean = (ROOT / "global" / "CLAUDE.lean.md").read_text()
    assert "advisor tool" in lean and "dev-workflow:architect" in lean
    assert "advisor tool off" in (ROOT / "plugin" / "skills" / "setup" / "stages" / "1-discover.md").read_text()
    assert "advisorModel" not in (ROOT / "install.sh").read_text()



def test_review_is_capped_at_two_rounds():
    skills = ROOT / "plugin" / "skills"
    review = (skills / "review" / "SKILL.md").read_text()
    assert "at most 2 review rounds" in review and "`paused`" in review
    assert "review again. Any code change after a review needs a new review" not in review
    go = (skills / "go" / "SKILL.md").read_text()
    assert "the second review round fails" in go and "Fix real findings and review again." not in go
    assert "once more after fixes" in (ROOT / "plugin" / "agents" / "reviewer.md").read_text()



POLICY = {  # owner, 2026-11-29: effort medium on every model
    "scout": "haiku", "builder": "sonnet", "reviewer": "opus", "advisor": "opus", "architect": "fable"}


def frontmatter(path):
    head = path.read_text().split("\n---", 1)[0]
    return dict(line.split(": ", 1) for line in head.splitlines()[1:] if ": " in line)


def test_agent_models_match_policy():
    agents = ROOT / "plugin" / "agents"
    found = {p.stem: frontmatter(p) for p in agents.glob("*.md")}
    assert {a: f["model"] for a, f in found.items()} == POLICY
    assert all(f["effort"] == "medium" for f in found.values()), found
    for a in ("advisor", "architect", "reviewer"):  # advice and review never edit
        assert "Edit" not in found[a].get("tools", "Edit") and "Write" not in found[a]["tools"], a
    assert "Architecture decisions only" in found["architect"]["description"]


def test_docs_name_the_policy_models():
    """README, the template and the skills route work as the agents' frontmatter does."""
    readme = (ROOT / "README.md").read_text()
    for agent, model in POLICY.items():
        assert f"`{agent}` {model.capitalize()}" in readme, agent
    rows = models_rows()
    for agent, model in POLICY.items():
        assert any(f"dev-workflow:{agent}`" in a and m.startswith(model.capitalize())
                   for a, m in rows.values()), (agent, rows)
    # the review that gives the verdict stays on Opus; Sonnet only cross-checks beside it
    review = " ".join((ROOT / "plugin" / "skills" / "review" / "SKILL.md").read_text().split())
    assert "the `review` model (Opus by default)" in review and "The verdict is the main reviewer's" in review
    assert "second `dev-workflow:reviewer` in the same message with the `crossCheck` model (Sonnet by default" in review


def test_review_is_independent_of_the_builder():
    review = " ".join((ROOT / "plugin" / "skills" / "review" / "SKILL.md").read_text().split())
    assert "word for word" in review and "never dismiss a finding on your own judgment" in review
    agent = " ".join((ROOT / "plugin" / "agents" / "reviewer.md").read_text().split())
    assert "Ignore the builder's `Notes`" in agent and "run the named tests yourself" in agent


def test_hooks_use_exec_form_and_the_guard_blocks_on_failure():
    hooks = json.loads((DW.parent / "hooks.json").read_text())["hooks"]
    every = [h for groups in hooks.values() for g in groups for h in g["hooks"]]
    assert all(h["command"] == "python3" and h["args"][0].endswith("/hooks/dw.py") for h in every)
    assert [h["args"][1] for h in every if h.get("onFailure") == "block"] == ["guard"]


def test_plugin_changes_bump_the_version():
    """`claude plugin update` keeps the cached copy while the version is unchanged, so every
    change under plugin/ must come with a higher version in plugin.json."""
    def git(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True,
                              check=True).stdout
    manifest = "plugin/.claude-plugin/plugin.json"
    if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", "HEAD"],
                      capture_output=True).returncode:
        return  # no history yet (a fresh export): nothing to compare against
    ver = lambda text: tuple(int(x) for x in json.loads(text)["version"].split("."))
    now, head = ver((ROOT / manifest).read_text()), ver(git("show", f"HEAD:{manifest}"))
    assert now >= head, (now, head)
    if now > head:
        return  # bumped in the pending change
    since = git("log", "-1", "--format=%H", "-G", '"version"', "--", manifest).strip()
    changed = git("diff", "--name-only", since, "--", "plugin").split()
    changed += git("ls-files", "--others", "--exclude-standard", "plugin").split()
    assert not changed, f"plugin/ changed since version {head} was set; bump {manifest}: {changed}"



def test_small_token_rules():
    skills = ROOT / "plugin" / "skills"
    build = (skills / "build" / "SKILL.md").read_text()
    assert "run the project's test command once" not in build and "git diff --stat" in build
    assert "only the tests named" in (ROOT / "plugin" / "agents" / "reviewer.md").read_text()
    env = json.loads((ROOT / "plugin" / "template" / ".claude" / "settings.json").read_text())["env"]
    assert int(env["BASH_MAX_OUTPUT_LENGTH"]) <= 6000
    finish = (skills / "finish" / "SKILL.md").read_text()
    assert finish.index("Status to `done`") < finish.index("Commit on the task branch")


def test_settings_are_written_atomically():
    for f in ("install.sh", "private/vercel-per-project.sh", "private/trim-skills.py"):
        if not (ROOT / f).exists():
            continue  # private/ is not exported to the public repo
        text = (ROOT / f).read_text()
        assert 'open(S, "w")' not in text and 'open(g, "w")' not in text and 'open(f, "w")' not in text, f
        assert "os.replace" in text, f



STANDARDS = "~/.claude/dev-workflow/standards.md"


def test_engineering_standards_apply_everywhere():
    """The owner's engineering and certification standards: one file, read on demand, named by the
    lean block (every project) and by the steps that plan, build, review and finish a change."""
    std = (ROOT / "plugin" / "standards" / "engineering.md").read_text()
    for must in ("OWASP ASVS", "ISO/IEC 42001", "WCAG", "SLSA", "audit_logs", "## Mandatory Workflow"):
        assert must in std, must
    assert "plugin/standards/engineering.md" in (ROOT / "install.sh").read_text()
    lean = (ROOT / "global" / "CLAUDE.lean.md").read_text()
    assert STANDARDS in lean and len(lean.encode()) < 2200  # a pointer, not the text: every session pays for it
    skills = ROOT / "plugin" / "skills"
    plan = (skills / "plan" / "SKILL.md").read_text()
    assert STANDARDS in plan and "`Standards`" in plan
    assert STANDARDS in (ROOT / "plugin" / "agents" / "reviewer.md").read_text()
    assert STANDARDS in (ROOT / "plugin" / "agents" / "builder.md").read_text()
    assert "compliance" in (skills / "finish" / "SKILL.md").read_text()
    go = (skills / "go" / "SKILL.md").read_text()
    assert "engineering standards" in go.split("taskWorkflow", 1)[1].split("## A task", 1)[0]



def test_certification_readiness_audit():
    skills = ROOT / "plugin" / "skills"
    audit = (skills / "audit" / "SKILL.md").read_text()
    for must in ("gitleaks", "--redact", "semgrep", "osv-scanner", "syft", "trivy", "zap-baseline.py",
                 "standards.md", "controls.md", "Ready", "never production"):
        assert must in audit, must
    assert "zap-full-scan" not in audit.replace("never `zap-full-scan`", "")  # passive only
    controls = (skills / "audit" / "controls.md").read_text()
    for must in [f"CC{i}" for i in range(1, 10)] + ["Annex A", "ISO/IEC 42001", "WCAG", "ASVS", "SLSA"]:
        assert must in controls, must
    go = (skills / "go" / "SKILL.md").read_text()
    assert "../audit/SKILL.md" in go
    assert "audit brief" in (ROOT / "plugin" / "agents" / "reviewer.md").read_text()


def test_audit_asks_when_run_bare():
    """`/dev-workflow:audit` alone asks which standards (with All) and whether to scan an app."""
    audit = (ROOT / "plugin" / "skills" / "audit" / "SKILL.md").read_text()
    head = audit.split("## 1.")[0]
    assert "AskUserQuestion" in head and "`$ARGUMENTS` is empty" in head
    for must in ("All standards", "SOC 2", "ISO 27001", "OWASP ASVS", "WCAG", "ISO 42001", "SLSA",
                 "multiSelect", "running app"):
        assert must in head, must
    assert "skip the questions" in head  # shortcuts such as `soc2` still work


def test_rules_keep_their_limits():
    """Reuse-first and caller searches stay bounded, and failed attempts are recorded."""
    def text(rel):
        return " ".join((ROOT / "plugin" / rel).read_text().split())
    builder = text("agents/builder.md")
    assert "outside the listed files, do not edit it" in builder
    assert "never drops validation at trust boundaries" in builder
    reviewer = text("agents/reviewer.md")
    assert "That alone is not a FAIL" in reviewer
    assert "not whole files" in reviewer
    assert "add the heading if missing" in text("skills/build/SKILL.md")


def test_only_straightforward_tasks_build_on_sonnet():
    """Owner, 2026-11-30: standard and hard build on Opus, and the handoff records who built."""
    build = " ".join((ROOT / "plugin" / "skills" / "build" / "SKILL.md").read_text().split())
    assert "`build.<size>` (by default Sonnet for `straightforward`, Opus for `standard` and `hard`)" in build
    assert "`Built-by`" in build
    rows = models_rows()
    assert rows["Implementation and tests, tasks sized straightforward (`build.straightforward`)"][1] == "Sonnet"
    assert any("standard or hard" in w and m == "Opus" for w, (a, m) in rows.items())


def test_departments_stay_within_budget():
    """Resting descriptions stay under ~1,200 tokens whatever the
    department count, a playbook stays under 1.5 KB, and departments load only on demand."""
    plugin = ROOT / "plugin"
    resting = sum(len(frontmatter(p).get("description", ""))
                  for p in [*plugin.glob("skills/*/SKILL.md"), *plugin.glob("agents/*.md")])
    assert resting <= 4800, resting  # ~4 characters a token
    deps = plugin / "departments"
    assert not list(deps.rglob("SKILL.md")) and not (deps / "agents").exists()
    listed = re.findall(r"^- (\w[\w-]*): .+`(\S+/playbook\.md)`$", (deps / "index.md").read_text(), re.M)
    folders = sorted(p.parent.name for p in deps.glob("*/playbook.md"))
    assert sorted(n for n, _ in listed) == folders and "engineering" in folders, (listed, folders)
    for name, rel in listed:
        assert rel == f"{name}/playbook.md", rel
        size = len((deps / rel).read_bytes())
        assert size <= 1536, (name, size)


def test_engineering_rules_live_in_the_playbook():
    """Slice 1 moved the builder's method into the engineering playbook; nothing was lost."""
    def text(rel):
        return " ".join((ROOT / "plugin" / rel).read_text().split())
    playbook = text("departments/engineering/playbook.md")
    for rule in ("use what already does the job", "find every caller of what you change",
                 "smallest change that passes", "No refactors outside scope",
                 "failing test that reproduces it", "Done when"):
        assert rule in playbook, rule
    builder = text("agents/builder.md")
    for floor in ("reuse what already does the job", "shared cause once",  # works with no playbook
                  "smallest change that passes", "no refactors outside scope", "failure cases"):
        assert floor in builder, floor
    assert "naming the playbooks" in text("skills/review/SKILL.md")  # every builder start passes them
    assert "`Departments`" in text("skills/plan/SKILL.md")
    assert "../../departments/<name>/playbook.md" in text("skills/build/SKILL.md")


def test_review_gate_drops_unproved_findings():
    """Slice 2: the reviewer reports only findings that pass the pre-report gate."""
    reviewer = " ".join((ROOT / "plugin" / "agents" / "reviewer.md").read_text().split())
    for rule in ("cites the exact `file:line`", "names a concrete failure", "grepped the callers",
                 "severity is defended", "Zero findings is a valid result", "Not findings: style"):
        assert rule in reviewer, rule
    assert "`Done when` items a diff can show" in reviewer
    assert "an acceptance criterion unmet or not proved by a test" in reviewer  # stays a blocker
    assert "left unmet or unproved" in reviewer and "needs no caller" in reviewer
    review = " ".join((ROOT / "plugin" / "skills" / "review" / "SKILL.md").read_text().split())
    assert "the full paths of the playbooks under the handoff's `Departments`" in review
    qa = (ROOT / "plugin" / "departments" / "qa" / "playbook.md").read_text()
    assert "regression test" in qa and "never retried until green" in qa


def test_setup_proposes_departments_from_signals():
    """Slice 3: setup maps files found to departments, asks once, writes `departments`."""
    deps = ROOT / "plugin" / "departments"
    signals = (deps / "signals.md").read_text()
    rows = dict(re.findall(r"^\| (\w+) \| (.+) \|$", signals, re.M))
    rows.pop("Department", None)
    listed = re.findall(r"^- (\w[\w-]*): ", (deps / "index.md").read_text(), re.M)
    assert set(listed) <= set(rows) and "engineering" in rows, (listed, rows)
    assert "at most the top four" in signals
    discover = " ".join((ROOT / "plugin" / "skills" / "setup" / "stages" / "1-discover.md").read_text().split())
    assert "`departments/signals.md`" in discover and "| 8 Departments |" in discover
    build = " ".join((ROOT / "plugin" / "skills" / "setup" / "stages" / "2-build.md").read_text().split())
    assert "`departments` (the ones confirmed in round 8" in build
    cfg = json.loads((ROOT / "plugin" / "template" / ".claude" / "dev-workflow.json").read_text())
    assert cfg["departments"] == ["engineering"]  # sync knows the key, so it is not "unknown"
    plan = " ".join((ROOT / "plugin" / "skills" / "plan" / "SKILL.md").read_text().split())
    assert "only those in the project's `departments` list" in plan
    prompt = (ROOT / "SETUP_PROMPT.md").read_text()
    assert "# Department signals" in prompt
    assert "departments/signals.md" not in prompt and "index.md" not in prompt  # self-contained


def test_devops_playbook_covers_release_and_incidents():
    """Slice 4: the DevOps playbook; release reads it; the live step stays the user's."""
    devops = " ".join((ROOT / "plugin" / "departments" / "devops" / "playbook.md").read_text().split())
    for rule in ("names its rollback", "Pin versions", "least access", "stop the harm (roll back",
                 "then a `bug` task for the root cause", "SHA-256 checksums",
                 "expected monthly cost", "live step stays with the user"):
        assert rule in devops, rule
    release = " ".join((ROOT / "plugin" / "skills" / "release" / "SKILL.md").read_text().split())
    assert "`../../departments/devops/playbook.md`" in release
    front = (ROOT / "plugin" / "skills" / "release" / "SKILL.md").read_text().split("\n---", 1)[0]
    assert "disable-model-invocation: true" in front  # still user-typed


def test_departments_cover_the_audited_roles():
    """Slice 4b, owner 2026-12-03: as many departments as are useful, each with signals."""
    deps = ROOT / "plugin" / "departments"
    have = {p.parent.name for p in deps.glob("*/playbook.md")}
    want = {"engineering", "qa", "devops", "api", "database", "frontend", "mobile", "performance",
            "privacy", "payments", "i18n", "docs", "ai"}
    assert want <= have, want - have
    signals = (deps / "signals.md").read_text()
    for name in have:
        assert f"| {name} |" in signals, name
    for name in have:  # every playbook has the three parts the plan and reviewer rely on
        text = (deps / name / "playbook.md").read_text()
        assert "Applies to:" in text and "Checklist:" in text and "Done when:" in text, name
    reviewer = " ".join((ROOT / "plugin" / "agents" / "reviewer.md").read_text().split())
    assert "an error swallowed without a logged reason" in reviewer
    review = " ".join((ROOT / "plugin" / "skills" / "review" / "SKILL.md").read_text().split())
    assert "`Departments` include `security`, `privacy`, `payments` or `ai`" in review


def test_design_product_security_playbooks():
    """Slices 5 and 6: design (gate, accessibility), product (read by spec), security (read by audit)."""
    deps = ROOT / "plugin" / "departments"
    design = " ".join((deps / "design" / "playbook.md").read_text().split())
    for rule in ("WCAG 2.2 AA", "4.5:1", "24 by 24 px", "400% zoom", "Judge the built screen"):
        assert rule in design, rule
    product = " ".join((deps / "product" / "playbook.md").read_text().split())
    assert "Ask why" in product and "show the query" in product
    security = " ".join((deps / "security" / "playbook.md").read_text().split())
    assert "PKCE" in security and "wrong tenant" in security
    spec = " ".join((ROOT / "plugin" / "skills" / "spec" / "SKILL.md").read_text().split())
    assert "`../../departments/product/playbook.md`" in spec
    audit = " ".join((ROOT / "plugin" / "skills" / "audit" / "SKILL.md").read_text().split())
    assert "`../../departments/security/playbook.md`" in audit


def test_metrics_row_per_session():
    """Slice 7: one CSV row per session, outside the repo, numbers only."""
    d = project()
    tp = d / "t.jsonl"
    lines = [
        {"type": "user", "message": {"role": "user", "content": "build the thing secret-words"}},
        {"type": "assistant", "message": {"model": "claude-sonnet-x", "usage": {
            "input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100,
            "cache_creation_input_tokens": 7},
            "content": [{"type": "tool_use", "name": "Agent", "input": {"subagent_type": "dev-workflow:builder"}}]}},
        {"type": "assistant", "message": {"id": "m1", "model": "claude-sonnet-x", "usage": {
            "input_tokens": 1000, "output_tokens": 1000}, "content": []}},
        {"type": "assistant", "message": {"id": "m1", "model": "claude-sonnet-x", "usage": {
            "input_tokens": 1000, "output_tokens": 1000}, "content": []}},  # same reply: once
        {"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True,
            "content": "PreToolUse:Read hook error: [python3]: dev-workflow guard: blocked, x" + "y" * 3000}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result",
            "content": "grep hit: dev-workflow guard: blocked"}]}},  # not a block
        {"type": "user", "isMeta": True, "message": {"content": "caveat"}},  # not a turn
        "not json",
        {"type": "assistant", "message": {"model": "claude-sonnet-x", "usage": {"output_tokens": 2}}},
    ]
    tp.write_text("\n".join(l if isinstance(l, str) else json.dumps(l) for l in lines))
    (d / "t" / "subagents").mkdir(parents=True)
    (d / "t" / "subagents" / "agent-a.jsonl").write_text(json.dumps({"type": "assistant", "message": {
        "id": "s1", "model": "claude-opus-x", "usage": {"input_tokens": 40, "output_tokens": 4}}}))
    out = d / "m.csv"
    env = {**os.environ, "DW_METRICS_FILE": str(out)}
    for _ in range(2):
        subprocess.run([sys.executable, str(DW), "metrics"], input=json.dumps(
            {"cwd": str(d), "transcript_path": str(tp), "session_id": "s1"}), text=True, env=env, check=True)
    rows = list(csv.DictReader(out.open()))
    assert len(rows) == 2, rows  # header written once
    r = rows[0]
    assert (r["turns"], r["input"], r["output"], r["cache_read"], r["cache_write"]) == ("1", "1010", "1007", "100", "7")
    assert r["models"] == "claude-sonnet-x=3" and r["agents"] == "dev-workflow:builder=1"
    assert (r["sub_input"], r["sub_output"], r["sub_models"]) == ("40", "4", "claude-opus-x=1")
    assert r["guard_blocks"] == "1" and r["largest_output_kb"] == "2" and r["project"] == d.name
    assert "secret-words" not in out.read_text()  # no message text is kept
    for cfg_dir in (project(cfg={"metrics": False}), project(opt_in=False)):  # off, and not opted in
        o2 = cfg_dir / "m.csv"
        subprocess.run([sys.executable, str(DW), "metrics"], input=json.dumps(
            {"cwd": str(cfg_dir), "transcript_path": str(tp)}), text=True,
            env={**os.environ, "DW_METRICS_FILE": str(o2)}, check=True)
        assert not o2.exists()
    hooks = json.loads((DW.parent / "hooks.json").read_text())["hooks"]
    assert hooks["SessionEnd"][0]["hooks"][0]["args"][1] == "metrics"


def test_secret_block_names_the_alternative():
    rc, _, err = run("guard", {"tool_name": "Read", "tool_input": {"file_path": ".env"}}, project())
    assert rc == 2 and "Do not retry" in err and ".example" in err

def test_talk_tips_are_in_the_workflow():
    """Owner, 2026-12-03: tips from a Claude Code talk the workflow lacked."""
    def text(rel):
        return " ".join((ROOT / "plugin" / rel).read_text().split())
    assert "style of the repository's recent `git log --oneline`" in text("skills/finish/SKILL.md")
    assert "run its `--help`" in text("departments/engineering/playbook.md")
    assert "screenshot at the same size, compare, and repeat" in text("departments/frontend/playbook.md")


def test_marketplace_install_gets_the_standards_file():
    """Installed with `claude plugin install` (no install.sh), the session-start hook writes the
    standards file once; it never replaces a copy the user edited."""
    d = project(opt_in=False)
    std = d / "home" / "standards.md"
    env = {**os.environ, "DW_STANDARDS_FILE": str(std)}
    call = lambda: subprocess.run([sys.executable, str(DW), "version"], input=json.dumps({"cwd": str(d)}),
                                  text=True, capture_output=True, env=env)
    assert call().returncode == 0
    assert std.read_text() == (DW.parents[1] / "standards" / "engineering.md").read_text()
    std.write_text("my own standards")
    call()
    assert std.read_text() == "my own standards"



def write_transcript(path, replies, handoff=None):
    """replies: (id, model, usage); an Edit of `handoff` is added to the first one."""
    lines = [{"type": "user", "message": {"content": "go"}}]
    for i, (mid, model, usage) in enumerate(replies):
        content = [{"type": "tool_use", "name": "Edit", "input": {"file_path": handoff}}] if handoff and i == 0 else []
        lines.append({"type": "assistant", "message": {"id": mid, "model": model, "usage": usage, "content": content}})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(l) + "\n" for l in lines))


def test_metrics_price_each_reply_and_name_the_task():
    """Cost per reply by its model (subagents apart), and the task from the handoff file edited."""
    d = project()
    (d / "docs" / "handoff").mkdir(parents=True)
    (d / "docs" / "handoff" / "csv-export.md").write_text(
        "# csv-export\n\nType: feature\n\n## Size\nstandard (two modules)\n\nExpected cost: $1.50 typical, up to $3\n")
    tp = d / "s.jsonl"
    write_transcript(tp, [("a", "claude-opus-5-5", {"input_tokens": 1_000_000}),
                          ("b", "claude-unknown-9", {"input_tokens": 5}),
                          ("c", "claude-sonnet-5-5", {"output_tokens": 100_000, "cache_read_input_tokens": 1_000_000,
                                                      "cache_creation_input_tokens": 1_000_000,
                                                      "cache_creation": {"ephemeral_1h_input_tokens": 1_000_000}})],
                     handoff=str(d / "docs" / "handoff" / "csv-export.md"))
    write_transcript(d / "s" / "subagents" / "agent-1.jsonl", [("x", "claude-haiku-5-5", {"output_tokens": 1_000_000})])
    out = d / "m.csv"
    out.write_text("ended,project,session\n2026-01-01T00:00:00,old,o1\n")  # a file from an older version
    subprocess.run([sys.executable, str(DW), "metrics"], input=json.dumps(
        {"cwd": str(d), "transcript_path": str(tp), "session_id": "s"}), text=True,
        env={**os.environ, "DW_METRICS_FILE": str(out)}, check=True)
    rows = list(csv.DictReader(out.open()))
    assert rows[0]["project"] == "old" and rows[0]["cost_usd"] == "", rows[0]  # old row kept under its names
    r = rows[1]
    # opus 1M in = 4.00; sonnet 0.1M out = 1.00, 1M cache read = 0.10, 1M 1-hour write = 4.00
    assert float(r["cost_usd"]) == 9.1 and float(r["sub_cost_usd"]) == 0.5, r
    assert r["unpriced"] == "1"
    assert (r["task"], r["task_type"], r["task_size"], r["task_expected"]) == ("csv-export", "feature", "standard", "1.50")
    assert "claude-haiku-5-5=0.5000" in r["models_usd"]


def metrics_rows(path, tasks):
    """tasks: (project, task, type, size, cost) -> one row each in a metrics file."""
    dw = load_dw()
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=dw.METRICS_FIELDS)
        w.writeheader()
        for i, (proj, task, typ, size, cost) in enumerate(tasks):
            w.writerow({"ended": time_ago(0), "project": proj, "session": f"s{i}", "task": task, "task_type": typ,
                        "task_size": size, "cost_usd": cost, "sub_cost_usd": "0",
                        "models_usd": f"claude-opus-5-5={cost}"})


def load_dw():
    import importlib.util
    spec = importlib.util.spec_from_file_location("dw", DW)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def time_ago(days):
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days * 86400))


def cli(args, metrics):
    return subprocess.run([sys.executable, str(DW), *args], capture_output=True, text=True,
                          env={**os.environ, "DW_METRICS_FILE": str(metrics)}).stdout


def test_estimate_needs_three_past_tasks():
    m = Path(tempfile.mkdtemp()) / "m.csv"
    metrics_rows(m, [("p", "a", "feature", "standard", "1"), ("p", "b", "feature", "standard", "2"),
                     ("p", "b", "feature", "standard", "2"), ("p", "c", "bug", "standard", "9")])
    assert "none yet (2 past feature/standard tasks; 3 needed)" in cli(["estimate", "--type", "feature", "--size", "standard"], m)
    metrics_rows(m, [("p", t, "feature", "standard", c) for t, c in (("a", "1"), ("b", "2"), ("c", "3"), ("d", "4"), ("e", "10"))])
    assert cli(["estimate", "--type", "feature", "--size", "standard"], m).startswith(
        "Expected cost: $3.00 typical, up to $4.00 (from 5 past feature/standard tasks")
    assert "from 4 past" in cli(["estimate", "--type", "feature", "--size", "standard", "--exclude", "e"], m)
    plan = (DW.parents[1] / "skills" / "plan" / "SKILL.md").read_text()
    assert "dw.py estimate" in plan and "not a limit" in plan
    assert "do not cut work to meet it" in cli(["estimate", "--type", "feature", "--size", "standard"], m)


def test_cost_report():
    m = Path(tempfile.mkdtemp()) / "m.csv"
    metrics_rows(m, [("alpha", "a", "feature", "standard", "2.5"), ("alpha", "a", "feature", "standard", "1"),
                     ("beta", "", "", "", "0.25")])
    out = cli(["cost"], m)
    assert "$3.75 in 3 sessions" in out and "| alpha | $3.50 | 2 |" in out
    assert "| alpha/a | feature / standard | 2 | - | $3.50 |" in out and "| claude-opus-5-5 | $3.75 | 3 |" in out
    assert "$0.25 in 1 sessions" in cli(["cost", "--project", "beta"], m)
    assert "No sessions" in cli(["cost"], Path(tempfile.mkdtemp()) / "none.csv")
    skill = (DW.parents[1] / "skills" / "cost" / "SKILL.md").read_text()
    assert "disable-model-invocation: true" in skill and "Never state a figure" in skill


def test_budget_tells_the_user_only_and_asks_past_the_ceiling():
    d = project(cfg={"budget": {"taskUSD": 10}})
    hf = d / "docs" / "handoff" / "big.md"
    hf.parent.mkdir(parents=True)
    hf.write_text("Type: feature\nSize: hard\n")
    m = d / "m.csv"
    metrics_rows(m, [(d.name, "big", "feature", "hard", "5"), ("other", "big", "feature", "hard", "50")])
    tp = d / "sess.jsonl"
    env = {**os.environ, "DW_METRICS_FILE": str(m), "TMPDIR": tempfile.mkdtemp()}
    def call(path=tp):
        p = subprocess.run([sys.executable, str(DW), "budget"], input=json.dumps(
            {"cwd": str(d), "transcript_path": str(path), "session_id": "sess", "tool_name": "Bash"}),
            capture_output=True, text=True, env=env)
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout) if p.stdout else {}
    reply = lambda i, usd: (f"r{i}", "claude-opus-5-5", {"input_tokens": int(usd * 250_000)})
    write_transcript(tp, [reply(0, 2)], handoff=str(hf))
    assert call() == {}  # $5 before + $2 now = 70%
    write_transcript(d / "sess" / "subagents" / "agent-1.jsonl", [reply(9, 1.2)])
    o = call(d / "sess" / "subagents" / "agent-1.jsonl")
    assert "$8.20 of its $10.00" in o["systemMessage"] and "hookSpecificOutput" not in o
    assert call() == {}  # the notice is given once
    write_transcript(tp, [reply(0, 2), reply(1, 2)], handoff=str(hf))  # the same file, grown: r0 not counted again
    o = call()
    assert o["hookSpecificOutput"]["permissionDecision"] == "ask" and "$10.20 of its $10.00" in o["systemMessage"]
    write_transcript(tp, [reply(0, 2), reply(1, 2), reply(2, 0.5)], handoff=str(hf))
    assert call() == {}  # $10.70: not yet 10% past the last ask
    write_transcript(tp, [reply(0, 2), reply(1, 2), reply(2, 0.5), reply(3, 0.6)], handoff=str(hf))
    assert call()["hookSpecificOutput"]["permissionDecision"] == "ask"  # $11.30
    # off by default, and a broken input never blocks
    d2 = project()
    p = subprocess.run([sys.executable, str(DW), "budget"], input=json.dumps(
        {"cwd": str(d2), "transcript_path": str(tp), "session_id": "x"}), capture_output=True, text=True, env=env)
    assert p.returncode == 0 and p.stdout == ""
    d3 = project(cfg={"budget": {"taskUSD": "ten"}})
    p = subprocess.run([sys.executable, str(DW), "budget"], input=json.dumps(
        {"cwd": str(d3), "transcript_path": str(tp), "session_id": "y"}), capture_output=True, text=True, env=env)
    assert p.returncode == 0 and p.stdout == ""
    # the guard runs the budget in its own process, after allowing the call
    write_transcript(tp, [reply(0, 2), reply(1, 2), reply(2, 0.5), reply(3, 0.6), reply(4, 1.2)], handoff=str(hf))
    p = subprocess.run([sys.executable, str(DW), "guard"], input=json.dumps(
        {"cwd": str(d), "transcript_path": str(tp), "session_id": "sess", "tool_name": "Bash",
         "tool_input": {"command": "ls"}}), capture_output=True, text=True, env=env)
    assert p.returncode == 0 and json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"
    p = subprocess.run([sys.executable, str(DW), "guard"], input=json.dumps(
        {"cwd": str(d), "transcript_path": str(tp), "session_id": "sess", "tool_name": "Read",
         "tool_input": {"file_path": ".env"}}), capture_output=True, text=True, env=env)
    assert p.returncode == 2 and p.stdout == ""  # a block is still a block
    hooks = json.loads((DW.parent / "hooks.json").read_text())["hooks"]["PreToolUse"]
    assert [h["hooks"][0]["args"][1] for h in hooks] == ["guard"]


def test_prices_never_guess_and_long_sessions_count_once():
    dw = load_dw()
    mc = dw.message_cost
    assert mc("claude-fable-5-2", {"input_tokens": 1_000_000}) == 8
    assert mc("claude-fable-5-20261001", {"input_tokens": 1_000_000}) == 10  # a dated snapshot of 5
    assert mc("claude-opus-5-5[1m]", {"output_tokens": 1_000_000}) == 20
    assert mc("claude-haiku-4-5", {"input_tokens": 1_000_000}) == 1
    assert mc("claude-haiku-5-5", {"input_tokens": 99_000}) == 0.0099
    assert mc("claude-haiku-5-5", {"input_tokens": 200_000}) == 0.1  # the long-prompt price
    for unknown in ("claude-opus-6", "claude-sonnet-7", "claude-haiku-9", "claude-fable-5-3", "<synthetic>"):
        assert mc(unknown, {"input_tokens": 5}) is None, unknown
    # 300 replies, each written as two lines, read in small steps: each counted once
    d = project(cfg={"budget": {"taskUSD": 1000}})
    tp = d / "long.jsonl"
    env = {**os.environ, "DW_METRICS_FILE": str(d / "m.csv"), "TMPDIR": tempfile.mkdtemp()}
    lines = []
    for i in range(300):
        msg = {"type": "assistant", "message": {"id": f"r{i}", "model": "claude-opus-5-5",
                                                "usage": {"input_tokens": 1000}, "content": []}}
        lines += [json.dumps(msg), json.dumps(msg)]
    for cut in range(0, 601, 7):
        tp.write_text("".join(l + "\n" for l in lines[:cut]))
        subprocess.run([sys.executable, str(DW), "budget"], input=json.dumps(
            {"cwd": str(d), "transcript_path": str(tp), "session_id": "long"}), text=True, env=env, check=True)
    tp.write_text("".join(l + "\n" for l in lines))
    subprocess.run([sys.executable, str(DW), "budget"], input=json.dumps(
        {"cwd": str(d), "transcript_path": str(tp), "session_id": "long"}), text=True, env=env, check=True)
    tmp = Path(env["TMPDIR"])
    st = json.loads(next(tmp.glob("dev-workflow-budget-*/long.json")).read_text())
    assert round(st["cost"], 6) == 1.2, st["cost"]  # 300 x 1000 tokens x $4 per million


def test_metrics_file_keeps_newer_columns_and_sessions_count_once():
    dw = load_dw()
    m = Path(tempfile.mkdtemp()) / "m.csv"
    m.write_text(",".join(dw.METRICS_FIELDS + ["future"]) + "\n")
    dw.os.environ["DW_METRICS_FILE"] = str(m)
    try:
        dw.write_row(m, {"session": "a", "project": "p", "task": "t", "task_type": "bug", "task_size": "standard",
                         "cost_usd": "1", "sub_cost_usd": "0", "ended": time_ago(0)})
        dw.write_row(m, {"session": "a", "project": "p", "task": "t", "task_type": "bug", "task_size": "standard",
                         "cost_usd": "3", "sub_cost_usd": "0", "ended": time_ago(0)})  # the same session, ended again
    finally:
        del dw.os.environ["DW_METRICS_FILE"]
    assert m.read_text().splitlines()[0].endswith(",future")
    rows = list(csv.DictReader(m.open()))
    assert dw.task_costs(rows)[("p", "t")]["usd"] == 3.0
    assert "$3.00 in 1 sessions" in cli(["cost"], m)  # the report's totals count it once too


def test_budget_never_waits_on_a_busy_lock():
    """The guard runs the budget; a held lock must skip the check, not stall the guard."""
    import fcntl, time
    d = project(cfg={"budget": {"taskUSD": 0.01}})
    tp = d / "busy.jsonl"
    write_transcript(tp, [("r", "claude-opus-5-5", {"input_tokens": 1_000_000})])
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DW_METRICS_FILE": str(d / "m.csv"), "TMPDIR": tmp}
    payload = json.dumps({"cwd": str(d), "transcript_path": str(tp), "session_id": "busy", "tool_name": "Bash",
                          "tool_input": {"command": "ls"}})
    subprocess.run([sys.executable, str(DW), "guard"], input=payload, text=True, env=env, check=True, capture_output=True)
    lock = next(Path(tmp).glob("dev-workflow-budget-*")) / "busy.lock"
    with open(lock, "w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        t0 = time.monotonic()
        p = subprocess.run([sys.executable, str(DW), "guard"], input=payload, capture_output=True, text=True, env=env)
        assert p.returncode == 0 and p.stdout == "" and time.monotonic() - t0 < 5
    # a line longer than the read cap is stepped over, and what follows is counted
    dw = load_dw()
    dw.READ_CAP = 256  # normal lines here are shorter than this; the first one is not
    st_dir = Path(tempfile.mkdtemp())
    tp2 = d / "huge.jsonl"
    tp2.write_text("x" * 600 + "\n")
    write_transcript(d / "tail.jsonl", [("t", "claude-opus-5-5", {"input_tokens": 1_000_000})])
    with open(tp2, "a") as f:
        f.write((d / "tail.jsonl").read_text())
    old = dw.tempfile.tempdir
    dw.tempfile.tempdir = str(st_dir)
    try:
        cfg = {**dw.load_config(str(d)), "budget": {"taskUSD": 1000}}
        for _ in range(8):
            dw.do_budget({"transcript_path": str(tp2), "session_id": "huge"}, cfg)
    finally:
        dw.tempfile.tempdir = old
    st = json.loads(next(st_dir.glob("dev-workflow-budget-*/huge.json")).read_text())
    assert st["cost"] == 4.0, st


def test_models_are_defaults_the_user_can_change():
    """Owner, 2026-12-03: the routing is a set of defaults, configurable per project and per user."""
    dw = load_dw()
    agents = {p.stem: frontmatter(p)["model"] for p in (ROOT / "plugin" / "agents").glob("*.md")}
    d = dw.DEFAULT_MODELS
    assert (d["scout"], d["review"], d["advisor"], d["architect"]) == (
        agents["scout"], agents["reviewer"], agents["advisor"], agents["architect"])
    assert (d["build.straightforward"], d["build.standard"], d["build.hard"], d["crossCheck"]) == (
        "sonnet", "opus", "opus", "sonnet")
    tpl = json.loads((ROOT / "plugin" / "template" / ".claude" / "dev-workflow.json").read_text())
    assert dw.flat_models(tpl["models"]) == d  # the template shows the defaults
    home = Path(tempfile.mkdtemp())
    (home / "defaults.json").write_text(json.dumps({"models": {"build": "opus", "crossCheck": "off", "advisor": "gpt"}}))
    proj = project(cfg={"models": {"build": {"hard": "fable"}, "review": "Sonnet", "nope": "opus"}})
    out = subprocess.run([sys.executable, str(DW), "models", "--project", str(proj)], capture_output=True, text=True,
                         env={**os.environ, "DW_DEFAULTS_FILE": str(home / "defaults.json")}).stdout
    for line in ("build.straightforward: opus (you)", "build.hard: fable (project)", "review: sonnet (project)",
                 "crossCheck: off (you)", "advisor: opus (default)", "scout: haiku (default)"):
        assert line in out, out
    assert "models.advisor (you): 'gpt' is not one of" in out and "models.nope (project): unknown" in out
    skills = ROOT / "plugin" / "skills"
    for s in ("build", "review", "advise", "plan", "spec", "audit"):
        assert "dw.py models" in (skills / s / "SKILL.md").read_text(), s
    assert "`models` only with the keys the user chose to change" in (skills / "setup" / "stages" / "2-build.md").read_text()
    assert "model: opus" not in (ROOT / "plugin" / "template" / "CLAUDE.md").read_text()
    bad = project(cfg={"models": ["opus"]})
    out = subprocess.run([sys.executable, str(DW), "models", "--project", str(bad)], capture_output=True, text=True,
                         env={**os.environ, "DW_DEFAULTS_FILE": str(home / "none.json")}).stdout
    assert "models (project): not an object" in out and "review: opus (default)" in out
    assert "## Models" in (ROOT / "docs" / "configuration.md").read_text()


def test_plans_aim_at_the_outcome_with_outside_proof():
    """Owner, 2026-12-03, from 'How to be more ambitious': goal beyond the task, expert check,
    outside judge, ambitious measurable targets; extras are offered, never built unasked."""
    plan = " ".join((ROOT / "plugin" / "skills" / "plan" / "SKILL.md").read_text().split())
    assert "the outcome of what was asked, not the steps" in plan
    assert "Except for a `chore` or a `spike`, run an expert check" in plan
    assert "what outside the model proves the result" in plan
    assert "Anything beyond the request is never a criterion on your own say: ask the user in step 6" in plan
    deps = ROOT / "plugin" / "departments"
    assert "never from the model reading its own work" in " ".join((deps / "qa" / "playbook.md").read_text().split())
    assert "the best in the field would hold" in " ".join((deps / "performance" / "playbook.md").read_text().split())

if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all passed")
