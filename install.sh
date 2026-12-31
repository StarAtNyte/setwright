#!/usr/bin/env bash
# Make Setwright a skill of the coding agents on this computer: a link to this folder in each agent's skills folder.
#   ./install.sh [more skills folders]
# Claude Code: ~/.claude/skills (or CLAUDE_CONFIG_DIR). Codex and others that read the shared folder: ~/.agents/skills.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
for dir in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.agents/skills" "$@"; do
  mkdir -p "$dir"
  if [ -e "$dir/setwright" ] && [ ! -L "$dir/setwright" ]; then echo "left alone, not a link: $dir/setwright" >&2; continue; fi
  ln -sfn "$root" "$dir/setwright"; echo "$dir/setwright"
done
