#!/bin/bash
# Usage : run-all.sh FICHIER_FILE_D_ATTENTE [HEURE_LIMITE_EPOCH]
# Enchaîne les runs de la file, un par un. Ne lance plus rien qui risque de dépasser l'heure limite.
set -u
B=/Users/you/Documents/bench-harness
QUEUE="$1"; DEADLINE="${2:-0}"
log(){ echo "$(date '+%F %T') $*" >> "$B/night.log"; }
rm -f "$B/FINISHED"
log "=== début : file $QUEUE, heure limite $( [ "$DEADLINE" -gt 0 ] && date -r "$DEADLINE" '+%H:%M' || echo aucune) ==="
/usr/bin/caffeinate -i -s -w $$ &
while true; do
  NEXT=""
  while IFS='|' read -r id task h temp effort tmin; do
    [[ -z "$id" || "$id" == \#* ]] && continue
    if [ -e "$B/runs/$id/DONE" ] || [ -e "$B/runs/$id/FAILED" ] || [ -e "$B/runs/$id/SKIP" ]; then continue; fi
    NEXT="$id|$task|$h|$temp|$effort|$tmin"; break
  done < "$QUEUE"
  [ -z "$NEXT" ] && break
  IFS='|' read -r id task h temp effort tmin <<< "$NEXT"
  while [ -e "$B/PAUSE" ]; do sleep 20; done   # pause demandée (réparation en cours)
  # la file peut avoir été modifiée pendant la pause : on relit
  [ -e "$B/runs/$id/DONE" ] || [ -e "$B/runs/$id/FAILED" ] || [ -e "$B/runs/$id/SKIP" ] && continue
  grep -q "^$id|" "$QUEUE" || continue
  echo "$id" > "$B/CURRENT"
  if [ "$DEADLINE" -gt 0 ] && [ $(( $(date +%s) + tmin*60*6/10 )) -gt "$DEADLINE" ]; then
    mkdir -p "$B/runs/$id"; touch "$B/runs/$id/SKIP"; log "[$id] sauté : plus assez de temps avant l'heure limite"; continue
  fi
  "$B/run-one.sh" "$id" "$task" "$h" "$temp" "$effort" "$tmin"
done
rm -f "$B/CURRENT"; date '+%F %T' > "$B/FINISHED"
/Users/you/.local/bin/qwen4-stop --quiet 2>/dev/null
log "=== fin de la file $QUEUE, serveur arrêté ==="
