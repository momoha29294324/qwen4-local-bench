#!/bin/bash
# Mac : nuit Terminal-Bench complet sur MoServer (2026-12-09). Usage : nuit-tb-moserver.sh [NOM_DU_JOB] (défaut tb-complet-1)
# Qwen (GSQ quotidien, temp 1,0, effort high) tourne ici ; MoServer fait tourner les tâches dans Docker et joint Qwen par Tailscale.
set -u
B=/Users/you/Documents/bench-harness; TB=$B/tbench; JOB="${1:-tb-complet-1}"
log(){ echo "$(date '+%F %T') [tb-moserver] $*" >> "$B/night.log"; }
/usr/bin/caffeinate -i -s -w $$ &
if [ "$(date +%H)" -lt 12 ]; then END=$(date -j -f '%Y-%m-%d %H:%M' "$(date +%Y-%m-%d) 07:45" +%s); else END=$(date -j -v+1d -f '%Y-%m-%d %H:%M' "$(date +%Y-%m-%d) 07:45" +%s); fi
log "=== début, job $JOB, arrêt prévu $(date -r $END '+%d/%m %H:%M') ==="
/Users/you/.local/bin/services-pause >/dev/null 2>&1
QWEN4_TEMP=1.0 /Users/you/.local/bin/qwen4-128k high >> "$B/night.log" 2>&1 || { log "ÉCHEC serveur Qwen"; /Users/you/.local/bin/services-reprise >/dev/null 2>&1; exit 1; }
mkdir -p "$TB/$JOB"; pkill -f "$B/proxy.mjs" 2>/dev/null; sleep 1
PROXY_HOST=MAC_TAILSCALE_IP PROXY_PORT=18003 PROXY_LOG="$TB/$JOB/proxy.jsonl" BENCH_TEMP=1.0 BENCH_EFFORT=high \
  /opt/homebrew/bin/node "$B/proxy.mjs" > "$TB/$JOB/proxy.out" 2>&1 &
PX=$!; sleep 2
curl -s -m 10 -o /dev/null http://MAC_TAILSCALE_IP:18003/v1/models || { log "proxy injoignable sur Tailscale"; }
ssh -o BatchMode=yes moserver "systemd-run --user --unit=tb-$JOB --collect /home/you/tbench/lancer.sh $JOB" >> "$B/night.log" 2>&1 || { log "ÉCHEC du lancement sur MoServer"; }
sleep 30
while :; do
  ST=$(ssh -o BatchMode=yes -o ConnectTimeout=20 moserver "systemctl --user is-active tb-$JOB 2>/dev/null; cat ~/tbench/jobs/$JOB.FINI 2>/dev/null" 2>/dev/null)
  case "$ST" in *OK*|*ECHEC*) break ;; esac
  if [ -n "$ST" ] && ! echo "$ST" | grep -qE '^(active|activating)'; then break; fi
  if [ "$(date +%s)" -ge "$END" ]; then
    log "07 h 45 : arrêt du passage (il reprendra la nuit suivante)"
    ssh -o BatchMode=yes moserver "systemctl --user kill --signal=SIGINT tb-$JOB; sleep 90; systemctl --user stop tb-$JOB; docker ps -a --format '{{.Names}}' | grep -E '__[a-z0-9]{6,8}__' | xargs -r docker rm -f; docker rm -f tb-veille" >/dev/null 2>&1
    break
  fi
  sleep 60
done
rsync -a moserver:tbench/jobs/ "$TB/jobs-moserver/" 2>/dev/null
rsync -a moserver:tbench/tb.log "$TB/jobs-moserver/" 2>/dev/null
log "résultat : $(ssh -o BatchMode=yes moserver "tail -2 ~/tbench/tb.log" 2>/dev/null | tr '\n' ' ')"
kill $PX 2>/dev/null
/Users/you/.local/bin/qwen4-stop --quiet 2>/dev/null
/Users/you/.local/bin/services-reprise >/dev/null 2>&1
log "=== fin : Qwen arrêté, services relancés ==="
