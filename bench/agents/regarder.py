#!/opt/homebrew/bin/python3 -I
"""Regarder le bench en direct : réflexion de Qwen (gris), texte (blanc), appels d'outils et scripts codemode (cyan),
résultats d'outils (atténués). Lecture seule : ne touche ni au run ni aux mesures.
Usage : regarder.py            (suit la file en cours, passe tout seul au run suivant)
        regarder.py RUN_ID     (rejoue un run fini, ex. G4-pi)"""
import json, os, re, sys, time

B = '/Users/you/Documents/bench-harness'
GRIS, CYAN, JAUNE, VERT, ROUGE, DIM, GRAS, RAZ = '\033[90m', '\033[36m', '\033[33m', '\033[32m', '\033[31m', '\033[2m', '\033[1m', '\033[0m'
NOMS = {'pi18': 'Pi 1.8 SANS codemode', 'pi18cm': 'Pi 1.8 AVEC codemode', 'pi': 'Pi 0.73'}
# Pi 0.73 met "assistantMessageEvent" en premier, Pi 1.8 met "usage" avant : on cherche le morceau où qu'il soit
RE_DELTA = re.compile(r'"assistantMessageEvent":\{"type":"(\w+_delta)"(?:,"contentIndex":\d+)?,"delta":("(?:[^"\\]|\\.)*")')

def out(s):
    sys.stdout.write(s); sys.stdout.flush()

class Desechappe:
    """Les arguments d'outils arrivent en JSON par morceaux : on rend les \n, \" … lisibles au fil de l'eau."""
    def __init__(self): self.attente = ''
    def __call__(self, s):
        s = self.attente + s; self.attente = ''
        res = []; i = 0
        while i < len(s):
            c = s[i]
            if c == '\\':
                if i + 1 >= len(s): self.attente = c; break
                n = s[i + 1]
                if n == 'u':
                    if i + 6 > len(s): self.attente = s[i:]; break
                    try: res.append(chr(int(s[i + 2:i + 6], 16)))
                    except ValueError: res.append(s[i:i + 6])
                    i += 6; continue
                res.append({'n': '\n', 't': '\t', '"': '"', '\\': '\\', '/': '/', 'r': ''}.get(n, n)); i += 2; continue
            res.append(c); i += 1
        return ''.join(res)

def court(v, n=160):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = s.replace('\n', ' ⏎ ')
    return s if len(s) <= n else s[:n] + '…'

class Serveur:
    """Suit le journal de llama-server : vitesse en direct, prefill, contexte de chaque requête."""
    RE_GEN = re.compile(r'n_gen =\s*(\d+), tg =\s*([\d.]+) t/s, tg_3s =\s*([\d.]+)')
    RE_PROMPT = re.compile(r'prompt eval time =\s*([\d.]+) ms /\s*(\d+) tokens.*?([\d.]+) tokens per second')
    RE_EVAL = re.compile(r'\s eval time =\s*([\d.]+) ms /\s*(\d+) tokens.*?([\d.]+) tokens per second')
    RE_FIN = re.compile(r'stop processing: n_tokens = (\d+)')
    RE_PROG = re.compile(r'prompt processing.*?n_tokens = (\d+).*?progress = ([\d.]+)')
    def __init__(self, chemin):
        self.f = open(chemin, errors='replace') if chemin else None
        self.etat = ''; self.req = {}; self.faites = []; self.ctx = 0; self.n = 0
    def lire(self, une=False):
        while self.f and not (une and self.faites):
            l = self.f.readline()
            if not l: break
            m = self.RE_GEN.search(l)
            if m: self.etat = 'génère ' + m.group(3) + ' tok/s (' + m.group(1) + ' tokens)'; continue
            m = self.RE_PROG.search(l)
            if m: self.etat = 'lit le prompt… ' + str(int(float(m.group(2)) * 100)) + ' %'; continue
            m = self.RE_PROMPT.search(l)
            if m: self.req['p'] = (float(m.group(1)), int(m.group(2)), float(m.group(3))); continue
            m = self.RE_EVAL.search(l)
            if m: self.req['g'] = (float(m.group(1)), int(m.group(2)), float(m.group(3))); continue
            m = self.RE_FIN.search(l)
            if m:
                self.n += 1; self.ctx = int(m.group(1)); self.req['ctx'] = self.ctx; self.req['n'] = self.n
                self.faites.append(self.req); self.req = {}; self.etat = 'attend Pi (outils)'
    def lignes(self):
        out = []
        for q in self.faites:
            p, g = q.get('p', (0, 0, 0)), q.get('g', (0, 0, 0))
            out.append('⚡ requête ' + str(q['n']) + ' · prefill ' + f'{p[1]:,}'.replace(',', ' ') + ' tok en ' + f'{p[0]/1000:.1f}' + ' s (' + f'{p[2]:.0f}' + ' tok/s)'
                       + ' · génération ' + f'{g[1]:,}'.replace(',', ' ') + ' tok en ' + f'{g[0]/1000:.0f}' + ' s (' + f'{g[2]:.1f}' + ' tok/s)'
                       + ' · contexte ' + f'{q["ctx"]:,}'.replace(',', ' ') + ' / 131 072 (' + str(round(100 * q['ctx'] / 131072)) + ' %)')
        self.faites = []
        return out

def journal_serveur(run_dir, live):
    if not live: return run_dir + '/server.log' if os.path.exists(run_dir + '/server.log') else None
    debut = os.path.getmtime(run_dir + '/server-start.txt') if os.path.exists(run_dir + '/server-start.txt') else time.time() - 30
    for _ in range(60):
        d = '/Users/you/llm-models/logs/'
        c = sorted((os.path.getmtime(d + f), d + f) for f in os.listdir(d) if f.startswith('qwen4-128k-') and f.endswith('.log'))
        if c and c[-1][0] >= debut - 5: return c[-1][1]
        time.sleep(1)
    return None

def titre_fenetre(s):
    out('\033]0;' + s + '\007')

def suivre(chemin, run_id, live=True):
    meta = {}
    for ligne in open(B + '/queue-codemode.txt', errors='replace'):
        p = ligne.strip().split('|')
        if p and p[0] == run_id and len(p) >= 3: meta = {'tache': p[1], 'harness': p[2]}
    titre = run_id + ' — ' + meta.get('tache', '?') + ' — ' + NOMS.get(meta.get('harness', ''), meta.get('harness', ''))
    out('\n' + GRAS + JAUNE + '═' * 70 + '\n  ' + titre + '\n' + '═' * 70 + RAZ + '\n')
    while live and not os.path.exists(chemin): time.sleep(0.5)
    f = open(chemin, errors='replace')
    srv = Serveur(journal_serveur(os.path.dirname(chemin), live))
    etat = None; desc = Desechappe(); tour = 0; t_tour = time.time(); t0 = None; outils = 0
    compte = {}; ids_haut = set(); dernier_titre = 0
    def resume_outils():
        if not compte: return 'aucun outil'
        sc = compte.get('codemode', 0)
        det = ', '.join(k + ' ' + str(v) for k, v in sorted(compte.items(), key=lambda kv: -kv[1]) if k != 'codemode')
        if sc: return str(sc) + ' scripts codemode (= ' + str(sc) + ' allers-retours) contenant ' + str(sum(compte.values()) - sc) + ' actions (' + det + ')'
        return str(sum(compte.values())) + ' appels d\'outils (' + det + ') = autant d\'allers-retours'
    while True:
        ligne = f.readline()
        if not ligne:
            if not live or os.path.exists(os.path.dirname(chemin) + '/DONE'): break
            srv.lire()
            if time.time() - dernier_titre > 1:
                titre_fenetre(run_id + ' · ' + (srv.etat or '…') + ' · contexte ' + f'{srv.ctx:,}'.replace(',', ' ') + ' · outils ' + str(sum(compte.values())))
                dernier_titre = time.time()
            time.sleep(0.2); continue
        if not ligne.endswith('\n'):           # ligne encore en cours d'écriture
            while not ligne.endswith('\n'):
                time.sleep(0.05); ligne += f.readline()
        m = RE_DELTA.search(ligne, 0, 6000) if ligne.startswith('{"type":"message_update"') else None
        d = None
        if m:
            typ, d = m.group(1), json.loads(m.group(2))
        elif ligne.startswith('{"type":"message_update"') and '_delta"' in ligne[:6000]:
            try:
                e = json.loads(ligne).get('assistantMessageEvent') or {}
                typ, d = e.get('type'), e.get('delta')
            except Exception: d = None
        if d is not None:
            if typ == 'thinking_delta':
                if etat != 'pense': out('\n' + GRIS + '💭 '); etat = 'pense'
                out(GRIS + d)
            elif typ == 'text_delta':
                if etat != 'texte': out('\n' + RAZ + '💬 '); etat = 'texte'
                out(RAZ + d)
            elif typ == 'toolcall_delta':
                out(CYAN + desc(d))
            continue
        try: o = json.loads(ligne)
        except Exception: continue
        t = o.get('type')
        if t == 'turn_start':
            tour += 1; t_tour = time.time()
        elif t == 'message_update':
            e = o.get('assistantMessageEvent') or {}
            if e.get('type') == 'toolcall_start':
                tc = (e.get('partial') or {}).get('content') or [{}]
                nom = e.get('toolName') or next((c.get('name') for c in reversed(tc) if c.get('type') == 'toolCall'), '?')
                if e.get('id'): ids_haut.add(e.get('id'))
                out('\n' + GRAS + CYAN + '🔧 ' + nom + RAZ + CYAN + ' '); etat = 'outil'; desc = Desechappe()
        elif t == 'tool_execution_start':
            outils += 1; nom = o.get('toolName', '?'); compte[nom] = compte.get(nom, 0) + 1
            imbrique = ids_haut and o.get('toolCallId') not in ids_haut
            if imbrique or etat != 'outil':
                out('\n' + CYAN + ('    ↳ dans le script : ' if imbrique else '  ↳ ') + nom + ' #' + str(outils) + ' ' + court(o.get('args')) + RAZ)
            else:
                out('\n' + DIM + CYAN + '   (appel d\'outil #' + str(outils) + ')' + RAZ)
        elif t == 'tool_execution_end':
            r = o.get('result') or {}
            txt = '\n'.join(c.get('text', '') for c in (r.get('content') or []) if isinstance(c, dict))
            lignes = txt.splitlines()
            coul = ROUGE if o.get('isError') else DIM
            out('\n' + coul + '   ┄ résultat (' + str(len(lignes)) + ' lignes) ┄\n   ' + '\n   '.join(lignes[:12]))
            if len(lignes) > 12: out('\n   … (' + str(len(lignes) - 12) + ' lignes de plus)')
            out(RAZ); etat = None
        elif t == 'turn_end':
            srv.lire(une=not live)
            if live and not srv.faites:
                for _ in range(15):
                    time.sleep(0.1); srv.lire()
                    if srv.faites: break
            for l in srv.lignes(): out('\n' + JAUNE + l + RAZ)
            u = (o.get('message') or {}).get('usage') or {}
            duree = time.time() - t_tour if live else 0
            out('\n' + VERT + '── tour ' + str(tour) + ' · ' + str(u.get('output', '?')) + ' tokens générés · contexte ' + str(u.get('totalTokens', '?'))
                + (' · ' + str(int(duree // 60)) + ' min ' + str(int(duree % 60)) + ' s' if live else '') + ' ──' + RAZ
                + '\n' + VERT + '   total : ' + resume_outils() + RAZ + '\n'); etat = None
        elif t == 'agent_end':
            out('\n' + GRAS + VERT + '✔ fin du run ' + run_id + ' : ' + str(tour) + ' tours, ' + str(outils) + ' appels d\'outils' + RAZ + '\n')
    if os.path.exists(os.path.dirname(chemin) + '/grade.txt'):
        out(GRAS + 'Note : ' + open(os.path.dirname(chemin) + '/grade.txt').readline().strip() + RAZ + '\n')

if len(sys.argv) > 1:
    suivre(B + '/runs/' + sys.argv[1] + '/harness.out', sys.argv[1], live=False); sys.exit()
out(GRAS + 'En attente du bench… (Ctrl-C pour fermer cette fenêtre : ça n\'arrête PAS le bench)' + RAZ + '\n')
vus = set()
try:
    while True:
        cur = open(B + '/CURRENT').read().strip() if os.path.exists(B + '/CURRENT') else ''
        if cur and cur not in vus:
            vus.add(cur); suivre(B + '/runs/' + cur + '/harness.out', cur)
        elif os.path.exists(B + '/FINISHED') and not cur and vus:
            out('\n' + GRAS + 'File terminée.' + RAZ + '\n'); break
        time.sleep(1)
except KeyboardInterrupt:
    out(RAZ + '\nFenêtre fermée (le bench continue).\n')
