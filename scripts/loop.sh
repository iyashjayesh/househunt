#!/usr/bin/env bash
# Re-run the lead search every INTERVAL minutes for HOURS hours. Results add up in
# out/raw_store.json; out/leads.html is rebuilt after every round.
# Sources are re-read from scripts/loop_sources.txt each round, so new ones can be added mid-run.
set -u
cd "$(dirname "$0")/.."
HOURS="${HOURS:-4}"
INTERVAL="${INTERVAL:-30}"
END=$(( $(date +%s) + HOURS * 3600 ))
round=0
while [ "$(date +%s)" -lt "$END" ]; do
  round=$((round + 1))
  start=$(date +%s)
  sources=$(grep -v '^#' scripts/loop_sources.txt | tr -d ' \n')
  echo "=== round $round $(date '+%H:%M') sources: $sources" >> out/loop.log
  uv run househunt run --only "$sources" --minutes $((INTERVAL - 5)) >> out/loop.log 2>&1
  echo "=== round $round exit=$? took $(( $(date +%s) - start ))s" >> out/loop.log
  left=$(( END - $(date +%s) ))
  wait_s=$(( INTERVAL * 60 - ($(date +%s) - start) ))
  [ "$wait_s" -gt "$left" ] && wait_s=$left
  [ "$wait_s" -gt 0 ] && sleep "$wait_s"
done
echo "=== finished after $round rounds $(date '+%H:%M')" >> out/loop.log
