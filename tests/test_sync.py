"""Tests for scripts/sync_project.py: reapplying the plugin's current defaults to a set-up project."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "scripts" / "sync_project.py"

OLD_MODELS = """# P

## Models

| Work | Agent | Model |
|---|---|---|
| Other implementation and tests | main session or `dev-workflow:builder` | Opus, medium effort |

## Workflow

keep me
"""


def proj(cfg=None, claude_md=OLD_MODELS, settings=None):
    d = Path(tempfile.mkdtemp())
    (d / ".claude").mkdir()
    if cfg is not None:
        (d / ".claude" / "dev-workflow.json").write_text(json.dumps(cfg))
    (d / "CLAUDE.md").write_text(claude_md)
    (d / ".claude" / "settings.json").write_text(json.dumps(settings or {
        "env": {"BASH_MAX_OUTPUT_LENGTH": "12000", "OTHER": "x"},
        "permissions": {"deny": ["Read(**/.env)", "Bash(rm -rf *)"]}}))
    return d


def sync(d, *a):
    p = subprocess.run([sys.executable, str(SYNC), str(d), *a], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def test_not_set_up_is_reported():
    rc, out = sync(proj(cfg=None))
    assert rc == 2 and "dev-workflow:setup" in out


def test_updates_models_table_and_settings():
    d = proj(cfg={"profile": "strict"})
    rc, out = sync(d, "--check")
    assert rc == 1 and "Models" in out  # check mode reports, changes nothing
    assert "main session or" in (d / "CLAUDE.md").read_text()

    rc, out = sync(d)
    assert rc == 0, out
    md = (d / "CLAUDE.md").read_text()
    template = (ROOT / "plugin" / "template" / "CLAUDE.md").read_text()
    table = template.split("## Models\n", 1)[1].split("\n## ", 1)[0]
    assert table in md and "main session or" not in md
    assert "## Workflow\n\nkeep me\n" in md  # the rest is kept
    s = json.loads((d / ".claude" / "settings.json").read_text())
    assert s["env"] == {"BASH_MAX_OUTPUT_LENGTH": "6000", "OTHER": "x"}  # lowered, others kept
    assert s["permissions"]["deny"] == ["Read(**/.env)", "Bash(rm -rf *)"]  # deny rules are setup's call
    assert "Read(**/*.pem)" in out  # ...but a missing secret rule is reported

    assert sync(d, "--check")[0] == 0  # idempotent
    assert sync(d)[0] == 0 and (d / "CLAUDE.md").read_text() == md


def test_own_workflow_and_own_text_are_left_alone():
    d = proj(cfg={"taskWorkflow": "project"})
    sync(d)
    assert (d / "CLAUDE.md").read_text().startswith(OLD_MODELS)  # the project's own routing is its own
    d = proj(cfg={}, claude_md="# P\n\n- Models: reviewer = Sonnet for tiers 1-2; main = Opus medium.\n")
    rc, out = sync(d)
    assert rc == 0 and "CLAUDE.md:3" in out  # reported for a person, not rewritten
    assert "Sonnet for tiers" in (d / "CLAUDE.md").read_text()


def test_warns_on_project_model_and_unknown_keys():
    d = proj(cfg={"profile": "strict", "bogus": 1},
             settings={"model": "fable", "advisorModel": "fable"})
    rc, out = sync(d)
    assert rc == 0 and "model: fable" in out and "advisorModel" in out and "bogus" in out
    s = json.loads((d / ".claude" / "settings.json").read_text())
    assert s["model"] == "fable"  # warned, never changed


def test_apply_script_shape():
    text = (ROOT / "apply.sh").read_text()
    assert "install.sh" in text and "sync_project.py" in text and "pytest" in text
    assert "/dev-workflow:setup" in text and "projects.txt" in text
    assert subprocess.run(["bash", "-n", str(ROOT / "apply.sh")]).returncode == 0


def test_env_star_rule_not_asked_for_when_some_env_files_are_allowed():
    """A project that allows `.env.local` cannot use a blanket `.env.*` deny, so it is not reported."""
    deny = ["Read(**/.env)", "Read(**/*.pem)", "Read(**/*.key)", "Read(**/secrets/**)"]
    d = proj(cfg={"secretAllow": [".env.local"]}, settings={"permissions": {"deny": deny}})
    rc, out = sync(d)
    assert rc == 0 and "not present" not in out, out
    d = proj(cfg={}, settings={"permissions": {"deny": deny}})
    assert "Read(**/.env.*)" in sync(d)[1]  # control: no allowed .env file, still reported


def test_standards_pointer_added_once():
    d = proj(cfg={"taskWorkflow": "project"}, claude_md="# P\n\n## Rules\n\n- own\n")
    rc, out = sync(d, "--check")
    assert rc == 1 and "standards" in out
    sync(d)
    md = (d / "CLAUDE.md").read_text()
    assert md.startswith("# P\n\n## Rules\n\n- own\n")  # added at the end, nothing else touched
    assert md.count("~/.claude/dev-workflow/standards.md") == 1
    sync(d)
    assert (d / "CLAUDE.md").read_text() == md  # once only


def test_old_plugin_id_moves_to_the_new_marketplace():
    d = proj(cfg={}, settings={"enabledPlugins": {"dev-workflow@tauqeer-local": True, "x@y": False}})
    (d / ".claude" / "settings.local.json").write_text(json.dumps({"enabledPlugins": {"dev-workflow@tauqeer-local": False}}))
    assert sync(d, "--check")[0] == 1
    sync(d)
    s = json.loads((d / ".claude" / "settings.json").read_text())["enabledPlugins"]
    assert s == {"dev-workflow@claude-dev-workflow": True, "x@y": False}
    loc = json.loads((d / ".claude" / "settings.local.json").read_text())["enabledPlugins"]
    assert loc == {"dev-workflow@claude-dev-workflow": False}
    assert sync(d, "--check")[0] == 0  # once only


def test_departments_key_is_known_and_optional():
    for cfg in ({"departments": ["engineering", "qa"]}, {}):
        rc, out = sync(proj(cfg=cfg), "--check")
        assert "unknown keys" not in out, out


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all passed")
