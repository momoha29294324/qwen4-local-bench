#!/bin/bash
# Installation du banc sur une machine Verda neuve (Ubuntu + pilote NVIDIA). Le dossier gpu/ a été copié avant (rsync depuis le Mac).
# Usage : cd /root/gpu && bash setup_verda.sh        (sans GPU, pour tester le reste : NO_GPU=1 bash setup_verda.sh)
set -euo pipefail
G="$(cd "$(dirname "$0")" && pwd)"; cd "$G"
REL=${LLAMA_REL:-b13005}
mkdir -p results models
log(){ echo "$(date '+%F %T') $*" | tee -a "$G/results/setup.log"; }
log "=== installation (llama.cpp $REL) ==="
command -v rsync >/dev/null && command -v tmux >/dev/null && python3 -c 'import venv' 2>/dev/null || { log "paquets système"; apt-get update -qq && apt-get install -y -qq rsync tmux python3-venv git curl >/dev/null; }
if [ "${NO_GPU:-0}" != 1 ]; then
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader | tee -a results/setup.log
  CUDA_DRV=$(nvidia-smi | grep -o 'CUDA Version: [0-9.]*' | awk '{print $3}')
  # binaires officiels : CUDA 13.5 si le pilote le permet, sinon 12.8
  if [ "$(printf '%s\n13.5\n' "$CUDA_DRV" | sort -V | head -1)" = 13.5 ]; then CV=13.5; else CV=12.8; fi
  log "pilote CUDA $CUDA_DRV -> binaires llama.cpp CUDA $CV"
  U=https://github.com/ggml-org/llama.cpp/releases/download/$REL
  curl -sSL -o /tmp/llama.tgz "$U/llama-$REL-bin-ubuntu-cuda-$CV-x64.tar.gz"
  curl -sSL -o /tmp/cudart.tgz "$U/cudart-llama-$REL-bin-ubuntu-cuda-$CV-x64.tar.gz"
  rm -rf llama && mkdir -p llama && tar xzf /tmp/llama.tgz -C llama && tar xzf /tmp/cudart.tgz -C llama
  BIN="$G/$(dirname "$(cd "$G" && find llama -name llama-server -type f | head -1)")"
  CUDART="$G/$(cd "$G" && find llama -name 'libcudart.so*' | head -1 | xargs dirname)"   # bibliothèques CUDA, dans un dossier à part
  echo "export BIN=$BIN; export LD_LIBRARY_PATH=$BIN:$CUDART:\${LD_LIBRARY_PATH:-}" > env.sh
  . ./env.sh
  "$BIN/llama-server" --version 2>&1 | tail -2 | tee -a results/setup.log
  "$BIN/llama-server" --list-devices 2>&1 | tail -3 | tee -a results/setup.log
  "$BIN/llama-server" --list-devices 2>&1 | grep -q -i cuda || { log "ERREUR : llama.cpp ne voit pas la carte graphique"; exit 1; }
  for t in llama-server llama-perplexity llama-quantize llama-imatrix llama-gguf-split; do [ -x "$BIN/$t" ] || { log "MANQUE $t"; exit 1; }; done
fi
# sources de llama.cpp (script de conversion HF -> GGUF, pour REAP)
python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
if [ "${SKIP_CONVERT:-0}" != 1 ]; then   # sources + dépendances de conversion (servent aux versions maison, session 2)
  [ -d llama-src ] || git clone -q --depth 1 --branch "$REL" https://github.com/ggml-org/llama.cpp llama-src
  .venv/bin/pip install -q -r llama-src/requirements/requirements-convert_hf_to_gguf.txt || log "avertissement : dépendances de conversion incomplètes"
fi
NLTK_DATA="$G/.nltk_data" .venv/bin/python -c "import nltk; nltk.download('punkt_tab', download_dir='$G/.nltk_data', quiet=True)"
df -h "$G" | tail -1 | tee -a results/setup.log
log "=== installation finie ==="
