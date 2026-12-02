#!/bin/bash
# One command to (re)apply dev-workflow after changing this repo, or to add a new project.
#
#   ./apply.sh                 re-apply to every project in ~/.claude/dev-workflow/projects.txt
#   ./apply.sh <dir> [<dir>]   also register these projects; a project not yet set up gets
#                              /dev-workflow:setup started in it (interactive)
#   ./apply.sh --check [dir]   report only, change nothing
#
# Steps: run the tests (stop on a failure), install.sh (lean block + plugin, backed up first),
# then for each project: back up CLAUDE.md and .claude/*.json, sync_project.py, and check that
# the installed plugin version is the repo's.
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
LIST="$HOME/.claude/dev-workflow/projects.txt"
CHECK=""
[ "${1:-}" = "--check" ] && { CHECK="--check"; shift; }
mkdir -p "$(dirname "$LIST")"; touch "$LIST"

for d in "$@"; do
  d="$(cd "$d" && pwd)"
  grep -qxF "$d" "$LIST" || echo "$d" >> "$LIST"
done

echo "== tests"
if command -v uv >/dev/null 2>&1; then
  summary="$(cd "$REPO" && uv run --with pytest python -m pytest tests -q 2>&1 | tail -1)"
elif python3 -c "import pytest" 2>/dev/null; then
  summary="$(cd "$REPO" && python3 -m pytest tests -q 2>&1 | tail -1)"
else  # no pytest: each test file runs on its own and prints "all passed"
  summary="all passed"
  for t in "$REPO"/tests/test_*.py; do
    [ "$(cd "$REPO" && python3 "$t" 2>&1 | tail -1)" = "all passed" ] || summary="tests failed: $(basename "$t")"
  done
fi
echo "$summary"
case "$summary" in *failed*|*error*|"") echo "tests fail: fix them before applying"; exit 1 ;; esac

if [ -z "$CHECK" ]; then
  echo "== install"
  "$REPO/install.sh" | tail -3
fi
want="$(python3 -c "import json;print(json.load(open('$REPO/plugin/.claude-plugin/plugin.json'))['version'])")"
mkt="$(python3 -c "import json;print(json.load(open('$REPO/.claude-plugin/marketplace.json'))['name'])")"
have="$(claude plugin list 2>/dev/null | grep -A2 "dev-workflow@$mkt" | sed -n 's/.*Version: //p' | head -1 || true)"  # not installed under this name yet: empty
[ "$have" = "$want" ] && echo "plugin $have installed" || echo "WARNING: plugin installed $have, repo $want (restart Claude Code, or run without --check)"

B="$HOME/claude-config-backup-$(date +%Y%m%d-%H%M%S)-dev-workflow-projects"
new=()
while IFS= read -r d; do
  [ -n "$d" ] || continue
  echo "== $d"
  if [ ! -d "$d" ]; then echo "missing: remove it from $LIST"; continue; fi
  if [ ! -f "$d/.claude/dev-workflow.json" ]; then new+=("$d"); echo "not set up yet"; continue; fi
  if [ -z "$CHECK" ]; then
    mkdir -p "$B/$(basename "$d")"
    cp -p "$d/CLAUDE.md" "$d"/.claude/*.json "$B/$(basename "$d")/" 2>/dev/null || true
  fi
  python3 "$REPO/scripts/sync_project.py" "$d" $CHECK || true
done < "$LIST"
[ -z "$CHECK" ] && echo "backups: $B"

if [ ${#new[@]} -gt 0 ] && [ -z "$CHECK" ]; then
  echo "== setup: ${new[0]}"
  [ ${#new[@]} -gt 1 ] && echo "then run ./apply.sh again for: ${new[*]:1}"
  cd "${new[0]}" && exec claude "/dev-workflow:setup"
fi
