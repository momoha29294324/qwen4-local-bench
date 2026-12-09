#!/bin/bash
# Usage : run-one.sh ID TACHE HARNESS TEMP EFFORT MINUTES_MAX
set -u
ID="$1"; TASK="$2"; H="$3"; TEMP="$4"; EFFORT="$5"; TMIN="$6"
B=/Users/you/Documents/bench-harness
R="$B/runs/$ID"
# Travail hors de ~ : sinon certains harness remontent l'arborescence et lisent ~/.claude, ~/.agents…
X="/Users/Shared/bench-harness-runs/$ID"; W="$X/work"
log(){ echo "$(date '+%F %T') [$ID] $*" >> "$B/night.log"; }
pkill -f "$B/proxy.mjs" 2>/dev/null
# Restes éventuels des runs précédents (passerelles Hermes, services de fond…)
cleanup(){ for pid in $(ps -axeww -o pid,command | grep -E "bench-harness/homes/|/Users/Shared/bench-harness-runs/" | grep -v grep | awk '{print $1}'); do [ "$pid" != "$" ] && kill "$pid" 2>/dev/null; done; }
cleanup
sleep 2
rm -rf "$R" "$X"; mkdir -p "$R" "$W"
cp -cR "$B/tasks/$TASK/." "$W/"
# AGENTS.md en plus, seulement si demandé (pilotes « Pi réglé », 2026-12-07)
[ -n "${EXTRA_AGENTS_MD:-}" ] && cp "$EXTRA_AGENTS_MD" "$W/AGENTS.md" && log "AGENTS.md ajouté : $EXTRA_AGENTS_MD"
HH="$X/home"; cp -cR "$B/templates/$H" "$HH"
case "$TASK" in
  site)   P="Lis PROMPT.md et fais exactement ce qui est demandé." ;;
  bugfix) P="Lis BUGFIX.md et fais exactement ce qui est demandé." ;;
  agenda|clickfix|tomlfix|mdfix|cmark|devfix|devrules|minisql) P="Read TASK.md and do exactly what it asks." ;;
  smoke)  P="Crée un fichier hello.txt qui contient exactement le mot bonjour, puis relis-le pour vérifier." ;;
esac
# consigne en plus dans le prompt, seulement si demandé (2026-12-08)
[ -n "${EXTRA_PROMPT:-}" ] && P="$P $(cat "$EXTRA_PROMPT")" && log "consigne ajoutée au prompt : $EXTRA_PROMPT"
log "démarrage du serveur Qwen4 128K (température $TEMP, effort $EFFORT)"
if ! QWEN4_TEMP="$TEMP" /Users/you/.local/bin/qwen4-128k "$EFFORT" > "$R/server-start.txt" 2>&1; then
  log "ÉCHEC du démarrage du serveur"; cat "$R/server-start.txt" >> "$B/night.log"; touch "$R/FAILED"; exit 1
fi
SLOG=$(ls -t /Users/you/llm-models/logs/qwen4-128k-*.log | head -1)
PROXY_LOG="$R/proxy.jsonl" BENCH_TEMP="$TEMP" BENCH_EFFORT="$EFFORT" /opt/homebrew/bin/node "$B/proxy.mjs" > "$R/proxy.out" 2>&1 &
PROXY=$!
sleep 1
START=$(date +%s)
touch "$R/.start"
log "lancement de $H sur la tâche $TASK (max $TMIN min)"
/usr/bin/perl -e 'setpgrp(0,0); exec @ARGV' "$B/harness.sh" "$H" "$W" "$HH" "$P" "$EFFORT" > "$R/harness.out" 2>&1 < /dev/null &
HP=$!
# Relevé mémoire/thermique toutes les 15 s (mem.csv)
"$B/memlog.sh" "$HP" "$(cat /Users/you/llm-models/logs/qwen4.pid 2>/dev/null)" "$R/mem.csv" > /dev/null 2>&1 &
MEMP=$!
TIMEOUT=0; LIM=$((TMIN*60))
while kill -0 $HP 2>/dev/null; do
  sleep 10
  if [ $(( $(date +%s) - START )) -ge $LIM ]; then
    TIMEOUT=1; log "temps max atteint, arrêt du harness"
    kill -TERM -$HP 2>/dev/null; sleep 10; kill -KILL -$HP 2>/dev/null; break
  fi
  IDLE=$(( $(date +%s) - $(stat -f %m "$SLOG") ))
  if [ $IDLE -ge 1200 ]; then
    TIMEOUT=2; log "bloqué : aucune activité du serveur depuis 20 min, arrêt du harness"
    kill -TERM -$HP 2>/dev/null; sleep 10; kill -KILL -$HP 2>/dev/null; break
  fi
done
wait $HP 2>/dev/null; EXIT=$?
kill $MEMP 2>/dev/null
END=$(date +%s)
# Processus restés en vie avec le HOME isolé de ce run (passerelles, serveurs de fond…)
for pid in $(ps -axeww -o pid,command | grep -F "$HH" | grep -v grep | awk '{print $1}'); do
  [ "$pid" != "$$" ] && kill "$pid" 2>/dev/null
done
cleanup
kill $PROXY 2>/dev/null
# Ce que le harness a laissé directement dans /tmp (hors de son dossier) : déplacé dans le run, pour ne pas contaminer le suivant
mkdir -p "$R/tmp-artifacts"
find /private/tmp -mindepth 1 -maxdepth 1 -user "$(id -un)" -newer "$R/.start" \( -type f -o -type d \) \
  ! -name 'claude-*' ! -name 'cc-socks' ! -name '.dotnet' ! -name 'bench-harness-uv-cache' \
  -exec mv {} "$R/tmp-artifacts/" \; 2>/dev/null
rmdir "$R/tmp-artifacts" 2>/dev/null
cp "$SLOG" "$R/server.log"
cp -cR "$W" "$R/work"
cat > "$R/meta.json" <<EOF
{"id":"$ID","task":"$TASK","harness":"$H","temp":"$TEMP","effort":"$EFFORT","start":$START,"end":$END,"seconds":$((END-START)),"exit":$EXIT,"timeout":$TIMEOUT}
EOF
if [ "$TASK" = agenda ]; then "$B/hidden/agenda/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; log "$(head -1 "$R/grade.txt")"; fi
[ "$TASK" = minisql ] && { "$B/hidden/minisql/grade.sh" "$R/work" "$R/harness.out" > "$R/grade.txt" 2>&1; log "$(head -1 "$R/grade.txt")"; }
[ "$TASK" = cmark ] && { "$B/hidden/cmark/grade.sh" "$R/work" "$R/harness.out" > "$R/grade.txt" 2>&1; log "$(head -1 "$R/grade.txt")"; }
for T in devfix devrules; do [ "$TASK" = $T ] && { "$B/hidden/$T/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; log "$(head -1 "$R/grade.txt")"; }; done
for T in clickfix tomlfix mdfix; do [ "$TASK" = $T ] && { "$B/hidden/$T/grade.sh" "$R/work" > "$R/grade.txt" 2>&1; log "$(head -1 "$R/grade.txt")"; }; done
if [ "$TASK" = bugfix ]; then /usr/bin/perl -e 'alarm 300; exec @ARGV' /opt/homebrew/bin/node "$B/hidden/bugfix/grade.mjs" "$R/work" > "$R/grade.txt" 2>&1; log "$(head -1 "$R/grade.txt")"; fi
/opt/homebrew/bin/python3 "$B/summarize.py" "$R" > "$R/summary.txt" 2>&1
# Mémoire, vitesse et acceptation DFlash, par run et par tour (ajouté le 2026-12-07)
/opt/homebrew/bin/python3 "$B/stats-run.py" "$R" --tours > "$R/stats.txt" 2>&1
log "$(sed -n 2,4p "$R/stats.txt" | tr -s ' ' | tr '\n' ' ')"
log "fini en $(( (END-START)/60 )) min (code $EXIT, temps max dépassé : $TIMEOUT)"
touch "$R/DONE"
