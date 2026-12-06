# Plan de la session GPU (décidé le 2026-12-05)

Machine : Verda RTX PRO 6000 96 Go, à la demande (pas spot). Crédit : 70 €. l'utilisateur délègue toutes les décisions ; règle : « pas brûler de l'argent pour rien ».
Estimation : ~16 h (~45 €) en DEUX sessions, marge ~9 h.

## Règles de dépense
- Rien ne se règle ni ne se débogue sur le GPU : tout est écrit et testé avant (Mac + un serveur Linux).
- Une seule commande lance la file ; budget en heures dans la file ; arrêt automatique quand la file est finie ou le budget atteint.
- Résultats copiés en continu vers le Mac (rsync) : rien de perdu si l'instance s'arrête.
- Téléchargements en parallèle du travail ; supprimer chaque modèle après usage (disque de l'instance).
- Fin de session : supprimer l'instance ET son disque sur Verda (un disque oublié reste facturé).

## Session 1 (~8 h) : qualité
1. Installation (~1 h) : llama.cpp b13005+ CUDA, outils, téléchargements (référence Q8_0 + candidats de CANDIDATS.md).
2. Étage 1 (~2 h) : KLD / top-1 contre la référence Q8_0, corpus de l'utilisateur (français, code, appels d'outils, longs documents) ; ~25 combinaisons cœur × table PLE × cache × experts.
3. Versions maison (~1,5 h) : imatrix sur son usage, mélange ~17 Go ; REAP CodeSec → GGUF.
4. Étage 2 (~3,5 h) : benchmarks connus (centaines de questions) sur les 5 meilleurs.
5. Taux d'acceptation MTP.
→ Rendre le GPU.

## Entre les deux (Mac, gratuit)
Vitesse des finalistes sur le Mac : llama.cpp b13005, MTP, table PLE (lectures SSD), n-grammes, experts sur CPU. On élimine ce qui est trop lent.

## Session 2 (~8 h) : comportement
Étage 3 : tâches d'agent difficiles (nouvelles, 50–100 tests cachés, points partiels, calibrées à 50–70 % pour la référence) + rédaction française notée à l'aveugle (Neon/Astra) ;
2–3 finalistes × réglages (température 0,6/1,0, effort, codemode off/on/only, AGENTS.md aucun/actuel/proposé) ; 3+ essais chacun, 6 runs en parallèle.

## Ordre de préparation
1. Corpus de l'étage 1 + scripts KLD (testés sur le Mac avec le modèle local, à petite échelle).
2. Choix et scripts des benchmarks de l'étage 2 (testés sur un serveur Linux contre un faux serveur).
3. Script d'installation Verda + file + arrêt automatique + rsync.
4. Bench d'agents sous Linux (bwrap) + nouvelles tâches difficiles (pour la session 2).
