# Config Qwen4 gagnante (banc du 5 décembre 2026)

À garder jusqu'à la sortie d'un modèle ou d'une technique qui la bat.

## Ce qu'on garde

| Élément | Choix |
|---|---|
| Modèle | Qwen4-35B-A3B, quant Unsloth **UD-IQ2_M** (cœur, 15,1 Go) |
| Table PLE | celle d'**UD-IQ3_XXS** (partie 2, 11,5 Go), lue à la demande sur le SSD (`--ple`, `-lzm on`) |
| Moteur | llama.cpp **b13005** (Metal, macOS arm64) |
| Contexte | **128K**, cache 4 bits (`-ctk q4_0 -ctv q4_0`) |
| Accélération | **MTP profondeur 1** (`--spec-type draft-mtp --spec-draft-n-max 1`) |
| Réglages | effort de réflexion high, température 0,6, top-p 0,95, top-k 20 |
| Vision | **allumée** (mmproj F16 sur le processeur) : testée avec la MTP le 2026-12-05 soir, même vitesse, aucun swap ; `QWEN4_VISION=0` pour l'enlever |

Lancer : `qwen4-128k` (arrêter : `qwen4-stop`, stats : `qwen4-stats`). Vérifier la commande sans rien charger : `QWEN4_DRY=1 qwen4-128k`.

## Pourquoi (chiffres du banc)

- MacBook M5 24 Go, 128K, cache q4 : **~40 / 43 / 42 tok/s** à 2K / 48K / 98K de contexte (ancienne config UD-IQ3_XXS sans MTP : 33 / 31 / 29).
- Intelligence (GPU Verda, mêmes questions) : UD-IQ2_M = UD-IQ3_XXS dans les marges d'erreur (HumanEval+ 92,1 / IFEval 80,2 / MMLU-Pro 82,9 / longctx 100 %).
- Bench MTP + vision (results/mtp-vision/bench.log) : sans vision 39,6-41,4 / 39,7 / 44,2 tok/s, avec vision 39,2-41,0 / 40,9 / 44,1 (2K / 48K / 98K) ; contrôle final identique ; 4/4 sur les images ; RAM libre 10 % au lieu de 13 %, 0 swap.
- Mesuré une ou deux fois par point, sur du texte continu. Reste à confirmer : contexte ~125K, vraie session Pi, 3 répétitions.
- Tout le détail : `dashboard-resultats.html` (données : `dashboard-data.json`).

## Si le Mac perd le modèle

Le modèle n'est pas sauvegardé (choix de l'utilisateur) : il se retélécharge à l'identique depuis Hugging Face.
Dépôt `unsloth/Qwen4-35B-A3B-GGUF`, **révision `85a51187d937d87d799be9a10fa30732ee31432c`** : les 3 fichiers du Mac ont été vérifiés identiques à cette révision le 2026-12-05 (empreintes ci-dessous et dans `SHA256SUMS`).

| Fichier | Taille | SHA-256 |
|---|---|---|
| UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf | 15 092 736 096 | 01099c649b59bf60a5560403b198c0b95267fa631393d108e8ad2580b130be38 |
| UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf | 11 520 258 240 | 419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4 |
| mmproj-F16.gguf (vision, facultatif) | 899 283 200 | 3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6 |

Commande (≈ 27,5 Go, vérifier `df -h` avant) :

    hf download unsloth/Qwen4-35B-A3B-GGUF --revision 85a51187d937d87d799be9a10fa30732ee31432c \
      --include "UD-IQ2_M/*00001-of-00002.gguf" "UD-IQ3_XXS/*00002-of-00002.gguf" "mmproj-F16.gguf" \
      --local-dir ~/llm-models/Qwen4-35B-A3B-GGUF

llama.cpp : release **b13005** de ggml-org/llama.cpp sur GitHub (archive macOS arm64), dans `~/llm-models/llama-b13005/llama-b13005/`.
