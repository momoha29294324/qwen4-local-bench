#!/bin/bash
# Variantes de réglage sur la version actuelle (ud_iq3_xxs), après la file principale : score + tokens générés (= temps sur le Mac)
set -u
G="$(cd "$(dirname "$0")" && pwd)"; cd "$G"; . ./env.sh
LOG="$G/results/variantes.log"; log(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
log "attente de la fin de la file principale"
while [ ! -e "$G/results/FINISHED" ]; do sleep 30; done
SUITES="mmlu_pro_en,humanevalplus,ifeval"
log "variante xhigh"; "$G/bench2/run_stage2.sh" "ud_iq3_xxs@xhigh" --suites "$SUITES" --effort xhigh --max-tokens 20000 >> "$LOG" 2>&1 || log "xhigh en erreur"
log "=== variantes FINIES ==="; touch "$G/results/VARIANTES_FINIES"
