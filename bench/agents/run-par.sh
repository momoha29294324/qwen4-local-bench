#!/bin/bash
# Version parallèle de run-one.sh pour le bench codemode off/on/only du 2026-12-05 soir.
# Le modèle tourne sur le GPU Verda (llama-server -np 6), joint par le tunnel SSH local 127.0.0.1:18002.
# Chaque run a son propre proxy (PORT) et son HOME isolé ; aucun run ne touche aux processus des autres.
# Usage : run-par.sh ID TACHE HARNESS TEMP EFFORT MINUTES_MAX PORT
set -u
ID="$1"; TASK="$2"; H="$3"; TEMP="$4"; EFFORT="$5"; TMIN="$6"; PORT="$7"
B=/Users/you/Documents/bench-harness
R="$B/runs-gpu/$ID"
X="/Users/Shared/bench-harness-runs/$ID"; W="$X/work"
log(){ echo "$(date '+%F %T') [$ID] $*" >> "$B/runs-gpu/night.log"; }
rm -rf "$R" "$X"; mkdir -p "$R" "$W"
cp -cR "$B/tasks/$TASK/." "$W/"
HH="$X/home"; cp -cR "$B/templates/$H" "$HH"
sed -i '' "s#http://127.0.0.1:8003/v1#http://127.0.0.1:$PORT/v1#" "$HH/.pi/agent/models.json"
case "$TASK" in
  bugfix) P="Lis BUGFIX.md et fais exactement ce qui est demandé." ;;
  agenda|clickfix|tomlfix|mdfix|cmark|devfix|devrules|minisql) P="Read TASK.md and do exactly what it asks." ;;
  smoke)  P="Crée un fichier hello.txt qui contient exactement le mot bonjour, puis relis-le pour vérifier." ;;
esac
# MAC_CLOCK=1 (2026-12-08) : la limite de temps suit l'horloge Mac simulée par le proxy, pas l'horloge réelle
CLOCKF=""; [ "${MAC_CLOCK:-0}" = 1 ] && CLOCKF="$R/mac-clock"
MAC_CLOCK_FILE="$CLOCKF" PROXY_PORT="$PORT" UPSTREAM="${UPSTREAM:-http://127.0.0.1:18002}" PROXY_LOG="$R/proxy.jsonl" BENCH_TEMP="$TEMP" BENCH_EFFORT="$EFFORT" \
  /opt/homebrew/bin/node "$B/proxy.mjs" > "$R/proxy.out" 2>&1 &
PROXY=$!
sleep 1
START=$(date +%s); touch "$R/.start" "$R/proxy.jsonl"
log "lancement de $H sur $TASK (port $PORT, max $TMIN min)"
/usr/bin/perl -e 'setpgrp(0,0); exec @ARGV' "$B/harness.sh" "$H" "$W" "$HH" "$P" "$EFFORT" > "$R/harness.out" 2>&1 < /dev/null &
HP=$!
TIMEOUT=0; LIM=$((TMIN*60))
while kill -0 $HP 2>/dev/null; do
  sleep 10
  NOW=$(date +%s)
  ELAPSED=$((NOW - START)); [ -n "$CLOCKF" ] && ELAPSED=$(cat "$CLOCKF" 2>/dev/null || echo 0)
  # garde-fou (2026-12-08) : avec l'horloge Mac, jamais plus de 2 × la limite en temps réel
  [ -n "$CLOCKF" ] && [ $((NOW - START)) -ge $((LIM * 2)) ] && ELAPSED=$LIM
  if [ "$ELAPSED" -ge $LIM ]; then
    TIMEOUT=1; log "temps max atteint"; kill -TERM -$HP 2>/dev/null; sleep 10; kill -KILL -$HP 2>/dev/null; break
  fi
  # activité = sortie du harness (flux JSON) : plus fiable que le journal du proxy, écrit en fin de requête
  IDLE=$((NOW - $(stat -f %m "$R/harness.out")))
  if [ $IDLE -ge 1200 ]; then
    TIMEOUT=2; log "bloqué 20 min"; kill -TERM -$HP 2>/dev/null; sleep 10; kill -KILL -$HP 2>/dev/null; break
  fi
done
wait $HP 2>/dev/null; EXIT=$?
END=$(date +%s)
for pid in $(ps -axeww -o pid,command | grep -F "$HH" | grep -v grep | awk '{print $1}'); do kill "$pid" 2>/dev/null; done
kill $PROXY 2>/dev/null
cp -cR "$W" "$R/work"
cat > "$R/meta.json" <<EOF
{"id":"$ID","task":"$TASK","harness":"$H","temp":"$TEMP","effort":"$EFFORT","start":$START,"end":$END,"seconds":$((END-START)),"mac_seconds":$(cat "$CLOCKF" 2>/dev/null || echo null),"exit":$EXIT,"timeout":$TIMEOUT}
EOF
if [ "$TASK" = agenda ]; then "$B/hidden/agenda/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; fi
if [ "$TASK" = clickfix ]; then "$B/hidden/clickfix/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; fi
if [ "$TASK" = tomlfix ]; then "$B/hidden/tomlfix/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; fi
[ "$TASK" = cmark ] && "$B/hidden/cmark/grade.sh" "$R/work" "$R/harness.out" > "$R/grade.txt" 2>&1
[ "$TASK" = minisql ] && "$B/hidden/minisql/grade.sh" "$R/work" "$R/harness.out" > "$R/grade.txt" 2>&1
for T in devfix devrules mdfix; do [ "$TASK" = $T ] && "$B/hidden/$T/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; done
# le correcteur du bugfix utilise des ports fixes (8765 et le Chrome de MoServer) : un seul à la fois
if [ "$TASK" = bugfix ]; then /usr/bin/lockf -k "$B/runs-gpu/.grade.lock" /usr/bin/perl -e 'alarm 300; exec @ARGV' /opt/homebrew/bin/node "$B/hidden/bugfix/grade.mjs" "$R/work" > "$R/grade.txt" 2>&1; fi
[ -f "$R/grade.txt" ] && log "$(head -1 "$R/grade.txt")"
/opt/homebrew/bin/python3 "$B/summarize.py" "$R" > "$R/summary.txt" 2>&1
log "fini en $(( (END-START)/60 )) min (code $EXIT, timeout $TIMEOUT)"
touch "$R/DONE"
