#!/bin/bash
# Exports the public repo: the tracked files at HEAD without private/, checked for private
# details and tested, into a new folder with a fresh git history (no commit is made).
#
#   scripts/export_public.sh <dir>     <dir> must not exist yet
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${1:?usage: export_public.sh <dir>}"
[ -e "$DEST" ] && { echo "$DEST exists: give a new folder"; exit 1; }
[ -z "$(git -C "$REPO" status --porcelain)" ] || { echo "uncommitted changes: commit first"; exit 1; }

mkdir -p "$DEST"
git -C "$REPO" archive HEAD | tar -x -C "$DEST"
rm -rf "$DEST/private"
python3 "$REPO/scripts/check_public.py" "$DEST"
(cd "$DEST" && for t in tests/test_*.py; do
  [ "$(python3 "$t" 2>&1 | tail -1)" = "all passed" ] || { echo "test failed: $t"; exit 1; }
done && echo "all tests passed")
git -C "$DEST" init -q -b main
git -C "$DEST" add -A
echo "ready: $DEST (staged, not committed). Next: commit, add the GitHub remote, push."
