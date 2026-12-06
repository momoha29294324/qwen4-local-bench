#!/usr/bin/env python3
"""Fige les questions de vision (images comprises) : VisualWebBench (pages web) + MMStar (vision générale). Usage : fetch_vision.py DOSSIER_DATA"""
import json, os, random, sys, time, urllib.request, urllib.parse, collections
OUT = sys.argv[1]; IMG = os.path.join(OUT, 'vision'); os.makedirs(IMG, exist_ok=True)
def get(u, raw=False):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'bench2'}), timeout=60) as r: return r.read() if raw else json.load(r)
        except Exception as e:
            if i == 5: raise
            time.sleep(60 if '429' in str(e) else 3 * (i + 1))
def rows(ds, config, split, n_total=None):
    out, off = [], 0
    while True:
        d = get(f'https://datasets-server.huggingface.co/rows?dataset={urllib.parse.quote(ds)}&config={config}&split={split}&offset={off}&length=100')
        out += [r['row'] for r in d['rows']]; off += 100; time.sleep(0.7)
        if off >= d['num_rows_total']: return out
def save_img(row, key, name):
    src = row[key]['src']; ext = '.png' if '.png' in src.split('?')[0] else '.jpg'
    p = os.path.join(IMG, name + ext)
    if not os.path.exists(p): open(p, 'wb').write(get(src, raw=True)); time.sleep(0.3)
    return 'vision/' + name + ext
rnd = random.Random(2026); L = 'ABCDEFGHIJ'
web = []
for r in rnd.sample(rows('visualwebbench/VisualWebBench', 'action_prediction', 'test'), 60):
    opts = json.loads(r['options']) if isinstance(r['options'], str) else r['options']
    web.append({'id': r['id'], 'kind': 'action', 'image': save_img(r, 'image', r['id']), 'bbox': r['bbox'], 'options': opts, 'answer': L[int(r['answer'])]})
for r in rnd.sample(rows('visualwebbench/VisualWebBench', 'webqa', 'test'), 60):
    ans = json.loads(r['answer'].replace("'", '"')) if isinstance(r['answer'], str) and r['answer'].startswith('[') else r['answer']
    web.append({'id': r['id'], 'kind': 'webqa', 'image': save_img(r, 'image', r['id']), 'question': r['question'], 'answers': ans if isinstance(ans, list) else [ans]})
web = [x for pair in zip(web[:60], web[60:]) for x in pair]   # alterne clic / question, pour que --limit prenne les deux
with open(os.path.join(OUT, 'vision_web.jsonl'), 'w') as f:
    for x in web: f.write(json.dumps(x, ensure_ascii=False) + '\n')
print('vision_web', len(web))
ms = rows('Lin-Chen/MMStar', 'val', 'val'); by = collections.defaultdict(list)
for r in ms: by[r['category']].append(r)
pick = []
for c in sorted(by): pick += rnd.sample(by[c], 10)
with open(os.path.join(OUT, 'vision_mmstar.jsonl'), 'w') as f:
    for r in pick: f.write(json.dumps({'id': f"mmstar_{r['index']}", 'category': r['category'], 'image': save_img(r, 'image', f"mmstar_{r['index']}"), 'question': r['question'], 'answer': r['answer']}, ensure_ascii=False) + '\n')
print('vision_mmstar', len(pick))
