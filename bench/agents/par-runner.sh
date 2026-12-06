#!/bin/bash
# Lance une file en parallèle : N travailleurs, chacun avec son port de proxy (8101, 8102…).
# Usage : par-runner.sh FILE N
set -u
B=/Users/you/Documents/bench-harness; Q="$1"; N="${2:-6}"; BASE="${3:-8101}"; QF="$B/runs-gpu/.queue-$(basename "$Q")"
mkdir -p "$B/runs-gpu"
grep -v '^#' "$Q" | grep -v '^$' > "$QF"
worker() {
  local i=$1 k=0
  while IFS='|' read -r ID TASK H TEMP EFFORT TMIN; do
    if [ $((k % N)) -eq $i ]; then "$B/run-par.sh" "$ID" "$TASK" "$H" "$TEMP" "$EFFORT" "$TMIN" $((BASE + i)); fi
    k=$((k+1))
  done < "$QF"
}
for i in $(seq 0 $((N-1))); do worker $i & sleep 3; done
wait
echo "FILE FINIE $(date)" >> "$B/runs-gpu/night.log"
