# Session Mac du 2026-12-05 (après redémarrage, applis fermées, services en pause)

## Tests de fonctionnement (avant location)
- Cœur seul + --ple de sa propre table = modèle complet (KLD 0, 100 % de mots identiques) ; sans table, llama.cpp refuse de démarrer et le script le note en erreur.
- Étage 2 avec le vrai Qwen4 (b13005) : 9 questions texte + 8 questions avec image, toutes lues et notées correctement (17/17 justes).

## Vitesse propre (UD-IQ3_XXS, génération de 256 tokens, results/mac-speed.csv)
| Réglage | 2K | 16K | 48K | 98K |
|---|---|---|---|---|
| b12977, 64K q8 | 33 tok/s (prefill 540) | 32 (458) | 31 (437) | — |
| b13005, 64K q8 | 33 (532) | 32* (454) | 31* (423) | — |
| b13005, 128K q4 | 33 (520) | — | 31 (438) | 29,4 (428) |
| b13005, 32K q8 | 32,5 (541) | 32 (470) | — | — |
| **b13005, 32K q8 + MTP profondeur 1** | **41 (499)** | **37,5 (442)** | — | — |
| b13005, 32K q8 + MTP profondeur 2 | 38 | 35 | — | — |
| b13005, 32K q8 + MTP profondeur 3 | 34 | 31 | — | — |
\* un essai sur trois à ~27 (variation ponctuelle).
- b13005 = b12977 en vitesse.
- **MTP profondeur 1 (llama.cpp corrigé ce matin) : +25 % à 2K, +17 % à 16K**, 67–68 % des tokens devinés acceptés (37 % le 4 décembre, avant le correctif). Profondeur 2 et 3 : moins bien.
- **MTP en 64K : plantage** (« failed to process speculative batch », mémoire GPU) sur un prompt de 48K. Utilisable seulement jusqu'à ~32K de contexte pour l'instant.
- **Lectures SSD (table PLE)** pendant la lecture du prompt : ~0,4 Go pour 2K, ~3 Go pour 16K, 7–9 Go pour 48K, 16 Go pour 98K. Une table plus petite devrait surtout accélérer les longs prompts.
- RAM libre 10–14 % pendant les mesures, 0 swap au départ.
