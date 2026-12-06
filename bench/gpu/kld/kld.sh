#!/bin/bash
# Étage 1 : écart (KLD) d'une version du modèle avec la référence, par catégorie de texte.
#   kld.sh base NOM MODELE [options llama...]   -> calcule les logits de référence (une seule fois)
#   kld.sh eval NOM MODELE [options llama...]   -> compare une version à la référence, écrit results/kld.jsonl
# Variables : G (racine, défaut /data/gpu), BIN (dossier des binaires llama.cpp), CATS (catégories)
set -u
MODE="$1"; NAME="$2"; MODEL="$3"; shift 3; EXTRA=("$@")
G="${G:-/data/gpu}"; BIN="${BIN:-$G/llama.cpp/build/bin}"
CORPUS="$G/corpus"; BASE="$G/kld-base"; LOGS="$G/results/kld-logs/$NAME"; OUT="$G/results/kld.jsonl"
mkdir -p "$BASE" "$LOGS" "$G/results"
CATS="${CATS:-fr_wiki fr_pro code_py code_web agent long_fr long_code}"
for cat in $CATS; do
  # llama-perplexity veut au moins 2 × contexte tokens : fr_pro (~6K tokens) passe en 2048
  case "$cat" in long_*) CTX=32768 ;; fr_pro) CTX=2048 ;; *) CTX=4096 ;; esac
  T0=$(date +%s)
  if [ "$MODE" = base ]; then
    "$BIN/llama-perplexity" -m "$MODEL" "${EXTRA[@]}" -f "$CORPUS/$cat.txt" -c $CTX -b 2048 -ub 512 -ngl 99 -fa on \
      --kl-divergence-base "$BASE/$cat.kld" > "$LOGS/$cat.log" 2>&1
  else
    "$BIN/llama-perplexity" -m "$MODEL" "${EXTRA[@]}" -f "$CORPUS/$cat.txt" -c $CTX -b 2048 -ub 512 -ngl 99 -fa on \
      --kl-divergence-base "$BASE/$cat.kld" --kl-divergence > "$LOGS/$cat.log" 2>&1
  fi
  CODE=$?
  # llama-perplexity sort parfois en code 0 malgré une erreur : on vérifie nous-mêmes
  if [ "$MODE" = base ] && [ "$(stat -c %s "$BASE/$cat.kld" 2>/dev/null || stat -f %z "$BASE/$cat.kld")" -lt 1000000 ]; then CODE=97; fi
  grep -q -E "^\S+ E " "$LOGS/$cat.log" && [ "$CODE" = 0 ] && CODE=98
  python3 "$G/kld/parse_kld.py" "$NAME" "$cat" "$LOGS/$cat.log" "$CODE" "$(( $(date +%s) - T0 ))" "$MODE" >> "$OUT"
  tail -1 "$OUT"
done
