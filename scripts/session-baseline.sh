#!/bin/bash
# Measures what a fresh Claude Code session loads before any work is done.
# Sends a one-word prompt in each folder and prints the input tokens the first request carried:
# system prompt, tool definitions, instruction files, skill and agent listings, hook text.
# The number in an empty folder is the floor; anything above it is what the project and the
# account add to every session.
#
#   scripts/session-baseline.sh <folder> [<folder>...]
#
# Each folder costs one small request. Nothing is changed.
set -u
for D in "$@"; do
  ( cd "$D" 2>/dev/null || { echo "$D: not a folder"; exit 0; }
    claude -p "Reply with the single word ok and nothing else. Do not use any tool." \
      --output-format json --max-budget-usd 1 < /dev/null 2>/dev/null |
      jq -r --arg d "$D" '"\((.usage.input_tokens // 0) + (.usage.cache_creation_input_tokens // 0) + (.usage.cache_read_input_tokens // 0)) tokens at session start\t\($d)"' )
done
