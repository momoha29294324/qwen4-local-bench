# Session GPU (RTX PRO 6000 96 Go, Verda, 70 €) — candidats à tester (repérage du 2026-12-05)

But : la meilleure combinaison vitesse × intelligence × RAM pour Qwen4-35B-A3B sur le Mac M5 24 Go (llama.cpp).
Le GPU mesure la QUALITÉ et le COMPORTEMENT (valables sur le Mac) ; le Mac mesure ensuite la VITESSE des gagnants.
Contrainte Mac : poids sur le GPU (« cœur ») ≤ ~17,5 Go (aujourd'hui UD-IQ3_XXS = 17,2 Go, pic 22,2/24 Go à 64K q8) ; la table PLE (« engram », 160 M lignes × 128) reste sur le SSD et en cache RAM si possible.

## A. Cœur du modèle (quantif), à table PLE égale
| Candidat | Poids GPU | Qualité annoncée | Note |
|---|---|---|---|
| unsloth UD-IQ3_XXS (actuel) | 17,2 Go | non publiée (entre UD-IQ2_M 0,093 et mieux) | point de référence |
| unsloth UD-IQ2_M / UD-Q2_K_XL / UD-IQ3_S | 15,1 / 16,2 / ~18,3 | UD-IQ2_M : KLD 0,093, top-1 ? | gamme Unsloth |
| KarLexAI KLX-IQ1_M | 14,3 | KLD 0,154 (UD-IQ1_M 0,218) | plus petit → plus de RAM pour la table |
| KarLexAI KLX-IQ2_S / IQ2_M | 18,6 / 19,6 | KLD 0,088 / 0,078 (meilleurs que UD de même taille) | un peu trop gros : tester avec experts en partie sur CPU (--n-cpu-moe / --moe-cache-mib) |
| ggml-org Q2_K | ~16,4 | experts gate/up Q2_K, down Q4_K, reste Q8_0, sans imatrix | quantif « officielle » simple |
| AtomicChat AD-IQ2-Quality-v2 | 17,6 (+ table 5,76) | 85,5 % de mots identiques au BF16 | met les octets dans les experts, pas dans la table |
| IsValorum APEX MiniPlus / NanoPlus V3 | 15,2 / 12,2 | à mesurer | |
| Synchopate MaxQ-16GB | 11,7 (MTP inclus) | auteur : PPL 7,14 | compatible llama.cpp d'origine ; leurs binaires : JAMAIS |
| **Maison : imatrix calibrée sur l'usage de l'utilisateur** (français + code + traces d'agent), mélange réglé pour ~17 Go | ~17 | à mesurer | fabriquée sur le GPU depuis le BF16/Q8 |
| **REAP (experts élagués)** : MubitLabs CodeSec REAP-25 % / 50 % (BF16, calibré code) → GGUF fait sur le GPU | à 50 % d'experts, le cœur en Q4 tient dans ~17 Go | à mesurer | « découverte » : moins d'experts mais plus précis |

## B. Table PLE (engram), à cœur égal
IQ4_NL 11,52 Go (actuel) · Q5_1 15,36 · Q8_0 21,76 · MXFP4 10,88 · SignedQ2_0 5,76 (Synchopate, AtomicChat) · Q1_0 2,88 (Particle) · maison depuis BF16 (40,96 Go).
Unsloth : table Q8_0 = −6 % de KLD contre IQ4_NL. Plus petite = plus de table en cache RAM = plus rapide sur le Mac.

## C. Vitesse sur le Mac (à mesurer sur le Mac seulement)
- llama.cpp **b13005** (correctifs MTP Qwen4 du 2026-12-05) contre b12977.
- **MTP** (--spec-type draft-mtp, n-max 1/2/3 ; Unsloth : ×1,3, acceptation 0,89 à n-max 1) ; tête MTP Q4_0 (1,1 Go) au lieu de Q8_0 (2 Go) pour la mémoire GPU. Le taux d'acceptation se mesure sur le GPU.
- **Décodage spéculatif par n-grammes** sans mémoire en plus : ngram-mod, ngram-cache, ngram-map-k (utile quand il recopie du code).
- Experts en partie sur le processeur (--n-cpu-moe, --moe-cache-mib) pour un cœur plus gros que 17,5 Go.
- Cache de contexte q8 / q4 / f16 (qualité en contexte long mesurée sur le GPU).
- 6 experts actifs au lieu de 8 (override expert_used_count) : plus rapide, perte mesurée sur le GPU.
- Lecture de la table : -lzm on / auto, -ot per_layer_token_embd=CPU ; relevé des lectures SSD (pageins).
- Hors llama.cpp (faible priorité) : MLX (oQ-mtp, REAP MLX de mchen04), Strata, NInfer.

## D. Réglages de comportement (sur le GPU, 8–10 essais chacun)
Température 0,6 / 1,0 (Qwen recommande 1,0 en réflexion) · effort low / high / xhigh · preserve_thinking oui/non · presence_penalty · codemode off / on / only · AGENTS.md aucun / actuel / proposé (sur tâches nouvelles).

## E. Variantes optionnelles
Abliterated/uncensored sérieuses (synthetic0x Heretic, OpenUncensored, Kujira CHiPS UD) : mesurer leur perte d'intelligence.
Écartés : Looped (gain ≈ 0), binaires llama-modchip (Linux x86, non vérifiés), Particle Q1 seul (refusé, mais gardé comme point de la courbe PLE).
