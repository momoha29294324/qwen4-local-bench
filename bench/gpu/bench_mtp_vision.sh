#!/bin/bash
# Bench MTP + vision en 128K (2026-12-05 soir), MacBook M5 24 Go, UD-IQ2_M + table PLE + b13005, via le vrai script qwen4-serve.sh.
#   A  = MTP sans vision (référence refaite dans les mêmes conditions)
#   B  = MTP + vision : 4 questions avec image d'abord (pic mémoire des yeux), puis les mêmes mesures de vitesse
#   A2 = MTP sans vision à 48K, contrôle de dérive (chauffe, cache)
set -u
G="$HOME/Documents/bench-harness/gpu"
OUT="$G/results/mtp-vision"; mkdir -p "$OUT"
PY="$G/.venv/bin/python"
swap()     { sysctl -n vm.swapusage | sed -E 's/.*used = ([0-9.]+M).*/\1/'; }
swapouts() { vm_stat | awk '/Swapouts/ {gsub("\\.","",$2); print $2}'; }
etat()     { echo "$(date +%H:%M:%S) swap $(swap) swapouts $(swapouts) $(memory_pressure | tail -1)"; }

cfg() { # étiquette vision tailles
  local label=$1 vis=$2 sizes=$3
  echo; echo "=== $label (vision $vis) début : $(etat)"
  QWEN4_VISION=$vis QWEN4_MTP=1 "$HOME/llm-models/qwen4-serve.sh" 128k high || { echo "ÉCHEC du lancement $label"; return 1; }
  local LOG; LOG=$(ls -t "$HOME/llm-models/logs"/qwen4-128k-*.log | head -1)
  sleep 5
  if [ "$vis" = 1 ]; then
    "$PY" "$G/bench2/bench2.py" --url http://127.0.0.1:8002 --name "$label" --suites vision_mmstar --limit 4 --parallel 1 --max-tokens 6144 --out "$OUT"
    echo "après les images : $(etat)"
  fi
  "$PY" "$G/mac_speed.py" "$label" --ctx 2048 --reps 2
  "$PY" "$G/mac_speed.py" "$label" --ctx "$sizes" --reps 1
  echo "--- $label fin : $(etat)"
  echo "serveur vivant : $(curl -sf http://127.0.0.1:8002/health || echo NON)"
  grep -i -E 'accept|draft acc|n_draft' "$LOG" | tail -4
  grep -i -E 'error|failed|abort' "$LOG" | tail -3
  cp "$LOG" "$OUT/$label.server.log"
}

echo "Bench MTP + vision — $(date)"; echo "départ : $(etat)"
"$HOME/.local/bin/services-pause" || true
cfg iq2m_mtp1_A 0 49152,98304
cfg iq2m_mtp1_vision_B 1 49152,98304
cfg iq2m_mtp1_A2 0 49152
"$HOME/.local/bin/qwen4-stop"
"$HOME/.local/bin/services-reprise" || true
echo; echo "FIN : $(etat)"
"$G/alerte.sh" "Le bench MTP et vision est fini" &
