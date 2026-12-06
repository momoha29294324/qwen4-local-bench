#!/usr/bin/env python3
"""Télécharge et fige les questions de l'étage 2 (sélections déterministes). Usage : fetch_data.py DOSSIER"""
import json, os, random, sys, urllib.request, urllib.parse, collections, time
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def get(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'bench2'}), timeout=60) as r: return json.load(r)
        except Exception as e:
            if i == 4: raise
            time.sleep(60 if '429' in str(e) else 3 * (i + 1))
def rows(ds, config, split):
    out, off = [], 0
    while True:
        d = get(f'https://datasets-server.huggingface.co/rows?dataset={urllib.parse.quote(ds)}&config={config}&split={split}&offset={off}&length=100')
        out += [r['row'] for r in d['rows']]; off += 100
        time.sleep(0.7)   # le serveur de Hugging Face renvoie 429 si on enchaîne trop vite
        if off >= d['num_rows_total']: return out
def dump(name, items):
    with open(os.path.join(OUT, name + '.jsonl'), 'w') as f:
        for it in items: f.write(json.dumps(it, ensure_ascii=False) + '\n')
    print(f'{name:16} {len(items)} questions')

# MMLU-Pro (EN) : 20 questions par catégorie (14 catégories = 280), graine fixe
en = rows('TIGER-Lab/MMLU-Pro', 'default', 'test')
rnd = random.Random(2026)
bycat = collections.defaultdict(list)
for r in en: bycat[r['category']].append(r)
pick = []
for c in sorted(bycat): pick += rnd.sample(bycat[c], 20)
dump('mmlu_pro_en', [{'id': f"mmlu_en_{r['question_id']}", 'category': r['category'], 'question': r['question'], 'options': r['options'], 'answer': r['answer'], 'src_id': r['question_id']} for r in pick])

# MMLU-ProX (FR) : les MÊMES questions traduites quand elles existent (question_id_src), sinon tirage dans la même catégorie
fr = rows('li-lab/MMLU-ProX', 'fr', 'test')
frsrc = {r['question_id_src']: r for r in fr}
frcat = collections.defaultdict(list)
for r in fr: frcat[r['category']].append(r)
same = 0; pfr = []
used = set()
for r in pick:
    x = frsrc.get(r['question_id'])
    if x: same += 1
    else:
        cands = [y for y in frcat[r['category']] if y['question_id'] not in used]
        x = rnd.choice(cands)
    used.add(x['question_id'])
    opts = [x[f'option_{i}'] for i in range(10) if x.get(f'option_{i}') not in (None, '', 'N/A')]
    pfr.append({'id': f"mmlu_fr_{x['question_id']}", 'category': x['category'], 'question': x['question'], 'options': opts, 'answer': x['answer'], 'src_id': x['question_id_src']})
dump('mmlu_prox_fr', pfr); print('   dont', same, 'traductions exactes des questions anglaises')

# AIME 2024 + 2025 (réponse = entier 0–999)
a24 = rows('HuggingFaceH4/aime_2024', 'default', 'train')
a25 = rows('MathArena/aime_2025', 'default', 'train')
dump('aime', [{'id': f"aime24_{r['id']}", 'problem': r['problem'], 'answer': str(int(r['answer']))} for r in a24] +
             [{'id': f"aime25_{r['problem_idx']}", 'problem': r['problem'], 'answer': str(int(r['answer']))} for r in a25])

# HumanEval+ (164) et IFEval (541)
dump('humanevalplus', [{'id': r['task_id'], 'prompt': r['prompt'], 'entry_point': r['entry_point'], 'test': r['test']} for r in rows('evalplus/humanevalplus', 'default', 'test')])
dump('ifeval', [{'id': f"ifeval_{r['key']}", 'prompt': r['prompt'], 'instruction_id_list': r['instruction_id_list'], 'kwargs': r['kwargs']} for r in rows('google/IFEval', 'default', 'train')])
