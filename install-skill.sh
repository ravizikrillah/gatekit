#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/skills/gatekit/SKILL.md"

TARGETS=(
  "${HOME}/.agents/skills/gatekit"
  "${HOME}/.gemini/antigravity-cli/skills/gatekit"
  "${HOME}/.claude/skills/gatekit"
)

for dir in "${TARGETS[@]}"; do
  parent="$(dirname "$dir")"
  if [[ -d "$(dirname "$parent")" || "$dir" == "${HOME}/.agents/skills/gatekit" ]]; then
    mkdir -p "$dir"
    cp "$SKILL_SRC" "$dir/SKILL.md"
    echo "Installed gatekit skill -> $dir/SKILL.md"
  fi
done
