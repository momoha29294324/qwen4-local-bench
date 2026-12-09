#!/bin/bash
# Nuit du 2026-12-08 : phase A cmark (Docker arrêté), phase B Terminal-Bench 2.0 (Harbor + Pi + GSQ) jusqu'à 07 h 45.
set -u
B=/Users/you/Documents/bench-harness; TB=$B/tbench
log(){ echo "$(date '+%F %T') [nuit] $*" >> "$B/night.log"; }
/usr/bin/caffeinate -i -s -w $$ &
END_ALL=$(date -j -f '%Y-%m-%d %H:%M' '2026-12-09 07:45' +%s)
DL_A=$(date -j -f '%Y-%m-%d %H:%M' '2026-12-09 04:00' +%s)
log "phase A : cmark (temp 0,8 ×3, verif-python ×2), Docker arrêté"
docker desktop stop >/dev/null 2>&1
"$B/run-all.sh" "$B/queue-nuit-2026-12-08.txt" "$DL_A"
log "phase B : Terminal-Bench, démarrage de Docker"
docker desktop start >/dev/null 2>&1
for i in $(seq 1 60); do docker info >/dev/null 2>&1 && break; sleep 5; done
if ! docker info >/dev/null 2>&1; then log "Docker ne démarre pas : phase B annulée"; /Users/you/.local/bin/services-reprise >/dev/null 2>&1; exit 1; fi
QWEN4_TEMP=1.0 /Users/you/.local/bin/qwen4-128k high >> "$B/night.log" 2>&1 || { log "ÉCHEC serveur"; exit 1; }
mkdir -p "$TB/nuit"
pkill -f "$B/proxy.mjs" 2>/dev/null; sleep 1
PROXY_LOG="$TB/nuit/proxy.jsonl" BENCH_TEMP=1.0 BENCH_EFFORT=high /opt/homebrew/bin/node "$B/proxy.mjs" > "$TB/nuit/proxy.out" 2>&1 &
PX=$!
sleep 2
cd "$TB"
ARGS=()
for t in $(cat "$TB/taches-nuit.txt"); do ARGS+=(-i "$t"); done
OPENAI_API_KEY=local /Users/you/.local/bin/harbor run -p "$TB/dataset/terminal-bench" "${ARGS[@]}" -a pi -m openai/qwen4 \
  --base-url http://host.docker.internal:8003/v1 --api-key-name OPENAI_API_KEY --ak model_api=openai-completions \
  --ak reasoning_effort=high --ak context_window=131072 --ak max_output_tokens=65536 --ak version=1.8.0 \
  -n 1 -y -q --agent-timeout-multiplier 2 --job-name nuit-2026-12-08 -o "$TB/jobs" > "$TB/nuit/harbor.out" 2>&1 &
HP=$!
log "Harbor lancé ($(wc -w < "$TB/taches-nuit.txt") tâches, délai agent ×2)"
while kill -0 $HP 2>/dev/null; do
  sleep 30
  if [ "$(date +%s)" -ge "$END_ALL" ]; then
    log "07 h 45 atteint : arrêt de Harbor"
    kill -INT $HP 2>/dev/null; sleep 90; kill -TERM $HP 2>/dev/null; sleep 10; kill -KILL $HP 2>/dev/null
    break
  fi
done
wait $HP 2>/dev/null
log "Harbor terminé : $(grep -E 'Mean|Trials' "$TB/nuit/harbor.out" | tail -2 | tr -s ' ' | tr '\n' ' ')"
docker rm -f $(docker ps -aq) >/dev/null 2>&1
kill $PX 2>/dev/null
/Users/you/.local/bin/qwen4-stop --quiet 2>/dev/null
docker desktop stop >/dev/null 2>&1
/Users/you/.local/bin/services-reprise >/dev/null 2>&1
date '+%F %T' > "$TB/nuit/FINI"
log "=== nuit finie : serveur arrêté, Docker arrêté, services relancés ==="
