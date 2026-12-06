#!/usr/bin/env python3
"""Étage 2 : pose les questions figées (data/*.jsonl) à un serveur llama.cpp (API OpenAI) et note les réponses.
Usage : bench2.py --url http://127.0.0.1:8080 --name NOM --suites mmlu_pro_en,mmlu_prox_fr,aime,humanevalplus,ifeval
         [--parallel 8] [--limit N] [--max-tokens 16384] [--temp 0.6] [--out results/bench2]
Reprend là où il s'est arrêté (les questions déjà notées sont sautées). Résumé : bench2.py --summary results/bench2"""
import argparse, concurrent.futures as cf, json, math, os, re, subprocess, sys, tempfile, threading, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('NLTK_DATA', os.path.join(HERE, '..', '.nltk_data'))   # données de nltk (IFEval) gardées dans le dossier du bench

# ---------- consignes ----------
def p_mmlu(q, fr):
    letters = 'ABCDEFGHIJ'
    opts = '\n'.join(f'({letters[i]}) {o}' for i, o in enumerate(q['options']))
    if fr: return f"Réponds à la question à choix multiple suivante. Réfléchis étape par étape, puis termine par « La réponse est (X) » où X est la lettre de la bonne option.\n\nQuestion : {q['question']}\n\nOptions :\n{opts}"
    return f"Answer the following multiple choice question. Think step by step, then finish with \"The answer is (X)\" where X is the letter of the correct option.\n\nQuestion: {q['question']}\n\nOptions:\n{opts}"
PROMPTS = {
    'mmlu_pro_en': lambda q: p_mmlu(q, False),
    'mmlu_prox_fr': lambda q: p_mmlu(q, True),
    'aime': lambda q: q['problem'] + '\n\nPlease reason step by step, and put your final answer (an integer from 0 to 999) within \\boxed{}.',
    'humanevalplus': lambda q: 'Complete the following Python function. Return the whole function (with its imports) in a single ```python code block, and nothing else after it.\n\n```python\n' + q['prompt'] + '```',
    'ifeval': lambda q: q['prompt'],
    'vision_web': lambda q: (
        ("This is a screenshot of a webpage. The element at normalized coordinates [x1, y1, x2, y2] = " + (q['bbox'] if isinstance(q['bbox'], str) else json.dumps(q['bbox'])) + " is highlighted by a red box. "
         "Which option best describes the page that opens after clicking this element?\n" + '\n'.join(f'{"ABCDEFGHIJ"[i]}. {o}' for i, o in enumerate(q['options']))
         + '\nAnswer with the letter of the option only, as "Answer: X".') if q['kind'] == 'action'
        else q['question'] + '\nAnswer with a single word or a short phrase, as "Answer: ...".', q['image']),
    'vision_mmstar': lambda q: (q['question'] + '\nAnswer with the letter of the correct option only, as "Answer: X".', q['image']),
    'longctx': lambda q: q['prompt'],
}

# ---------- notation ----------
def g_mmlu(q, ans):
    m = re.findall(r'(?:answer is|réponse est)\s*:?\s*\(?\s*([A-J])\s*\)?', ans, re.I)
    if not m: m = re.findall(r'\*\*\(?([A-J])\)?\*\*', ans)
    got = m[-1].upper() if m else None
    return got == q['answer'], {'got': got}
def g_aime(q, ans):
    m = re.findall(r'\\boxed\{\s*([^{}]*?)\s*\}', ans)
    raw = m[-1] if m else (re.findall(r'\b(\d{1,3})\b', ans) or [None])[-1]
    try: got = str(int(re.sub(r'[^0-9-]', '', raw))) if raw else None
    except ValueError: got = None
    return got == q['answer'], {'got': got}
def g_humaneval(q, ans):
    blocks = re.findall(r'```(?:python|py)?\s*\n(.*?)```', ans, re.S)
    code = max(blocks, key=len) if blocks else ans
    if f"def {q['entry_point']}" not in code: code = q['prompt'] + code   # le modèle n'a écrit que le corps
    prog = code + '\n\n' + q['test'] + f"\n\ncheck({q['entry_point']})\n"
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 't.py'); open(p, 'w').write(prog)
        try:
            r = subprocess.run([sys.executable, p], cwd=d, capture_output=True, text=True, timeout=60)
            return r.returncode == 0, {'err': r.stderr[-300:] if r.returncode else ''}
        except subprocess.TimeoutExpired: return False, {'err': 'timeout'}
def g_ifeval(q, ans):
    sys.path.insert(0, os.path.join(HERE, 'vendor'))   # vérificateurs d'IFEval (Google, Apache 2.0), non modifiés
    from lm_eval.tasks.ifeval import instructions_registry
    ok_all, det = True, []
    for i, iid in enumerate(q['instruction_id_list']):
        cls = instructions_registry.INSTRUCTION_DICT[iid]; inst = cls(iid)
        kw = {k: v for k, v in (q['kwargs'][i] or {}).items() if v is not None}
        inst.build_description(**kw)
        args = inst.get_instruction_args()
        if args and 'prompt' in args: inst.build_description(prompt=q['prompt'])
        ok = bool(ans.strip()) and inst.check_following(ans)
        det.append(ok); ok_all = ok_all and ok
    return ok_all, {'instr_ok': sum(det), 'instr_n': len(det)}
def g_letter(q, ans):
    m = re.findall(r'Answer\s*:\s*\(?([A-J])\b', ans) or re.findall(r'\b([A-J])\b', ans.strip()[-20:])
    got = m[-1] if m else None
    return got == q['answer'], {'got': got}
def norm(s): return re.sub(r'[^a-z0-9 ]', ' ', s.lower()).split()
def g_vision_web(q, ans):
    if q['kind'] == 'action': return g_letter(q, ans)
    m = re.findall(r'Answer\s*:\s*(.+)', ans); got = (m[-1] if m else ans.strip().splitlines()[-1] if ans.strip() else '')[:200]
    g = ' '.join(norm(got))
    ok = any(' '.join(norm(a)) and (' '.join(norm(a)) in g or (g and g in ' '.join(norm(a)) and len(g) >= 3)) for a in q['answers'])
    return ok, {'got': got}
def g_longctx(q, ans):
    objs = re.findall(r'\{[^{}]*"q1"[^{}]*\}', ans)
    try: got = json.loads(objs[-1]) if objs else {}
    except Exception: got = {}
    def same(a, b):
        a, b = str(a).strip().lower(), str(b).strip().lower()
        num = lambda s: re.sub(r'[^0-9.,-]', '', s).replace(',', '.').rstrip('.')
        if re.fullmatch(r'[0-9 ]{8,}', b.replace(' ', '') + ' ') or b.startswith('06'): return re.sub(r'\D', '', a) == re.sub(r'\D', '', b)
        try: return abs(float(num(a)) - float(num(b))) < 1e-6
        except ValueError: return re.sub(r'\s', '', a) == re.sub(r'\s', '', b)
    det = {k: same(got.get(k, ''), v) for k, v in q['answers'].items()}
    n = sum(det.values())
    return n == len(det), {'score': n / len(det), 'detail': det, 'got': got}
GRADERS = {'longctx': g_longctx, 'vision_web': g_vision_web, 'vision_mmstar': g_letter, 'mmlu_pro_en': g_mmlu, 'mmlu_prox_fr': g_mmlu, 'aime': g_aime, 'humanevalplus': g_humaneval, 'ifeval': g_ifeval}

# ---------- appel au serveur ----------
def ask(url, prompt, a, seed):
    if isinstance(prompt, tuple):   # (texte, image) : image envoyée en base64, comme le fait Pi
        import base64, mimetypes
        text, img = prompt; p = os.path.join(HERE, 'data', img)
        uri = 'data:' + (mimetypes.guess_type(p)[0] or 'image/png') + ';base64,' + base64.b64encode(open(p, 'rb').read()).decode()
        prompt = [{'type': 'image_url', 'image_url': {'url': uri}}, {'type': 'text', 'text': text}]
    body = {'model': 'qwen4', 'messages': [{'role': 'user', 'content': prompt}], 'max_tokens': a.max_tokens,
            'temperature': a.temp, 'top_p': 0.95, 'top_k': 20, 'min_p': 0, 'seed': seed,
            'chat_template_kwargs': {'reasoning_effort': a.effort}}
    req = urllib.request.Request(url.rstrip('/') + '/v1/chat/completions', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    t0 = time.time()
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=3600) as r: d = json.load(r); break
        except Exception as e:
            if k == 2: return None, {'error': str(e)[:200], 'seconds': round(time.time() - t0, 1)}
            time.sleep(5)
    msg = d['choices'][0]['message']; u = d.get('usage', {})
    return msg.get('content') or '', {'reasoning_chars': len(msg.get('reasoning_content') or ''), 'finish': d['choices'][0].get('finish_reason'),
        'completion_tokens': u.get('completion_tokens'), 'prompt_tokens': u.get('prompt_tokens'), 'seconds': round(time.time() - t0, 1)}

def run(a):
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, a.name + '.jsonl')
    done = set()
    if os.path.exists(out):
        for l in open(out):
            try: r = json.loads(l); done.add((r['suite'], r['id']))
            except Exception: pass
    jobs = []
    for s in a.suites.split(','):
        qs = [json.loads(l) for l in open(os.path.join(HERE, 'data', s + '.jsonl'))]
        if a.limit: qs = qs[:a.limit]
        jobs += [(s, i, q) for i, q in enumerate(qs) if (s, q['id']) not in done]
    print(f'{a.name} : {len(jobs)} questions à poser ({len(done)} déjà faites)', flush=True)
    lock = threading.Lock(); n = [0]; t0 = time.time()
    def one(job):
        s, i, q = job
        ans, meta = ask(a.url, PROMPTS[s](q), a, seed=1000 + i)
        if ans is None: ok, extra = None, {}
        else:
            try: ok, extra = GRADERS[s](q, ans)
            except Exception as e: ok, extra = False, {'grade_error': str(e)[:200]}
        row = {'name': a.name, 'suite': s, 'id': q['id'], 'ok': ok, **meta, **extra, 'answer_tail': (ans or '')[-300:]}
        with lock:
            with open(out, 'a') as f: f.write(json.dumps(row, ensure_ascii=False) + '\n')
            n[0] += 1
            if n[0] % 20 == 0 or n[0] == len(jobs): print(f'  {n[0]}/{len(jobs)} en {time.time() - t0:.0f} s', flush=True)
    with cf.ThreadPoolExecutor(a.parallel) as ex: list(ex.map(one, jobs))

def wilson(k, n):
    if n == 0: return (0, 0)
    z = 1.96; p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d * 100), min(100.0, (c + h) / d * 100))
def summary(folder):
    import collections
    res = collections.defaultdict(lambda: collections.defaultdict(list))
    for fn in sorted(os.listdir(folder)):
        if fn.endswith('.jsonl'):
            for l in open(os.path.join(folder, fn)):
                r = json.loads(l); res[r['name']][r['suite']].append(r)
    suites = ['longctx', 'mmlu_pro_en', 'mmlu_prox_fr', 'aime', 'humanevalplus', 'ifeval', 'vision_web', 'vision_mmstar']
    print('| version | ' + ' | '.join(suites) + ' | tokens générés moy. |'); print('|' + '---|' * (len(suites) + 2))
    for name, d in res.items():
        cells = []; toks = []
        for s in suites:
            rows = [r for r in d.get(s, []) if r['ok'] is not None]
            k = sum(r.get('score', 1.0 if r['ok'] else 0.0) for r in rows); nn = len(rows); lo, hi = wilson(k, nn)
            cells.append(f'{100 * k / nn:.1f} % ({lo:.0f}–{hi:.0f}, n={nn})' if nn else '—')
            toks += [r.get('completion_tokens') or 0 for r in rows]
        print(f'| {name} | ' + ' | '.join(cells) + f' | {sum(toks) / max(1, len(toks)):.0f} |')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url'); ap.add_argument('--name'); ap.add_argument('--suites', default='mmlu_pro_en,mmlu_prox_fr,aime,humanevalplus,ifeval,vision_web,vision_mmstar')
    ap.add_argument('--parallel', type=int, default=8); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--max-tokens', type=int, default=16384); ap.add_argument('--temp', type=float, default=0.6)
    ap.add_argument('--effort', default='high'); ap.add_argument('--out', default=os.path.join(HERE, '..', 'results', 'bench2'))
    ap.add_argument('--summary')
    a = ap.parse_args()
    summary(a.summary) if a.summary else run(a)
