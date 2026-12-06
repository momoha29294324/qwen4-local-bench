#!/usr/bin/env python3
"""Lit la sortie de llama-perplexity et écrit une ligne JSON. Usage : parse_kld.py NOM CATEGORIE LOG CODE SECONDES MODE"""
import json, re, sys
name, cat, log, code, secs, mode = sys.argv[1:7]
t = open(log, errors='replace').read()
def f(pat):
    m = re.search(pat, t, re.M)
    return float(m.group(1)) if m else None
row = {'name': name, 'cat': cat, 'mode': mode, 'exit': int(code), 'seconds': int(secs),
       'ppl': f(r'Mean PPL\(Q\)\s*:\s*([\d.]+)') or f(r'Final estimate: PPL = ([\d.]+)'),
       'ppl_base': f(r'Mean PPL\(base\)\s*:\s*([\d.]+)'),
       'kld_mean': f(r'^Mean\s+KLD:\s*([\d.eE-]+)'), 'kld_99': f(r'^99\.0%\s+KLD:\s*([\d.eE-]+)'),
       'kld_max': f(r'^Maximum KLD:\s*([\d.eE-]+)'), 'same_top_p': f(r'^Same top p:\s*([\d.]+)'),
       'delta_p_mean': f(r'^Mean\s+Δp:\s*([-\d.]+)'),
       'tokens': f(r'tokenizing the input .*?\n.*?(\d+) tokens') }
errs = [l for l in t.splitlines() if re.match(r'^\S+ E ', l)]
if row['exit'] != 0 or (mode == 'eval' and row['kld_mean'] is None):
    row['error'] = (errs[-1] if errs else (t.strip().splitlines()[-1] if t.strip() else 'sortie vide'))[:220]
print(json.dumps(row, ensure_ascii=False))
