#!/bin/bash
# Suite de la session 2 (demande de Mohamed, 2026-12-07) : benchmarks complets de UD-IQ4_XS (s'il a sauté) et UD-Q3_K_XL.
# Attend la fin de session2.sh (results/FINISHED), puis tourne ; marque results/FINISHED2 à la fin.
set -u
G="$(cd "$(dirname "$0")" && pwd)"; cd "$G"; . ./env.sh
export MODELS_TSV="$G/models2.tsv" CANDS="$G/kld/candidates2.tsv" HF_REVISION=85a51187d937d87d799be9a10fa30732ee31432c G
LOG="$G/results/session2.log"; log(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
while [ ! -e "$G/results/FINISHED" ]; do sleep 30; done
log "=== suite (session2b) : UD-IQ4_XS et UD-Q3_K_XL ==="
"$G/download.sh" ud_q3_k_xl >> "$LOG" 2>&1 || log "ud_q3_k_xl : téléchargement en échec"
NORMAL="mmlu_pro_en,mmlu_prox_fr,aime,humanevalplus,ifeval,vision_web,vision_mmstar"
for n in ud_iq4_xs ud_q3_k_xl; do
  [ -e "$(python3 resolve.py $n | sed -n 1p)" ] || { log "$n : modèle absent, sauté"; continue; }
  log "contexte long (~110K) : $n"; LONG=1 "$G/bench2/run_stage2.sh" "$n" --suites longctx >> "$LOG" 2>&1 || log "longctx : $n en erreur"
  log "étage 2 : $n"; "$G/bench2/run_stage2.sh" "$n" --suites "$NORMAL" >> "$LOG" 2>&1 || log "étage 2 : $n en erreur"
done
NLTK_DATA="$G/.nltk_data" "$G/.venv/bin/python" "$G/bench2/bench2.py" --summary "$G/results/bench2" | tee "$G/results/bench2-table.md" >> "$LOG"
log "=== SUITE FINIE ==="; touch "$G/results/FINISHED2"
