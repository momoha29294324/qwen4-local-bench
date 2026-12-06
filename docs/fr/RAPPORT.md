# Bench des harness avec Qwen4 local — rapport (nuit du 2026-12-04 au 05)

Modèle : Qwen4-35B-A3B UD-IQ3_XXS (llama.cpp b12977, profil 128K, cache q4, port 8002), température 0,6, effort high, même proxy pour tous. Runs isolés (HOME neuf, protection sandbox-exec, pas d'application de /Applications). Tâches : **site** « Atelier Roux » (max 100 min) et **agenda** Python à 36 tests cachés (max 60 min). Un essai par harness. Codex, les variantes de réglages et les 2es essais sont reportés (`queue-later.txt`).

## Tous les runs

| Run | Harness | Tâche | Min | Issue | Agenda | Requêtes | Tokens générés | Génération tok/s | Lecture tok/s | Lecture (min) | Contexte max | Cache réutilisé | 1er prompt | RAM libre min | Swap max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1-claude | Claude Code | site | 55.1 | erreur (code 1) | — | 39 | 93K | 32.6 | 443.9 | 3.4 | 109K | 96.4 % | 11.7K | 7 % | 0.9 Go |
| A2-qwen | Qwen Code | site | 23.9 | fini | — | 29 | 43K | 33.7 | 446.1 | 2.6 | 73K | 95 % | 11.4K | 7 % | 1.0 Go |
| A3-opencode | OpenCode | site | 100.3 | coupé (temps max) | — | 70 | 176K | 33.5 | 446.3 | 10.2 | 76K | 86.1 % | 6.6K | 7 % | 0.9 Go |
| A4-pi | Pi | site | 22.4 | fini | — | 17 | 44K | 34.2 | 445.4 | 0.6 | 51K | 96.9 % | 1.6K | 8 % | 1.0 Go |
| A5-hermes | Hermes | site | 100.3 | coupé (temps max) | — | 76 | 165K | 32.3 | 428.3 | 12.4 | 103K | 93 % | 10.6K | 7 % | 1.4 Go |
| G1-claude | Claude Code | agenda | 57.4 | fini | 32/36 | 38 | 107K | 32.7 | 444.3 | 2.7 | 104K | 96.3 % | 11.7K | 7 % | 1.0 Go |
| G2-qwen | Qwen Code | agenda | 17.2 | fini | 36/36 | 24 | 31K | 33.8 | 451.4 | 1.9 | 54K | 93.8 % | 11.3K | 7 % | 1.1 Go |
| G3-opencode | OpenCode | agenda | 56.6 | erreur (code 1) | 36/36 | 48 | 109K | 34 | 440.7 | 2.9 | 54K | 94 % | 6.6K | 7 % | 1.0 Go |
| G4-pi | Pi | agenda | 14 | fini | 36/36 | 23 | 28K | 34.4 | 405.3 | 0.4 | 37K | 98 % | 1.4K | 7 % | 1.0 Go |

## Ce qu'il faut retenir
- **Pi** et **Qwen Code** : les plus efficaces (site en 22–24 min, agenda 36/36 en 14–17 min, peu de tokens). Pi a le prompt le plus léger (1,4K tokens, 4 outils).
- **Hermes** : le plus rigoureux (tests d'interaction Playwright écrits par lui, vrai bug mobile trouvé et corrigé, contexte compressé seul 98K → 36K, encaisse les erreurs de vision), mais le plus lent : coupé à 100 min, site complet. Son navigateur intégré n'a pas pu démarrer dans la protection du banc (asymétrie à corriger).
- **Claude Code** : site écrit puis arrêt après 10 réessais en lisant une capture (le serveur n'a pas la vision) ; agenda 32/36 : `closed_days` bien écrit mais jamais appelé dans `find_slots` (fériés et ponts proposés). Gros prompt (11,7K), contexte qui monte le plus (108K). Pas fait pour un modèle local sans vision ; match retour prévu avec navigateur + vision.
- **OpenCode** : site coupé à 100 min avec 2 pages manquantes (66 lectures de son propre CSS sur 88 actions) ; agenda 36/36 mais sortie en erreur (recherche web non autorisable en mode non interactif).
- **Machine** : aucun plantage du serveur ; génération 30–35 tok/s (34–35 à 0–16K, 31–33 à 48–96K, 30 au-delà de 96K), lecture ~445 tok/s ; ~7 % de RAM libre au plus bas, swap 1–1,5 Go, aucune alerte thermique. Hier (applis ouvertes, avant ménage) : 25–26 tok/s → la RAM libre compte (table PLE lue sur le SSD et gardée en cache).


## Résultats à l'aveugle (2026-12-05, 08:10)

| Harness | Site | Visuel (l'utilisateur) /25 | Détail [1re impr., Beauté, Confiance, Textes, Plaisir] | Code (sous-agent Opus) /25 | Total /50 | Temps du site |
|---|---|---|---|---|---|---|
| Pi | A | 15 | 4, 3, 4, 1, 3 | 20 | **35** | 22 min |
| Claude Code | B | 14 | 2, 4, 3, 2, 3 | 21 | **35** | 55 min (arrêt en erreur) |
| Hermes | C | 12 | 3, 4, 3, 1, 1 | **22** | 34 | 100 min (coupé) |
| Qwen Code | E | 12 | 2, 3, 3, 1, 3 | 17 | 29 | 24 min |
| OpenCode | D | 15 | 2, 4, 3, 2, 4 | 10 | 25 | 100 min (coupé, 2 pages manquantes) |

- Textes : 1 à 2/5 partout (l'utilisateur a survolé ; « tout le monde est nul ») → la limite vient du modèle (français de Qwen), pas du harness ; même constat que le test du 2026-12-04.
- Paris de l'utilisateur dans ses notes : 0/4 (il a pris B pour OpenCode et D pour Claude Code, C pour Pi, E pour Hermes).
- Visuel resserré (12–15/25) : le harness change surtout l'efficacité et la solidité du code, peu le rendu.

## Interventions
Voir `journal.md` (une seule intervention d'infrastructure pendant la nuit : rangement de /tmp entre les runs ; changements avant la nuit : relevé mémoire, mesures supplémentaires, pause des services).
