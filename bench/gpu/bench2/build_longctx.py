#!/usr/bin/env python3
"""Test en contexte très long (~110K tokens), réglage 128K de l'utilisateur. Chaque tâche = un long document (articles français + code Python
mêlés) avec 5 infos cachées et leurs pièges, puis 5 questions. Usage : build_longctx.py DOSSIER_DATA [NB_TACHES] [CARACTERES]"""
import glob, json, os, random, sys
OUT = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 16; TARGET = int(sys.argv[3]) if len(sys.argv) > 3 else 330000
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fr = [p for p in (open(os.path.join(G, 'corpus', f)).read() for f in ('long_fr.txt', 'fr_wiki.txt')) for p in p.split('\n\n') if len(p) > 200]
code = []
for p in sorted(glob.glob('/opt/homebrew/opt/python@3.13/Frameworks/Python.framework/Versions/3.13/lib/python3.13/*.py')) + sorted(glob.glob('/usr/lib/python3*/[a-z]*.py')):
    t = open(p, errors='replace').read()
    for i in range(0, len(t), 6000): code.append(f'# ===== {os.path.basename(p)} (partie {i // 6000 + 1}) =====\n' + t[i:i + 6000])
    if len(code) > 1500: break
VILLES = ['Villeurbanne', 'Caluire', 'Bron', 'Vénissieux', 'Écully', 'Oullins', 'Tassin', 'Décines', 'Meyzieu', 'Rillieux', 'Vaulx-en-Velin', 'Saint-Priest']
PRENOMS = ['Camille', 'Nadia', 'Yanis', 'Lucie', 'Karim', 'Élodie', 'Hugo', 'Sofia', 'Malik', 'Inès', 'Théo', 'Léa']
NOMS = ['Garnier', 'Benali', 'Rousseau', 'Morel', 'Haddad', 'Lefèvre', 'Chevalier', 'Mercier', 'Bouchard', 'Fontaine', 'Girard', 'Brunet']
CLIENTS = ['M. Durand', 'Mme Petit', 'M. Lambert', 'Mme Roux', 'M. Faure', 'Mme Blanc', 'M. Guerin', 'Mme Andre', 'M. Masson']
def task(t):
    rnd = random.Random(7000 + t)
    # morceaux du document, alternance français / code
    parts, size, fi, ci = [], 0, rnd.randrange(len(fr)), rnd.randrange(len(code))
    while size < TARGET:
        if rnd.random() < 0.55: s = fr[fi % len(fr)]; fi += 1
        else: s = code[ci % len(code)]; ci += 1
        parts.append(s); size += len(s) + 2
    needles = []   # (position relative 0..1, texte)
    P = lambda a, b: rnd.uniform(a, b)
    # Q1 : code d'accès, 8 chantiers ; celui de la question est CHANGÉ plus loin (il faut le dernier), un piège aussi
    villes = rnd.sample(VILLES, 8); new_code = lambda: f'{rnd.randint(1000, 9999)}-{rnd.choice("ABCDEFGHJKLMNP")}'
    codes = [new_code() for _ in villes]
    for i, (v, c) in enumerate(zip(villes, codes)): needles.append((P(0.0, 0.45) if i < 2 else P(0, 1), f"Note interne : le code d'accès du chantier de {v} est {c}."))
    nouveau = new_code(); needles.append((P(0.55, 0.95), f"Mise à jour sécurité : le code d'accès du chantier de {villes[0]} a été changé, le nouveau code est {nouveau}."))
    needles.append((P(0.55, 0.95), f"Mise à jour sécurité : le code d'accès du chantier de {villes[1]} a été changé, le nouveau code est {new_code()}."))
    q1v = villes[0]; a1 = nouveau
    # Q2 : trois étapes (chantier -> chef d'équipe -> remplaçant pendant ses congés -> téléphone), 5 personnes
    gens = [(rnd.choice(PRENOMS) + ' ' + nom) for nom in rnd.sample(NOMS, 5)]
    tels = [f'06 {rnd.randint(10, 99)} {rnd.randint(10, 99)} {rnd.randint(10, 99)} {rnd.randint(10, 99)}' for _ in gens]
    v2 = [v for v in VILLES if v not in villes][:3]
    needles.append((P(0, 1), f"Planning : le chef d'équipe du chantier de {v2[0]} est {gens[0]}."))
    needles.append((P(0, 1), f"Planning : le chef d'équipe du chantier de {v2[1]} est {gens[1]}."))
    needles.append((P(0, 1), f"Congés : pendant les congés de {gens[0]}, c'est {gens[2]} qui le remplace sur tous ses chantiers."))
    needles.append((P(0, 1), f"Congés : pendant les congés de {gens[1]}, c'est {gens[3]} qui le remplace sur tous ses chantiers."))
    for i in range(5): needles.append((P(0, 1), f"Annuaire : {gens[i]} se joint au {tels[i]}."))
    q2v = v2[0]; a2 = tels[2]
    # Q3 : devis > 5 000 € TTC, 9 devis dont 2 ANNULÉS par une note séparée
    ids = [2026100 + t * 10 + i for i in range(9)]
    montants = [rnd.choice([rnd.randint(800, 4900), rnd.randint(5100, 14000)]) for _ in ids]
    for i, m in zip(ids, montants): needles.append((P(0, 1), f"Devis n°{i} : {m} € TTC pour {rnd.choice(CLIENTS)}."))
    grands = [i for i, m in zip(ids, montants) if m > 5000]; petits = [i for i, m in zip(ids, montants) if m <= 5000]
    annules = rnd.sample(grands, min(2, len(grands))) if len(grands) >= 2 else grands[:1] + rnd.sample(petits, 1)
    for i in annules: needles.append((P(0, 1), f"Suivi commercial : le client a annulé le devis n°{i}, ne plus le compter."))
    a3 = str(sum(1 for i, m in zip(ids, montants) if m > 5000 and i not in annules))
    # Q4 : tarif horaire de POSE, mis à jour 4 fois, mêlé à 4 mises à jour du tarif de DÉPANNAGE
    pose = rnd.sample(range(38, 79), 4); dep = rnd.sample(range(45, 99), 4)
    pp = sorted(P(0, 1) for _ in pose); pd = sorted(P(0, 1) for _ in dep)
    for p, v in zip(pp, pose): needles.append((p, f"Mise à jour du tarif horaire de pose : {v} €/h à compter de ce jour."))
    for p, v in zip(pd, dep): needles.append((p, f"Mise à jour du tarif horaire de dépannage : {v} €/h à compter de ce jour."))
    a4 = str(pose[-1])
    # Q5 : fonction qui dépend de DEUX constantes définies dans deux autres fichiers (+ constantes pièges)
    X = rnd.choice(['SDB', 'CUISINE', 'DOUCHE', 'CARRELAGE']); n = rnd.choice([5, 8, 10, 12, 15, 20, 25]); frais = rnd.choice([15, 20, 25, 30, 35])
    needles.append((P(0.05, 0.95), f"# ===== tarifs.py =====\nTAUX_REMISE_{X} = {n / 100}\nTAUX_REMISE_AUTRE = 0.3\nTAUX_REMISE_{X}_ANCIEN = 0.4  # plus utilisé"))
    needles.append((P(0.05, 0.95), f"# ===== frais.py =====\nFRAIS_DOSSIER = {frais}\nFRAIS_DEPLACEMENT = 45"))
    needles.append((P(0.05, 0.95), f"# ===== remises.py =====\nfrom tarifs import TAUX_REMISE_{X}\nfrom frais import FRAIS_DOSSIER\n\ndef remise_{X.lower()}(montant):\n    return round(montant * (1 - TAUX_REMISE_{X}) + FRAIS_DOSSIER, 2)"))
    a5 = f'{round(200 * (1 - n / 100) + frais, 2):g}'
    # insertion aux positions demandées
    for p, txt in sorted(needles, key=lambda x: -x[0]):
        parts.insert(int(p * len(parts)), txt)
    doc = '\n\n'.join(parts)
    qs = (f"1. Quel est le code d'accès actuel du chantier de {q1v} ?\n"
          f"2. Le chef d'équipe du chantier de {q2v} est en congés : quel est le numéro de téléphone de la personne qui le remplace ?\n"
          f"3. Combien de devis encore valables (non annulés) mentionnés dans le document dépassent 5 000 € TTC ?\n"
          f"4. Quel est le tarif horaire de pose en vigueur à la fin du document (dernière mise à jour) ? Donne seulement le nombre.\n"
          f"5. Que renvoie remise_{X.lower()}(200) d'après le code du document ? Donne seulement le nombre.")
    prompt = ("Voici un long document de travail (notes de chantier, articles et code Python mélangés).\n\n<document>\n" + doc +
              "\n</document>\n\nRéponds aux questions suivantes en t'appuyant uniquement sur le document :\n" + qs +
              '\n\nTermine ta réponse par un objet JSON sur une seule ligne : {"q1": "...", "q2": "...", "q3": "...", "q4": "...", "q5": "..."}')
    return {'id': f'longctx_{t}', 'prompt': prompt, 'answers': {'q1': a1, 'q2': a2, 'q3': a3, 'q4': a4, 'q5': a5}, 'chars': len(prompt)}
with open(os.path.join(OUT, 'longctx.jsonl'), 'w') as f:
    for t in range(N):
        x = task(t); f.write(json.dumps(x, ensure_ascii=False) + '\n')
print(N, 'tâches,', TARGET, 'caractères visés chacune')
