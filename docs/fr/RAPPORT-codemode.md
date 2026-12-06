# Bench codemode — Pi 1.8.0 + Qwen4 local (2026-12-05, 09:52 → 11:36)

Modèle : Qwen4-35B-A3B UD-IQ3_XXS (llama.cpp b12977, 128K, cache q4, vision coupée), température 0,6, effort high, même proxy.
A/B : pi18 (outils read/bash/edit/write) contre pi18cm (codemode « only » : un seul outil, des scripts JS qui appellent les outils).
Tâches : **bugfix** (7 bugs sur le site Atelier Roux, correcteur hidden/bugfix/grade.mjs, 19 vérifications dans un Chrome headless distant ;
validé 19/19 sur un corrigé et 4/19 sur l'original) et **agenda** (36 tests cachés). 2 essais par camp, ordre ABBA. Site retiré (91 % d'écriture de fichiers).
Afficheur pendant les runs : regarder.py dans Warp (mêmes conditions pour les 8 runs). Vitesse ~30 tok/s (34 cette nuit) : ne pas comparer les minutes à la nuit.

| Run | Tâche | Codemode | Note | Min | Requêtes | Tokens générés | Prefill (tokens) | Total relu (≈ API) | Contexte max | Actions (dans scripts) | Réflexion (car.) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | bugfix | sans | 19/19 | 10,8 | 28 | 16,5K | 33,2K | 906K | 48K | 29 | 30K |
| B4 | bugfix | sans | 19/19 | 12,3 | 25 | 18,4K | 33,5K | 828K | 50K | 30 | 42K |
| B2 | bugfix | avec | 19/19 | **7,7** | **11** | **11,1K** | 31,6K | **272K** | 43K | 10 scripts / 18 | 22K |
| B3 | bugfix | avec | 19/19 | **6,8** | **11** | **9,8K** | 28,8K | **276K** | 39K | 10 scripts / 28 | 17K |
| C1 | agenda | sans | 34/36 | **13,8** | 19 | **24,3K** | 9,8K | 326K | 34K | 25 | 35K |
| C4 | agenda | sans | 36/36 | **13,7** | 23 | **24,4K** | 8,4K | 450K | 33K | 24 | 37K |
| C2 | agenda | avec | 36/36 | 18,2 | 21 | 31,9K | 11,5K | 502K | 43K | 20 scripts / 39 | 50K |
| C3 | agenda | avec | 36/36 | 17,0 | 12 | 29,8K | 8,5K | 251K | 38K | 11 scripts / 25 | 48K |

## Conclusions
- **Tâche où il faut fouiller (bugfix) : le codemode gagne nettement**, sans chevauchement entre les camps : −37 % de temps, −58 % d'allers-retours,
  −40 % de tokens générés, −68 % de total relu (ce qu'une API facturerait), réflexion −46 %, même note (19/19 partout).
  Qwen lit plusieurs fichiers en parallèle (Promise.all), filtre le CSS de 28 Ko avant de le lire, et fait toutes les corrections dans un seul script.
- **Tâche surtout d'écriture de code (agenda) : le codemode coûte** +28 % de temps et +26 % de tokens générés (réflexion +36 %), pour une qualité égale
  (36/36 ×2 avec ; 34/36 et 36/36 sans → le 34 de C1 était du hasard). Allers-retours et total relu : pas de tendance nette (21/12 contre 19/23).
- **En local, le gain vient de la réflexion, pas de la lecture** : le prefill ne bouge pas ; chaque aller-retour évité est une relance de réflexion en moins.
- Qwen 4 (3 Md de paramètres actifs, IQ3) sait se servir du codemode ; aucune perte de qualité.
- Recommandation : codemode au quotidien avec Pi 1.8 ; tester le mode « on » (outils normaux pour écrire + scripts pour fouiller), qui pourrait garder le gain du bugfix sans le coût de l'agenda.

Limites : 2 essais par camp ; une seule machine ; afficheur ouvert pendant les runs ; correcteur bugfix plafonné (19/19 partout : il ne départage pas la qualité).
Suite : voir IDEES-2026-12-05.md.
