#!/usr/bin/env python3
"""Mesure de vitesse propre sur le Mac : un llama-server déjà lancé (port 8002), prompts de N tokens tirés du corpus,
prefill + génération (256 tokens), lectures SSD (pageins) pendant chaque requête. Résultat : CSV + tableau.
Usage : mac_speed.py ÉTIQUETTE [--ctx 2048,16384,49152] [--reps 3] [--port 8002]"""
import argparse, json, os, re, subprocess, time, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument('label'); ap.add_argument('--ctx', default='2048,16384,49152')
ap.add_argument('--reps', type=int, default=3); ap.add_argument('--port', type=int, default=8002); ap.add_argument('--gen', type=int, default=256)
a = ap.parse_args()
G = os.path.dirname(os.path.abspath(__file__)); URL = f'http://127.0.0.1:{a.port}'
def post(path, body, timeout=1800):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.load(r)
def pageins():
    m = re.search(r'Pageins:\s+(\d+)', subprocess.run(['vm_stat'], capture_output=True, text=True).stdout); return int(m.group(1))
def free_pct():
    m = re.search(r'free percentage: (\d+)', subprocess.run(['memory_pressure'], capture_output=True, text=True).stdout); return int(m.group(1)) if m else None
text = ''.join(open(os.path.join(G, 'corpus', f)).read() for f in ('long_fr.txt', 'long_code.txt', 'fr_wiki.txt', 'code_py.txt', 'code_web.txt', 'agent.txt'))
toks = post('/tokenize', {'content': text})['tokens']
print(f'{len(toks)} tokens de corpus disponibles', flush=True)
out = os.path.join(G, 'results', 'mac-speed.csv'); os.makedirs(os.path.dirname(out), exist_ok=True)
new = not os.path.exists(out)
f = open(out, 'a')
if new: f.write('label,ctx,rep,prompt_n,prompt_tps,gen_n,gen_tps,pagein_mb,free_pct_after,seconds\n')
off = 0
for ctx in [int(c) for c in a.ctx.split(',')]:
    for rep in range(a.reps):
        if off + ctx > len(toks): off = 0
        prompt = toks[off:off + ctx]; off += ctx // 3 + 977   # décalage : jamais deux fois le même prompt (pas de cache)
        p0 = pageins(); t0 = time.time()
        d = post('/completion', {'prompt': prompt, 'n_predict': a.gen, 'cache_prompt': False, 'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'seed': rep})
        t = d.get('timings', {}); mb = (pageins() - p0) * 16384 / 1e6
        row = [a.label, ctx, rep, t.get('prompt_n'), round(t.get('prompt_per_second', 0), 1), t.get('predicted_n'), round(t.get('predicted_per_second', 0), 2), round(mb), free_pct(), round(time.time() - t0, 1)]
        f.write(','.join(map(str, row)) + '\n'); f.flush()
        print(f'{a.label} ctx {ctx:6d} essai {rep}: prefill {row[4]:7.1f} tok/s · génération {row[6]:5.2f} tok/s · lu sur SSD {row[7]} Mo · RAM libre {row[8]} %', flush=True)
