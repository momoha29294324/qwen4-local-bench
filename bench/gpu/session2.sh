#!/bin/bash
# Session GPU n° 2 (2026-12-07) : KLD contre le BF16 (courbe des cœurs + contrôles), puis benchmarks du BF16 et du meilleur Q4.
# Lancer dans tmux : tmux new -d -s banc "bash /root/gpu/session2.sh"   — suivre : tail -f /root/gpu/results/session2.log
# BUDGET_H : plus aucune nouvelle étape après ce nombre d'heures (défaut 4,5). Répétition sans GPU : DRY=1 (téléchargements vides).
set -u
G="$(cd "$(dirname "$0")" && pwd)"; cd "$G"; . ./env.sh
export MODELS_TSV="$G/models2.tsv" CANDS="$G/kld/candidates2.tsv" HF_REVISION=85a51187d937d87d799be9a10fa30732ee31432c G
BUDGET_H=${BUDGET_H:-4.5}; T0=$(date +%s); LOG="$G/results/session2.log"; mkdir -p results
log(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
left(){ python3 -c "print(round($BUDGET_H - ($(date +%s) - $T0) / 3600, 2))"; }
enough(){ python3 -c "import sys; sys.exit(0 if $BUDGET_H - ($(date +%s) - $T0) / 3600 >= $1 else 1)"; }   # reste-t-il au moins $1 h ?
log "=== session 2 : budget $BUDGET_H h ==="
df -h "$G" | tail -1 >> "$LOG"

# 1. téléchargements, dans l'ordre où l'étage 1 en a besoin, 3 à la fois (download.sh attend s'il manque de place)
( for n in ple_bf16 bf16_core ple_iq4nl mmproj q8_core ud_iq2_m ud_iq4_xs ud_q4_k_xl ud_iq3_xxs ud_q3_k_xl ud_iq2_xxs ud_q5_k_xl; do
    while [ "$(jobs -rp | wc -l)" -ge 3 ]; do sleep 5; done
    "$G/download.sh" "$n" >> "$LOG" 2>&1 &
  done; wait; log "téléchargements finis"; df -h "$G" | tail -1 >> "$LOG" ) &

# 2. avant tout calcul : le cœur BF16 se charge-t-il avec --ple sans sa partie 3 ? (sinon on prend la partie 3 et on refait l'essai)
REF_M=$(python3 resolve.py ref | sed -n 1p); REF_O=$(python3 resolve.py ref | sed -n 2p)
for f in "$REF_M" "$G/models/ple_bf16/engram/Qwen4-35B-A3B-engram-BF16.gguf_file"; do
  for _ in $(seq 1 720); do [ -e "$f" ] && [ -e "$(dirname "$(dirname "$f")")/.DONE" ] && break; sleep 10; done
done
probe(){ "$BIN/llama-perplexity" -m "$REF_M" $REF_O -f "$G/corpus/fr_pro.txt" -c 2048 --chunks 1 -b 2048 -ub 512 -ngl 99 -fa on > "$G/results/probe-ref.log" 2>&1 \
  && grep -q -E "Final estimate|estimated PPL|\[1\]" "$G/results/probe-ref.log"; }
if probe; then log "référence BF16 : chargement OK sans la partie 3"
else
  log "référence BF16 : échec sans la partie 3 (voir results/probe-ref.log), on télécharge la partie 3 (41 Go)"
  "$G/download.sh" bf16_part3 >> "$LOG" 2>&1
  ln -sf "$G/models/bf16_part3/BF16/Qwen4-35B-A3B-BF16-00003-of-00003.gguf" "$(dirname "$REF_M")/"
  probe && log "référence BF16 : chargement OK avec la partie 3" || { log "ERREUR : la référence BF16 ne se charge pas, arrêt"; touch results/FINISHED; exit 1; }
fi
grep -E "CUDA0 model buffer|CPU_Mapped model buffer|per_layer_token_embd" "$G/results/probe-ref.log" | head -5 >> "$LOG"

# disque juste (421 Go libres) : un cœur qui ne sert qu'au KLD est effacé dès que sa mesure est faite
( while [ ! -e "$G/results/kld-table.md" ]; do
    for n in ud_iq2_xxs ud_iq2_m ud_iq3_xxs ud_q3_k_xl ud_q5_k_xl; do
      [ -e "$G/results/kld-done/$n" ] && [ -d "$G/models/$n" ] && rm -rf "$G/models/$n" && log "effacé après KLD : $n"
    done
    [ -e "$G/results/kld-done/q8_core" ] && [ -e "$G/results/kld-done/q8_bf16ple" ] && [ -d "$G/models/q8_core" ] && rm -rf "$G/models/q8_core" && log "effacé après KLD : q8_core"
    sleep 20
  done ) &

# 3. étage 1 : KLD (référence, contrôles, puis la courbe des cœurs)
log "étage 1 (KLD contre le BF16)"; "$G/kld/run_kld.sh" >> "$LOG" 2>&1; log "étage 1 fini"
cat "$G/results/kld-table.md" >> "$LOG" 2>/dev/null

# 4. le meilleur Q4 (KLD moyen le plus bas) entre UD-IQ4_XS et UD-Q4_K_XL ; l'autre passe ensuite s'il reste le temps
python3 - "$G" > "$G/results/q4-order.txt" <<'EOF'
import json, sys, collections
k = collections.defaultdict(list)
for l in open(sys.argv[1] + '/results/kld.jsonl'):
    r = json.loads(l)
    if r.get('mode') == 'eval' and r.get('kld_mean') is not None: k[r['name']].append(r['kld_mean'])
q4 = sorted(((sum(v) / len(v), n) for n, v in k.items() if n in ('ud_iq4_xs', 'ud_q4_k_xl')))
for _, n in q4: print(n)
EOF
log "ordre des Q4 : $(paste -sd' ' "$G/results/q4-order.txt")"

# 5. étage 2 : BF16 d'abord (le plafond, jamais mesuré), puis les Q4. Même protocole que la session 1 (cache 4 bits, temp 0,6).
NORMAL="mmlu_pro_en,mmlu_prox_fr,aime,humanevalplus,ifeval,vision_web,vision_mmstar"
for n in bf16 $(cat "$G/results/q4-order.txt"); do
  need=1.3; [ "$n" = bf16 ] && need=1.6   # durée d'un passage complet (session 1 : ~1 h par cœur ; BF16 plus lent)
  if ! enough $need; then log "budget : $n sauté (reste $(left) h, il faut ~$need h)"; continue; fi
  log "contexte long (~110K) : $n (reste $(left) h)"; LONG=1 "$G/bench2/run_stage2.sh" "$n" --suites longctx >> "$LOG" 2>&1 || log "longctx : $n en erreur"
  log "étage 2 : $n (reste $(left) h)"; "$G/bench2/run_stage2.sh" "$n" --suites "$NORMAL" >> "$LOG" 2>&1 || log "étage 2 : $n en erreur"
done
NLTK_DATA="$G/.nltk_data" "$G/.venv/bin/python" "$G/bench2/bench2.py" --summary "$G/results/bench2" | tee "$G/results/bench2-table.md" >> "$LOG"
log "=== FINI (durée $(( ($(date +%s) - T0) / 60 )) min) ==="; touch "$G/results/FINISHED"
