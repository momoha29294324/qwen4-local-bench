#!/bin/bash
# 2e machine (2026-12-05) : benchmarks de 2 finalistes, pendant que la 1re fait les autres.
set -u
G="$(cd "$(dirname "$0")" && pwd)"; cd "$G"; . ./env.sh
LOG="$G/results/session1b.log"; mkdir -p results; log(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
log "=== 2e machine ==="
for n in mmproj ud_iq3_xxs ud_iq2_m ple_sq2; do ./download.sh $n >> "$LOG" 2>&1 & done; wait
mkdir -p models/_trunks
ln -sf "$G/models/ud_iq2_m/UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf" models/_trunks/ud_iq2_m-00001-of-00002.gguf
ln -sf "$G/models/ud_iq3_xxs/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf" models/_trunks/ud_iq3_xxs-00001-of-00002.gguf
NORMAL="mmlu_pro_en,mmlu_prox_fr,aime,humanevalplus,ifeval,vision_web,vision_mmstar"
for n in ud_iq2_m iq3xxs_ple_sq2; do
  log "étage 2 : $n"; "$G/bench2/run_stage2.sh" "$n" --suites "$NORMAL" >> "$LOG" 2>&1 || log "étage 2 : $n en erreur"
done
log "=== FINI ==="; touch "$G/results/FINISHED"
