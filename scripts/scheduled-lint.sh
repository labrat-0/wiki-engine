#!/usr/bin/env bash
# Scheduled health check, for cron or Task Scheduler when the watcher is not running.
# Cron example (Mondays 07:00):  0 7 * * 1  cd /path/to/wiki-engine && scripts/scheduled-lint.sh
set -uo pipefail
cd "$(dirname "$0")/.."
python3 wiki.py lint
