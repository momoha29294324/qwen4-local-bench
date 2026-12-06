#!/bin/bash
# Usage : memlog.sh PID_HARNESS PID_SERVEUR FICHIER_CSV
# Relevé toutes les 15 s tant que le harness tourne : mémoire libre (%), swap, mémoire compressée,
# mémoire câblée (contient la mémoire GPU de llama.cpp), empreinte du serveur llama (footprint),
# RSS du harness (tout son groupe de processus), alerte thermique (vide = aucune).
HP="$1"; SPID="$2"; OUT="$3"
echo "t,free_pct,swap_mb,compressed_mb,wired_mb,server_mb,harness_mb,thermal" > "$OUT"
while kill -0 "$HP" 2>/dev/null; do
  FREE=$(memory_pressure | awk -F': ' '/free percentage/{gsub("%","",$2); print $2}')
  SWAP=$(sysctl -n vm.swapusage | awk '{v=$6; u=substr(v,length(v)); v+=0; if(u=="G") v*=1024; printf "%d", v}')
  CW=$(vm_stat | awk '/page size of/{for(i=1;i<=NF;i++) if($i=="of") ps=$(i+1)} /occupied by compressor/{c=$NF} /wired down/{w=$NF} END{gsub("[.]","",c); gsub("[.]","",w); printf "%d,%d", c*ps/1048576, w*ps/1048576}')
  SRV=$(footprint -p "$SPID" 2>/dev/null | awk '/Footprint:/{for(i=1;i<=NF;i++) if($i=="Footprint:"){v=$(i+1); u=$(i+2)}} END{if(u=="GB") v*=1024; else if(u=="KB") v/=1024; printf "%d", v}')
  HR=$(ps -axo pgid=,rss= | awk -v g="$HP" '$1==g{s+=$2} END{printf "%d", s/1024}')
  TH=$(pmset -g therm 2>/dev/null | grep -v -E '^Note: No|^$' | tr -d ',\n' | cut -c1-80)
  echo "$(date +%s),$FREE,$SWAP,$CW,$SRV,$HR,$TH" >> "$OUT"
  sleep 15
done
