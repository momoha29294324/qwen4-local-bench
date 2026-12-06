#!/bin/bash
# Session GPU n° 1 : téléchargements en parallèle, étage 1 (KLD), étage 2 (benchmarks des finalistes), puis FINI.
# Lancer dans tmux : tmux new -d -s banc "bash /root/gpu/session1.sh"   — suivre : tail -f /root/gpu/results/session1.log
# BUDGET_H : plus aucune nouvelle étape après ce nombre d'heures (défaut 7,5).
set -u
G="$(cd "$(dirname "$0")" && pwd)"; cd "$G"; . ./env.sh
BUDGET_H=${BUDGET_H:-8}; T0=$(date +%s); LOG="$G/results/session1.log"; mkdir -p results
log(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
left(){ python3 -c "print(round($BUDGET_H - ($(date +%s) - $T0) / 3600, 2))"; }
over(){ python3 -c "import sys; sys.exit(0 if ($(date +%s) - $T0) / 3600 > $BUDGET_H else 1)"; }
log "=== session 1 : budget $BUDGET_H h ==="
# 1. téléchargements, dans l'ordre où l'étage 1 en a besoin, 3 à la fois
( for n in mmproj ref_q8 ud_iq3_xxs ple_q8 ple_q5_1 ple_mxfp4 ple_sq2 ple_q1 ud_iq2_m ud_q2_k_xl ud_iq3_s ud_iq4_xs klx_iq1_m klx_iq2_s ggml_q2_k ad_iq2_q2 apex_mini apex_nano maxq16; do
    while [ "$(jobs -rp | wc -l)" -ge 3 ]; do sleep 5; done
    "$G/download.sh" "$n" >> "$LOG" 2>&1 &
  done; wait; log "téléchargements finis"; df -h "$G" | tail -1 >> "$LOG" ) &
# 2. étage 1
log "étage 1 (KLD)"; "$G/kld/run_kld.sh" >> "$LOG" 2>&1; log "étage 1 fini"
# 3. finalistes : le cœur actuel + les 4 meilleurs (KLD moyen) parmi ceux qui tiennent sur le Mac (finalists.txt écrit à la main l'emporte)
if [ ! -s "$G/finalists.txt" ]; then
  python3 - "$G" <<'EOF' > "$G/finalists.txt"
import json, sys, collections
G = sys.argv[1]
MAC_OK = {'iq3xxs_experts6','ud_iq3_xxs','ud_iq2_m','ud_q2_k_xl','klx_iq1_m','ggml_q2_k','ad_iq2_q2','apex_mini','apex_nano','maxq16_sq2','maxq16_iq4nl','iq3xxs_ple_sq2','ud_iq3_s'}
k = collections.defaultdict(list)
for l in open(G + '/results/kld.jsonl'):
    r = json.loads(l)
    if r['mode'] == 'eval' and r.get('kld_mean') is not None: k[r['name']].append(r['kld_mean'])
best = sorted((sum(v)/len(v), n) for n, v in k.items() if n in MAC_OK and n != 'ud_iq3_xxs')[:4]
print('ud_iq3_xxs'); [print(n) for _, n in best]
EOF
fi
log "finalistes : $(paste -sd' ' "$G/finalists.txt")"
# 4. étage 2 — d'abord le contexte très long (l'utilisateur travaille en 128K), puis le coût du cache 4 bits, puis les autres benchmarks
NORMAL="mmlu_pro_en,mmlu_prox_fr,aime,humanevalplus,ifeval,vision_web,vision_mmstar"
for n in $(cat "$G/finalists.txt"); do
  if over; then log "budget atteint : arrêt avant longctx de $n"; break; fi
  log "contexte long (~110K) : $n (reste $(left) h)"; LONG=1 "$G/bench2/run_stage2.sh" "$n" --suites longctx >> "$LOG" 2>&1 || log "longctx : $n en erreur"
done
for kv in q8_0 f16; do
  over && break
  log "contexte long, cache $kv au lieu de q4 : ud_iq3_xxs"; LONG=1 KV="-ctk $kv -ctv $kv" "$G/bench2/run_stage2.sh" "ud_iq3_xxs@kv$kv" --suites longctx >> "$LOG" 2>&1
done
for n in $(cat "$G/finalists.txt"); do
  if over; then log "budget atteint : étage 2 arrêté avant $n"; break; fi
  log "étage 2 : $n (reste $(left) h)"; "$G/bench2/run_stage2.sh" "$n" --suites "$NORMAL" >> "$LOG" 2>&1 || log "étage 2 : $n en erreur"
done
# (MTP retirée le 2026-12-05 : elle plante au-delà de ~32K sur le Mac, et l'utilisateur travaille en 128K)
NLTK_DATA="$G/.nltk_data" "$G/.venv/bin/python" "$G/bench2/bench2.py" --summary "$G/results/bench2" | tee "$G/results/bench2-table.md" >> "$LOG"
log "=== FINI (durée $(( ($(date +%s) - T0) / 60 )) min) ==="; touch "$G/results/FINISHED"
