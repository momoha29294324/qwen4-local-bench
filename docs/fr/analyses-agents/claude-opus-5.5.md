# Analyse Claude (Opus 5.5) — difficultés de Qwen4 dans 10 runs Pi, sans AGENTS.md

## Ce qu'il fait bien (à ne pas casser)
- Lit la consigne et la spec en premier, liste les bugs trouvés dans sa réflexion (C1, C4, G4 : « Bugs found so far: 1… 2… »).
- Lance les tests et ne s'arrête pas sur un échec : dernier lancement de tests OK dans les 5 runs agenda ; C4 a eu 2 lancements en échec puis a corrigé.
- Écrit ses propres tests (C1 : 22 tests, G4 : 23 tests) et un résumé final propre.
- Veut vérifier un rendu dans un vrai navigateur (B1, B4 cherchent Chrome/playwright) : bon réflexe, bloqué ici par le bac à sable du bench.

## Difficultés récurrentes
1. **Corrige ou écrit une fonction, mais ne la branche pas là où elle sert** (modèle, 2 harness) :
   C1 corrige `active_bookings` (« canceled » → « cancelled ») mais `find_slots` ne filtre jamais les annulés → 2 tests cachés ratés ;
   cette nuit, Claude Code + Qwen a écrit `closed_days` sans jamais l'appeler dans `find_slots` (32/36). Ses 22 tests testaient la fonction isolée, pas le point d'entrée.
   → La règle 4 de l'AGENTS.md actuel vise exactement ça : preuve qu'elle est utile ; à renforcer par « tester chaque règle de la spec via la fonction publique ».
2. **Affirme « corrigé / fini » sans l'avoir prouvé de bout en bout** (C1 : « cancelled bookings were never dropped → fixed », faux pour find_slots).
3. **Raisonne en boucle au lieu de vérifier** : B4 hésite 72 fois (« Wait / Hmm / Actually »), dont une longue boucle sur le logo,
   avec une affirmation CSS fausse (« contiguous text is wrapped in an anonymous flex item… So 2 lines »). B1 41, C2 64, C3 49.
   → règle : après deux hésitations sur la même question, arrêter de raisonner et faire une expérience (commande, test, navigateur).
4. **Écrit le code dans sa réflexion, puis le réécrit dans l'outil** : 4 à 9K caractères de blocs de code dans la réflexion sur les runs agenda
   (C3 9,3K, C1 5,7K, C4 5,4K, G4 4,6K), soit 10–20 % de la réflexion. Double génération = temps perdu. Gain incertain (le brouillon aide peut-être) → à mesurer.
5. **Relit les gros fichiers en entier** : style.css (28 Ko) lu 6 fois dans B4, 3 fois dans B2 ; ~8K tokens par lecture.
   Le codemode le corrige de lui-même (B2/B3 filtrent les lignes utiles). → règle : au-delà de ~300 lignes, chercher (grep) puis lire seulement la zone utile.
6. **Français faible** (textes 1–2/5 partout, limite du modèle) : une règle ne le rendra pas bon ; la relecture finale de l'AGENTS.md actuel reste raisonnable.

## Sur l'AGENTS.md actuel
- Confirmées par les traces : règle 4 (vérifier que tout est appelé + exemple de bout en bout), « Facts, not guesses », browser_check pour les pages web.
- Peu ou pas de preuves : TODO.md (aucun run n'en a eu besoin ; coûte des tours), « If an edit fails… » (1 seul edit raté sur 10 runs).
- Manquent : tester chaque règle de la spec par le point d'entrée public ; casser les boucles d'hésitation par une expérience ; lire les gros fichiers par morceaux.
