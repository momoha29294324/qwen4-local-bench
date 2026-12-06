#!/usr/bin/env python3
"""Construit le corpus de l'étage 1 (KLD) : textes proches de l'usage de l'utilisateur. Usage : build_corpus.py DOSSIER_SORTIE"""
import json, os, re, sys, glob, html, random, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
B = os.path.expanduser('~/Documents/bench-harness')
random.seed(42)
def save(name, text, cap):
    text = text[:cap]; open(os.path.join(OUT, name + '.txt'), 'w').write(text); print(f'{name:12} {len(text):7d} car. (~{len(text)//3.5:.0f} tokens)')
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'bench-corpus'}), timeout=60) as r: return json.load(r)

# 1. Français encyclopédique : Wikipédia FR (articles de taille moyenne, tirés à des positions fixes)
arts = []
for off in (1200, 48000, 230000, 610000, 905000, 1300000, 1750000, 2100000, 2400000, 2600000):
    rows = get(f'https://datasets-server.huggingface.co/rows?dataset=wikimedia/wikipedia&config=20231101.fr&split=train&offset={off}&length=40')['rows']
    for r in rows:
        t = r['row']['text']
        if 3000 < len(t) < 20000: arts.append(r['row']['title'] + '\n\n' + t)
random.shuffle(arts)
half = len(arts) // 3
save('fr_wiki', '\n\n'.join(arts[:half]), 60000)
save('long_fr', '\n\n'.join(arts[half:]), 250000)   # > 65 536 tokens : llama-perplexity veut 2 × 32 768
print('articles :', len(arts), '(court', half, '/ long', len(arts) - half, ')')

# 2. Français pro (artisan, site, consignes) : textes visibles des pages + consignes du bench
def visible(p):
    t = open(p, errors='replace').read()
    t = re.sub(r'(?s)<script.*?</script>|<style.*?</style>|<head.*?</head>', ' ', t); t = re.sub(r'<[^>]+>', '\n', t)
    return '\n'.join(l.strip() for l in html.unescape(t).split('\n') if len(l.strip()) > 2)
fr = [open(f'{B}/tasks/site/PROMPT.md').read(), open(f'{B}/tasks/bugfix/BUGFIX.md').read()]
fr += [visible(f'{B}/tasks/bugfix/{p}') for p in ('index.html', 'realisations.html', 'mentions-legales.html')]
save('fr_pro', '\n\n'.join(fr), 40000)

# 3. Code Python : bibliothèque standard + implémentation de référence de l'agenda
stdlib = sorted(glob.glob('/opt/homebrew/opt/python@3.13/Frameworks/Python.framework/Versions/3.13/lib/python3.13/*.py'))
pick = [p for p in stdlib if os.path.basename(p) in ('textwrap.py', 'shlex.py', 'fractions.py', 'graphlib.py', 'colorsys.py', 'bisect.py', 'heapq.py', 'csv.py', 'calendar.py', 'statistics.py', 'difflib.py', 'string.py', 'dataclasses.py')]
py = ''.join(f'# ===== {os.path.basename(p)} =====\n' + open(p).read() + '\n' for p in pick[:6])
py += ''.join(f'# ===== agenda/{os.path.basename(p)} =====\n' + open(p).read() + '\n' for p in sorted(glob.glob(f'{B}/hidden/agenda/reference/scheduler/*.py')))
save('code_py', py, 55000)
more = [p for p in stdlib if os.path.basename(p) in ('argparse.py', 'configparser.py', 'tarfile.py', 'zipfile.py', 'pathlib.py', 'shutil.py', 'pprint.py', 'json/encoder.py')]
more += sorted(glob.glob('/opt/homebrew/opt/python@3.13/Frameworks/Python.framework/Versions/3.13/lib/python3.13/json/*.py'))
save('long_code', ''.join(f'# ===== {os.path.basename(p)} =====\n' + open(p).read() + '\n' for p in pick[6:] + more), 290000)   # > 65 536 tokens (vérifié avec llama-tokenize)

# 4. Code web : HTML / CSS / JS du site
web = ''.join(f'<!-- ===== {p} ===== -->\n' + open(f'{B}/tasks/bugfix/{p}').read() + '\n' for p in ('index.html', 'css/style.css', 'js/main.js'))
save('code_web', web, 55000)

# 5. Trafic d'agent : conversations Pi réelles mises au format de Qwen4 (réflexion, appels d'outils, résultats)
TOOLS = [{"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": p, "required": list(p)}}} for n, d, p in [
    ("read", "Read a file", {"path": {"type": "string"}}), ("bash", "Run a shell command", {"command": {"type": "string"}}),
    ("edit", "Replace exact text in a file", {"path": {"type": "string"}, "edits": {"type": "array"}}), ("write", "Write a file", {"path": {"type": "string"}, "content": {"type": "string"}})]]
def render(run, cap):
    s = '<|im_start|>system\nReasoning effort is set to high.\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\nYou are provided with function signatures within <tools></tools> XML tags:\n<tools>\n'
    s += ''.join(json.dumps(t) + '\n' for t in TOOLS)
    s += '</tools>\n\nIf you choose to call a function, use exactly this format:\n<tool_call>\n<function={function-name}>\n<parameter={parameter-name}>\n{parameter-value}\n</parameter>\n</function>\n</tool_call><|im_end|>\n'
    for l in open(f'{B}/runs/{run}/harness.out', errors='replace'):
        if not (l.startswith('{"type":"turn_end"') or l.startswith('{"type":"message_end"')): continue
        o = json.loads(l)
        if o['type'] == 'message_end' and (o.get('message') or {}).get('role') == 'user':
            c = o['message']['content']; s += '<|im_start|>user\n' + (c if isinstance(c, str) else ''.join(x.get('text', '') for x in c)) + '<|im_end|>\n'; continue
        if o['type'] != 'turn_end': continue
        m = o['message']; think = ''.join(c.get('thinking', '') for c in m['content'] if c.get('type') == 'thinking').strip()
        text = ''.join(c.get('text', '') for c in m['content'] if c.get('type') == 'text').strip()
        calls = ''
        for c in m['content']:
            if c.get('type') != 'toolCall': continue
            calls += '<tool_call>\n<function=' + c['name'] + '>\n' + ''.join('<parameter=' + k + '>\n' + (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)) + '\n</parameter>\n' for k, v in (c.get('arguments') or {}).items()) + '</function>\n</tool_call>'
        s += '<|im_start|>assistant\n<think>' + think + '</think>' + text + calls + '<|im_end|>\n'
        for tr in o.get('toolResults') or []:
            s += '<|im_start|>tool\n' + '\n'.join(x.get('text', '') for x in (tr.get('content') or []) if isinstance(x, dict)) + '\n<|im_end|>\n'
        if len(s) > cap: break
    return s[:cap]
save('agent', render('C4-pi18', 40000) + render('B2-pi18cm', 40000), 80000)
