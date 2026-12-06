#!/usr/bin/env python3
"""Tableau des résultats de l'étage 1 : KLD moyen par catégorie et top-1 identique. Usage : table.py results/kld.jsonl"""
import json, sys, collections
rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
rows = [r for r in rows if r['mode'] == 'eval']
cats = ['fr_wiki', 'fr_pro', 'code_py', 'code_web', 'agent', 'long_fr', 'long_code']
by = collections.defaultdict(dict)
for r in rows: by[r['name']][r['cat']] = r
print('| version | ' + ' | '.join(cats) + ' | moyenne KLD | top-1 identique (moy.) |')
print('|' + '---|' * (len(cats) + 3))
def avg(xs): xs = [x for x in xs if x is not None]; return sum(xs) / len(xs) if xs else None
for name, d in sorted(by.items(), key=lambda kv: avg([v.get('kld_mean') for v in kv[1].values()]) or 9):
    cells = [f"{d[c]['kld_mean']:.4f}" if c in d and d[c].get('kld_mean') is not None else ('ERR' if c in d else '—') for c in cats]
    k = avg([d[c].get('kld_mean') for c in d]); t = avg([d[c].get('same_top_p') for c in d])
    print(f"| {name} | " + ' | '.join(cells) + f" | {k:.4f} | {t:.2f} % |" if k is not None else f"| {name} | " + ' | '.join(cells) + ' | — | — |')
