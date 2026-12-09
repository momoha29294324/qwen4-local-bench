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
  while IFS='|' read -r id task h temp effort tmin extras; do
    [[ -z "$id" || "$id" == \#* ]] && continue
    if [ -e "$B/runs/$id/DONE" ] || [ -e "$B/runs/$id/FAILED" ] || [ -e "$B/runs/$id/SKIP" ]; then continue; fi
    NEXT="$id|$task|$h|$temp|$effort|$tmin|${extras:-}"; break
  done < "$QUEUE"
  [ -z "$NEXT" ] && break
  IFS='|' read -r id task h temp effort tmin extras <<< "$NEXT"
  while [ -e "$B/PAUSE" ]; do sleep 20; done   # pause demandée (réparation en cours)
  # la file peut avoir été modifiée pendant la pause : on relit
  [ -e "$B/runs/$id/DONE" ] || [ -e "$B/runs/$id/FAILED" ] || [ -e "$B/runs/$id/SKIP" ] && continue
  grep -q "^$id|" "$QUEUE" || continue
  echo "$id" > "$B/CURRENT"
  if [ "$DEADLINE" -gt 0 ] && [ $(( $(date +%s) + tmin*60*6/10 )) -gt "$DEADLINE" ]; then
    mkdir -p "$B/runs/$id"; touch "$B/runs/$id/SKIP"; log "[$id] sauté : plus assez de temps avant l'heure limite"; continue
  fi
  # extras (2026-12-07) : agents=FICHIER ; budget=N (réflexion max par requête, Splash) ; endtext=TEXTE
  unset EXTRA_AGENTS_MD EXTRA_PROMPT SPLASH_THINKING_TOKEN_BUDGET SPLASH_THINKING_END_TEXT QWEN4_MODEL_DIR QWEN4_MODEL_NAME
  IFS=';' read -ra KV <<< "${extras:-}"
  for kv in ${KV[@]+"${KV[@]}"}; do   # bash 3.2 + set -u : tableau vide (corrigé le 2026-12-07 23 h 50)
    case "$kv" in
      agents=*) export EXTRA_AGENTS_MD="$B/agents-md/${kv#agents=}" ;;
      prompt=*) export EXTRA_PROMPT="$B/agents-md/${kv#prompt=}" ;;   # 2026-12-08
      # model=X (2026-12-08) : dossier Splash ~/llm-models/splash-1.7.7/model-X, nom local/qwen4-splash-X (sinon : IQ2_M par défaut)
      model=*) export QWEN4_MODEL_DIR="/Users/you/llm-models/splash-1.7.7/model-${kv#model=}" QWEN4_MODEL_NAME="local/qwen4-splash-${kv#model=}" ;;
      budget=*) export SPLASH_THINKING_TOKEN_BUDGET="${kv#budget=}" ;;
      # Splash exige que le texte finisse par </think> (vérifié le 2026-12-07 à 23 h 49) : on l'ajoute
      endtext=*) T="${kv#endtext=}"; [[ "$T" == *"</think>" ]] || T="$T"$'\n</think>'; export SPLASH_THINKING_END_TEXT="$T" ;;
    esac
  done
  [ -n "${extras:-}" ] && log "[$id] extras : $extras"
  "$B/run-one.sh" "$id" "$task" "$h" "$temp" "$effort" "$tmin"
done
rm -f "$B/CURRENT"; date '+%F %T' > "$B/FINISHED"
/Users/you/.local/bin/qwen4-stop --quiet 2>/dev/null
log "=== fin de la file $QUEUE, serveur arrêté ==="
