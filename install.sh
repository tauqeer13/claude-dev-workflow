#!/bin/bash
# Installs the dev-workflow plugin for this user and applies the lean global defaults.
# Idempotent: safe to run again after pulling changes.
#
#   ./install.sh                 defaults + plugin
#   ./install.sh --uninstall     remove the plugin, the marketplace and the CLAUDE.md block
#                                (model and effortLevel stay; restore from backup)
#
# What it changes in ~/.claude (backed up first to ~/claude-config-backup-<time>-dev-workflow):
#   settings.json  model=sonnet, effortLevel=medium, advisor tool off, only where unset (everything else is kept as it is)
#   CLAUDE.md      the block between the dev-workflow markers (the rest is kept)
#   (an edited dev-workflow/standards.md is in the backup too before it is replaced)
#   dev-workflow/standards.md   the engineering standards (plugin/standards/engineering.md)
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
H="$HOME/.claude"
MODE="${1:-}"

B="$HOME/claude-config-backup-$(date +%Y%m%d-%H%M%S)-dev-workflow"
mkdir -p "$B"
cp -p "$H/settings.json" "$H/CLAUDE.md" "$H/dev-workflow/standards.md" "$B/" 2>/dev/null || true
echo "backup: $B"

python3 - "$REPO" "$MODE" <<'EOF'
import json, os, re, sys
repo, mode = sys.argv[1], sys.argv[2]
H = os.path.expanduser("~/.claude")
S, C = f"{H}/settings.json", f"{H}/CLAUDE.md"

# CLAUDE.md block
start, end = "<!-- dev-workflow:", "<!-- end dev-workflow -->"
md = open(C).read() if os.path.exists(C) else ""
md = re.sub(rf"\n*{re.escape(start)}.*?{re.escape(end)}\n?", "\n", md, flags=re.S).rstrip() + "\n"
if mode != "--uninstall":
    md += "\n" + open(f"{repo}/global/CLAUDE.lean.md").read()
open(C + ".tmp", "w").write(md)
os.replace(C + ".tmp", C)

# engineering standards: one stable path, read on demand (named by the lean block and the skills)
std = f"{H}/dev-workflow/standards.md"
if mode == "--uninstall":
    if os.path.exists(std):
        os.remove(std)
else:
    os.makedirs(os.path.dirname(std), exist_ok=True)
    open(std + ".tmp", "w").write(open(f"{repo}/plugin/standards/engineering.md").read())
    os.replace(std + ".tmp", std)

if mode != "--uninstall":
    s = json.load(open(S)) if os.path.exists(S) else {}
    s.setdefault("model", "sonnet")  # only when unset: the user's own choice is kept
    s.setdefault("effortLevel", "medium")
    s.setdefault("env", {}).setdefault("CLAUDE_CODE_DISABLE_ADVISOR_TOOL", "1")
    open(S + ".tmp", "w").write(json.dumps(s, indent=2) + "\n")
    os.replace(S + ".tmp", S)  # atomic: a crash never leaves a half-written file
print(f"settings.json {os.path.getsize(S)} bytes, CLAUDE.md {os.path.getsize(C)} bytes")
EOF

MKT="$(python3 -c "import json;print(json.load(open('$REPO/.claude-plugin/marketplace.json'))['name'])")"
OLD_MKT="tauqeer-local"  # the marketplace's name before 0.4.0: installs under it are moved over

if [ "$MODE" = "--uninstall" ]; then
  for m in "$MKT" "$OLD_MKT"; do
    claude plugin uninstall "dev-workflow@$m" || true
    claude plugin marketplace remove "$m" || true
  done
  exit 0
fi

if claude plugin marketplace list 2>/dev/null | grep -qw "$OLD_MKT"; then
  claude plugin uninstall "dev-workflow@$OLD_MKT" || true
  claude plugin marketplace remove "$OLD_MKT" || true
fi
if claude plugin marketplace list 2>/dev/null | grep -qw "$MKT"; then
  claude plugin marketplace update "$MKT"
else
  claude plugin marketplace add "$REPO"
fi
if claude plugin list 2>/dev/null | grep -q "dev-workflow@$MKT"; then
  claude plugin update "dev-workflow@$MKT" --scope user || true
else
  claude plugin install "dev-workflow@$MKT" --scope user
fi
claude plugin list 2>/dev/null | grep -A3 "dev-workflow" || true
