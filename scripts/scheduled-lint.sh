#!/usr/bin/env bash
# Scheduled upkeep for the wiki: mechanical lint first, then (optionally) a full agent lint.
#
#   scripts/scheduled-lint.sh                  # mechanical lint only, no model needed
#   AGENT=claude   scripts/scheduled-lint.sh   # + full Lint Workflow with Claude Code
#   AGENT=codex    scripts/scheduled-lint.sh   # ... with Codex
#   AGENT=opencode scripts/scheduled-lint.sh   # ... with OpenCode (any model it is set to)
#   AGENT=grok     scripts/scheduled-lint.sh   # ... with Grok CLI
#   AGENT=custom AGENT_CMD='my-agent --prompt' scripts/scheduled-lint.sh   # anything else
#
# Cron example (Mondays 07:00):  0 7 * * 1  cd /path/to/wiki-engine && AGENT=claude scripts/scheduled-lint.sh
set -uo pipefail
cd "$(dirname "$0")/.."
today=$(date +%F)
report="outputs/$today-lint-report.md"

python3 scripts/wikilint.py --save --log > /dev/null
status=$?
echo "mechanical lint: $report (exit $status)"

prompt="Run the Lint Workflow in AGENTS.md (section 'Scheduled Lint'). Start from the mechanical report in $report. \
Report and recommend only: do not delete pages or rewrite content. Append your findings to wiki/log.md under \
'## [$today] lint | scheduled' and save the full audit to outputs/$today-agent-lint.md."

case "${AGENT:-none}" in
  none)     exit $status ;;
  claude)   claude -p "$prompt" --allowedTools "Read,Glob,Grep,Write,Edit" ;;
  codex)    codex exec --full-auto "$prompt" ;;
  opencode) opencode run "$prompt" ;;
  grok)     grok -p "$prompt" ;;
  custom)   ${AGENT_CMD:?set AGENT_CMD} "$prompt" ;;
  *)        echo "unknown AGENT=$AGENT (use claude, codex, opencode, grok, custom)"; exit 2 ;;
esac
