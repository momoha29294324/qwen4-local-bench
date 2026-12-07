#!/bin/bash
# Étage 1 complet : référence puis chaque ligne de candidates.tsv, dès que ses fichiers sont téléchargés. Reprend où il s'est arrêté.
set -u
G="$(cd "$(dirname "$0")/.." && pwd)"; export G; . "$G/env.sh"; M="$G/models"
declare -A PLE=( [ref]="$M/ref_q8/engram/Qwen4-35B-A3B-engram-BF16.gguf_file" [q8]="$M/ple_q8/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file"
  [q5_1]="$M/ple_q5_1/engram/Qwen4-35B-A3B-engram-Q5_1.gguf_file" [iq4nl]="$M/ud_iq3_xxs/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf"
  [mxfp4]="$M/ple_mxfp4/Qwen4-35B-A3B-engram-MXFP4.gguf" [sq2]="$M/ple_sq2/Qwen4-35B-A3B-engram-SignedQ2_0.gguf" [q1]="$M/ple_q1/Qwen4-35B-A3B-PLE-Q1_0.gguf"
  [bf16]="$M/ple_bf16/engram/Qwen4-35B-A3B-engram-BF16.gguf_file" [e_iq4nl]="$M/ple_iq4nl/engram/Qwen4-35B-A3B-engram-IQ4_NL.gguf_file" )
CANDS="${CANDS:-kld/candidates.tsv}"; [[ "$CANDS" = /* ]] || CANDS="$G/$CANDS"   # session 2 : CANDS=kld/candidates2.tsv
# cœurs seuls (partie 1) dans _trunks/, sans leur partie 2 à côté
mkdir -p "$M/_trunks"
for t in ud_iq2_m:UD-IQ2_M ud_q2_k_xl:UD-Q2_K_XL ud_iq3_s:UD-IQ3_S ud_iq4_xs:UD-IQ4_XS ud_iq3_xxs:UD-IQ3_XXS; do
  n=${t%%:*}; q=${t#*:}; ln -sf "$M/$n/$q/Qwen4-35B-A3B-$q-00001-of-00002.gguf" "$M/_trunks/$n-00001-of-00002.gguf"
done
needs(){ # attend que les fichiers d'une ligne existent (téléchargements en parallèle), 2 h max
  for f in "$@"; do for _ in $(seq 1 720); do [ -e "$f" ] && break; sleep 10; done; [ -e "$f" ] || return 1; done; }
while IFS=$'\t' read -r name model opts; do
  [[ -z "$name" || "$name" == \#* ]] && continue
  [ -e "$G/results/kld-done/$name" ] && continue
  if [ "$name" != ref ] && [ ! -e "$G/results/kld-done/ref" ]; then echo "référence absente : arrêt"; exit 1; fi
  opts_r="$opts"; files=("$M/$model")
  for k in "${!PLE[@]}"; do if [[ "$opts_r" == *"{$k}"* ]]; then opts_r="${opts_r//\{$k\}/${PLE[$k]}}"; files+=("${PLE[$k]}"); fi; done
  needs "${files[@]}" || { echo "$(date '+%T') $name : fichiers manquants, sauté"; continue; }
  echo "$(date '+%T') === $name ==="
  if [ "$name" = ref ]; then "$G/kld/kld.sh" base ref "$M/$model" $opts_r; else "$G/kld/kld.sh" eval "$name" "$M/$model" $opts_r; fi
  mkdir -p "$G/results/kld-done"; touch "$G/results/kld-done/$name"
done < "$CANDS"
python3 "$G/kld/table.py" "$G/results/kld.jsonl" | tee "$G/results/kld-table.md"
