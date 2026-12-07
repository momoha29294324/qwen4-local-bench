#!/bin/bash
# Étage 2 pour une version : lance llama-server (8 requêtes en parallèle), pose toutes les questions, arrête le serveur.
# Usage : run_stage2.sh NOM [options bench2 en plus]
set -u
G="$(cd "$(dirname "$0")/.." && pwd)"; . "$G/env.sh"; NAME="$1"; shift
BASE_NAME=${NAME%%@*}   # NOM@étiquette : même modèle, autre réglage serveur (SERVER_EXTRA), résultats séparés
MODEL=$(python3 "$G/resolve.py" "$BASE_NAME" | sed -n 1p); OPTS=$(python3 "$G/resolve.py" "$BASE_NAME" | sed -n 2p)
[ -e "$MODEL" ] || { echo "modèle absent : $MODEL"; exit 1; }
LOG="$G/results/stage2-logs/$NAME-server.log"; mkdir -p "$(dirname "$LOG")"
# 8 emplacements × 24K de contexte ; mêmes réglages d'échantillonnage que sur le Mac (temp 0,6, top_p 0,95, top_k 20)
# les yeux (mmproj F16, le même que sur le Mac), images plafonnées à 1024 tokens comme sur le Mac
VIS=(); MMP="$G/models/mmproj/mmproj-F16.gguf"; [ -e "$MMP" ] && VIS=(--mmproj "$MMP" --image-max-tokens 1024)
# LONG=1 : test en contexte très long, 2 emplacements de 131 072 (le réglage 128K de Mohamed) ; sinon 32 emplacements de 24 576.
# Si le serveur ne démarre pas (mémoire : le cœur BF16 laisse ~24 Go), on réessaie avec moitié moins d'emplacements.
if [ "${LONG:-0}" = 1 ]; then CONFS="${NP_CTX:-2:262144 1:131072}"; else CONFS="${NP_CTX:-32:786432 16:393216 8:196608}"; fi
UP=0
for conf in $CONFS; do
  NP=${conf%%:*}; CTX=${conf#*:}
  echo "$(date '+%T') serveur : $NP emplacements, contexte total $CTX" >> "$LOG"
  "$BIN/llama-server" -m "$MODEL" $OPTS ${SERVER_EXTRA:-} "${VIS[@]}" ${KV:--ctk q4_0 -ctv q4_0} -ngl 99 -fa on -np $NP -c $CTX --temp 0.6 --top-p 0.95 --top-k 20 --min-p 0 \
    --alias qwen4 --host 127.0.0.1 --port 8080 >> "$LOG" 2>&1 &
  SP=$!
  for _ in $(seq 1 300); do curl -sf http://127.0.0.1:8080/health >/dev/null && { UP=1; break; }; kill -0 $SP 2>/dev/null || break; sleep 2; done
  [ $UP = 1 ] && break
  kill $SP 2>/dev/null; wait $SP 2>/dev/null; echo "$(date '+%T') serveur pas démarré avec $NP emplacements" | tee -a "$LOG"
done
[ $UP = 1 ] || { echo "serveur mort à chaque essai, voir $LOG"; exit 1; }
NLTK_DATA="$G/.nltk_data" "$G/.venv/bin/python" "$G/bench2/bench2.py" --url http://127.0.0.1:8080 --name "$NAME" --parallel $NP --out "$G/results/bench2" "$@"
CODE=$?
kill $SP; wait $SP 2>/dev/null
exit $CODE
