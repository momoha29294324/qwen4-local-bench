#!/bin/bash
# Télécharge un modèle de models.tsv dans models/NOM (reprend si interrompu). Usage : download.sh NOM
set -u
G="$(cd "$(dirname "$0")" && pwd)"; NAME="$1"
LINE=$(awk -F'\t' -v n="$NAME" '$1==n' "$G/models.tsv")
[ -n "$LINE" ] || { echo "inconnu : $NAME"; exit 2; }
REPO=$(echo "$LINE" | cut -f2); INC=$(echo "$LINE" | cut -f3)
[ -e "$G/models/$NAME/.DONE" ] && exit 0
ARGS=(); for p in $INC; do ARGS+=(--include "$p"); done
if [ "${DRY:-0}" = 1 ]; then   # répétition : fichiers vides aux vrais noms, sans rien télécharger
  python3 - "$REPO" "$G/models/$NAME" $INC <<'EOF'
import json, sys, os, fnmatch, urllib.request
repo, dest, pats = sys.argv[1], sys.argv[2], sys.argv[3:]
t = json.load(urllib.request.urlopen(urllib.request.Request(f'https://huggingface.co/api/models/{repo}/tree/main?recursive=1', headers={'User-Agent': 'bench'}), timeout=60))
for f in t:
    if f.get('type') == 'file' and any(fnmatch.fnmatch(f['path'], p) for p in pats):
        p = os.path.join(dest, f['path']); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').close()
EOF
  sleep $((RANDOM % 5)); touch "$G/models/$NAME/.DONE"; echo "$(date '+%T') (répétition) téléchargé : $NAME"; exit 0
fi
# Xet a renvoyé des 429 le 2026-12-04 : téléchargement HTTP classique
for essai in 1 2 3; do
  HF_HUB_DISABLE_XET=1 HF_HUB_ENABLE_HF_TRANSFER=0 "$G/.venv/bin/hf" download "$REPO" "${ARGS[@]}" --local-dir "$G/models/$NAME" > "$G/results/dl-$NAME.log" 2>&1 && { touch "$G/models/$NAME/.DONE"; echo "$(date '+%T') téléchargé : $NAME ($(du -sh "$G/models/$NAME" | cut -f1))"; exit 0; }
  sleep $((essai * 30))
done
echo "$(date '+%T') ÉCHEC du téléchargement : $NAME (voir results/dl-$NAME.log)"; exit 1
