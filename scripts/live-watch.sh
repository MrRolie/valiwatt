#!/usr/bin/env bash
# Valiwatt Live's watch: runs live.check now, then every day at 08:05, and exits on the first problem, or when the check
# cannot run four times in a row. The seat runs it in the background; its exit wakes the seat, which must start it again
# (as after a restart): nothing else does.
set -uo pipefail
cd "$(dirname "$0")/.."
fails=0
while :; do
  out=$(uv run --quiet python -m live.check 2>&1); rc=$?
  if [ "$rc" -eq 0 ]; then fails=0
    next=$(date -d 'today 08:05' +%s); now=$(date +%s)
    [ "$next" -gt "$now" ] || next=$(date -d 'tomorrow 08:05' +%s)
    sleep $((next - now)); continue
  fi
  fails=$((fails + 1))
  if [ "$rc" -eq 1 ] || [ "$fails" -ge 4 ]; then echo "$out"; exit 1; fi
  sleep 600
done
