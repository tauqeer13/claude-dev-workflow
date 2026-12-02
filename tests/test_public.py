"""The public repo carries no private details and has its licence. Run: python3 tests/test_public.py"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_public.py"


def check(target, names=""):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(names)
    env = {**os.environ, "DW_PRIVATE_NAMES": f.name, "HOME": tempfile.mkdtemp()}
    p = subprocess.run([sys.executable, str(CHECK), str(target)], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout


def test_check_finds_private_details():
    home, mail = "/" + "Users/alice", "bob" + "@corp.io"  # built so this file itself stays clean
    d = Path(tempfile.mkdtemp())
    (d / "a.md").write_text(f"see {home}/Projects/x\nmail {mail}\nthe acme-billing repo\nacme-billing_v2\n")
    rc, out = check(d, "acme-billing\n")
    assert rc == 1, out
    assert f"a.md:1: {home}" in out and f"a.md:2: {mail}" in out and "a.md:3: acme-billing" in out
    assert "a.md:4: acme-billing" in out  # an underscore does not hide a name


def test_check_passes_clean_text():
    d = Path(tempfile.mkdtemp())
    (d / "a.md").write_text("A Claude Code plugin; the Claude docs.\n/Users/you/x, ~/.claude\n"
                            "dev-workflow@claude-dev-workflow, acme-billingx, AI features playbook\n")
    rc, out = check(d, "acme-billing\n")
    assert rc == 0, out


def test_tracked_public_files_are_clean():
    """Uses the real private-name lists on this machine, which live outside the repo. Only in the
    author's working repo (it has private/): elsewhere a project named like a common word would
    stop apply.sh. The export runs the check on its copy itself."""
    if not (ROOT / "private").is_dir():
        return
    p = subprocess.run([sys.executable, str(CHECK)], capture_output=True, text=True, cwd=ROOT)
    assert p.returncode == 0, p.stdout + p.stderr


def test_licence_and_notice_ship():
    assert (ROOT / "LICENSE.md").read_text().startswith("# PolyForm Noncommercial License 1.0.0")
    notice = (ROOT / "NOTICE").read_text()
    assert notice.startswith("Required Notice: Copyright ") and "Not affiliated with Anthropic" in notice
    readme = (ROOT / "README.md").read_text()
    assert "PolyForm Noncommercial" in readme and "not made, endorsed or supported by Anthropic" in readme
    market = (ROOT / ".claude-plugin" / "marketplace.json").read_text()
    assert '"name": "claude-dev-workflow"' in market


def test_check_finds_ai_attribution():
    co = "Co-" + "Authored-By: Some Model <bot@example.com> claude"  # built so this file stays clean
    gen = "Generated " + "with Claude Code"
    d = Path(tempfile.mkdtemp())
    (d / "a.md").write_text(f"{co}\n{gen}\nmail x" + "@" + "anthropic.com\n")
    rc, out = check(d)
    assert rc == 1 and "a.md:1:" in out and "a.md:2:" in out and "a.md:3:" in out, out


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all passed")
