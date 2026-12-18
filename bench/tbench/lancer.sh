#!/bin/bash
# MoServer : lance un passage Terminal-Bench 2.0 complet (2026-12-09). Usage : lancer.sh NOM_DU_JOB
# Qwen tourne sur le Mac (proxy sur MAC_TAILSCALE_IP:18003, Tailscale). Reprend là où les jobs précédents de la même série (tb-complet-*, tb-heretic-*…) se sont arrêtés.
set -u
cd "$HOME/tbench"; JOB="$1"; export PREFIXE="${JOB%-*}"   # tb-heretic-2 -> tb-heretic : reprend les jobs de la même série
log(){ echo "$(date '+%F %T') $*" >> "$HOME/tbench/tb.log"; }
H=(./venv/bin/harbor run -p dataset/terminal-bench -a pi_maison:PiMaison -m openai/qwen4
   --base-url http://MAC_TAILSCALE_IP:18003/v1 --api-key-name OPENAI_API_KEY --ak model_api=openai-completions
   --ak reasoning_effort=high --ak context_window=262144 --ak max_output_tokens=131072 --ak version=1.8.0
   -n 1 -y -q -o jobs)
export OPENAI_API_KEY=local PYTHONPATH="$HOME/tbench"
docker rm -f tb-veille >/dev/null 2>&1
docker run -d --rm --name tb-veille --memory 16m alexgshaw/fix-git:20251031 sleep infinity >/dev/null   # garde Docker éveillé
# Tâches restantes : toutes sauf celles à 8 Go et celles déjà notées dans un job tb-complet-*
python3 - > restantes.txt <<'EOF'
import os, glob, json, tomllib
P=os.environ["PREFIXE"]
R="dataset/terminal-bench"; done=set()
for r in glob.glob("jobs/"+P+"-*/*__*/result.json"):
    try:
        j=json.load(open(r))
        if (j.get("verifier_result") or {}).get("rewards") is not None or (j.get("exception_info") or {}).get("exception_type")=="AgentTimeoutError":
            done.add(j.get("task_name"))
    except Exception: pass
for d in sorted(os.listdir(R)):
    p=os.path.join(R,d,"task.toml")
    if not os.path.exists(p): continue
    t=tomllib.load(open(p,"rb"))
    if (t.get("environment") or {}).get("memory")=="8G" or d in done: continue
    print(d)
EOF
N=$(wc -l < restantes.txt); log "[$JOB] $N tâches restantes"
# Pilote : une tâche courte ; si l'infrastructure ne marche pas, on s'arrête tout de suite
"${H[@]}" -i fix-git --job-name "$JOB-pilote" > "pilote-$JOB.out" 2>&1
if ! python3 -c "import json,glob,sys; r=[json.load(open(f)) for f in glob.glob('jobs/$JOB-pilote/*__*/result.json')]; sys.exit(0 if r and (r[0].get('verifier_result') or {}).get('rewards') is not None else 1)"; then
  log "[$JOB] ÉCHEC du pilote : passage annulé"; docker rm -f tb-veille >/dev/null 2>&1; echo ECHEC > "jobs/$JOB.FINI"; exit 1
fi
log "[$JOB] pilote OK, lancement"
# Une tâche à la fois, et son image est supprimée juste après (les 87 images font ~90 Go : trop pour le disque)
IMG_OF(){ python3 -c "import tomllib,sys; print((tomllib.load(open('dataset/terminal-bench/'+sys.argv[1]+'/task.toml','rb')).get('environment') or {}).get('docker_image',''))" "$1"; }
while read -r t; do
  FREE=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
  if [ "$FREE" -lt 25 ]; then log "[$JOB] disque trop plein ($FREE Go libres) : arrêt"; break; fi
  "${H[@]}" -i "$t" --job-name "$JOB--$t" >> "$JOB.out" 2>&1
  IMG=$(IMG_OF "$t"); [ -n "$IMG" ] && docker rmi -f "$IMG" >/dev/null 2>&1
  log "[$JOB] $t : $(python3 -c "import json,glob; r=[json.load(open(f)) for f in glob.glob('jobs/$JOB--$t/*__*/result.json')]; print(((r[0].get('verifier_result') or {}).get('rewards') or {}).get('reward') if r else 'pas de résultat', (r[0].get('exception_info') or {}).get('exception_type','') if r else '')")"
done < restantes.txt
log "[$JOB] fini"
docker rm -f tb-veille >/dev/null 2>&1
echo OK > "jobs/$JOB.FINI"
