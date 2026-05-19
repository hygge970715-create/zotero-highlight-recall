#!/usr/bin/env bash
# zotero-highlight-recall installer
# - Symlinks the skill into ~/.claude/skills/lit-recall/
# - Installs a launchd agent for weekly auto-refresh (Sun 08:00 local)
# - Runs an initial export

set -euo pipefail

# Resolve where this script lives (= repo root)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_TARGET="$HOME/.claude/skills/lit-recall"
LAUNCH_AGENTS="$HOME/Library/LaunchAgents"
PLIST_DST="$LAUNCH_AGENTS/com.lit-recall.plist"
PLIST_TEMPLATE="$SCRIPT_DIR/com.lit-recall.plist.template"

echo ">>> zotero-highlight-recall installer"
echo "Repo root: $SCRIPT_DIR"
echo "Skill target: $SKILL_TARGET"

# 1. Pre-flight checks
command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 not found"; exit 1; }
[[ -f "$HOME/Zotero/zotero.sqlite" ]] || echo "WARN: ~/Zotero/zotero.sqlite not found — set ZOTERO_DB if Zotero data is elsewhere"

# 2. Install skill via symlink (so 'git pull' auto-updates the skill)
mkdir -p "$HOME/.claude/skills"
if [[ -e "$SKILL_TARGET" || -L "$SKILL_TARGET" ]]; then
    echo "Existing skill at $SKILL_TARGET — backing up"
    mv "$SKILL_TARGET" "$SKILL_TARGET.bak.$(date +%s)"
fi
ln -s "$SCRIPT_DIR" "$SKILL_TARGET"
echo "OK skill symlinked"

# 3. Install launchd agent (macOS only)
if [[ "$(uname)" == "Darwin" ]]; then
    mkdir -p "$LAUNCH_AGENTS"
    # Fill in $HOME in the template (launchd does not expand $HOME)
    sed "s|__HOME__|$HOME|g" "$PLIST_TEMPLATE" > "$PLIST_DST"
    launchctl unload "$PLIST_DST" 2>/dev/null || true
    launchctl load "$PLIST_DST"
    echo "OK launchd installed (next run: Sun 08:00 local)"
else
    echo "Non-macOS detected — skip launchd. Set up cron manually if you want auto-refresh."
fi

# 4. Initial export
echo ">>> Running initial export..."
python3 "$SCRIPT_DIR/scripts/export_zotero_highlights.py"

echo ""
echo "=========================================="
echo "Install complete."
echo ""
echo "Try it in Claude Code:"
echo "  > which paper said external validity matters"
echo "  > 那篇说运动改善 motor skills 的"
echo ""
echo "Manual refresh anytime:"
echo "  > refresh lit-recall"
echo ""
echo "Output file: \${LIT_RECALL_OUTPUT:-~/lit-recall-output/highlights.md}"
echo "=========================================="
