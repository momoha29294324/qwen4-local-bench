### 1. Points forts du modèle (habitudes à préserver)

Sur les 10 runs Pi (sans `AGENTS.md`), Qwen4 local montre de très bons réflexes qu'il ne faut pas alourdir :
- **Lecture systématique avant d'éditer** (10/10 runs) et parallélisation naturelle des appels (`read` groupés en C1/G4, `Promise.all` en codemode).
- **Éditions chirurgicales** (4 à 19 lignes/fichier en bugfix, 19/19 ×4) et excellente détection des bugs plantés (5/5 runs agenda).
- **Vérifications autonomes** : `unittest` + ajout de 21–25 tests propres sur agenda, `node --check`, JSON-LD et `html.parser` sur web.
- **Zéro boucle infinie** dans Pi (11–28 tours, contexte max 33–51K), contrairement à OpenCode (66 lectures CSS) ou Claude Code (10 réessais vision).

---

### 2. Difficultés récurrentes

| Difficulté | Runs | Preuves (run, tour, citation ≤ 25 mots) | Coût | Cause |
|---|---|---|---|---|
| **1. Boucles d'hésitation en réflexion** | **8/10** (B1–B4, C2–C4, G4) | B4 T14 : *« Actually wait — maybe there's an even simpler interpretation... Let me reconsider once more »* (4,1K tok) ; C2 T17 : *« Hmm, wait, actually, let me reconsider once more »* (4,4K tok). | **Élevé** : 4K–11K tok/tour (2–6 min locales à 30 tok/s) sans gain de qualité. | Modèle (amplifié par `effort=high`) |
| **2. Calculs mentaux faux (dates, maths, attentes de tests)** | **6/10** (C1–C4, G4, A4) | C1 T14 : *« my test's existing bookings violated the spec's precondition... several of my expectations were just wrong »* ; G4 T10 : *« 2017-01-01 is a Sunday, not a Tuesday »* ; A4 T9 : calcul manuel WCAG (9,1K tok). | **Élevé** : 3–7 tours perdus à déboguer ses propres tests (5 à 8 échecs/run) + gros pics de tokens. | Modèle |
| **3. Exigence de spec oubliée / contrat supposé couvert** | **4/10** Pi (C1, C2, G4, A4) + G1-claude | C1 T9 : *« active_bookings filters "cancelled"; also find_slots ignores cancelled ones »* (non codé ni testé → **34/36**) ; G4 T11 : *« bridge days for the year's own holidays aren't computed »*. | **Critique** : tests cachés ratés (C1 34/36, G1 32/36) ; défauts a11y/brief sur A4 (20/25). | Modèle |
| **4. Français utilisateur faible + relecture superficielle** | **1/1** site Pi (A4) + **5/5** harness | A4 (note-code) : *« Sol parfaitement plane »*, *« Désiré pour démarrer »* ; A4 T9 : *« Let me re-read the files »* (sans appeler `read`) ; A4 T15 : ne `grep` que ses 4 fautes déjà corrigées. | **Élevé** sur tout contenu FR : 1–2/5 en aveugle pour tous les harness. | Modèle (quant IQ3 + français Qwen) |
| **5. Réessais d'une commande bloquée** | **2/10** (B1, B4) + A1-claude | B4 T10–T12 (3 essais Chrome) et B1 T18–T19 (2 essais) après : *« Google Chrome: Operation not permitted »*. | **Moyen** : 1–2 tours et ~1,5K tok perdus. | Blocage = banc ; **réessais = modèle** |
| **6. Lectures tronquées / erreurs d'échappement (codemode)** | **3/10** (B3, C2, C3) | B3 T2 (5 fichiers d'un coup) : *« Warning: truncated output (original token count: 23989) »* ; C2 T7 (`python3 -c` `SyntaxError`) ; C3 T8 (`unexpected end of string` → réécriture totale T9, 4K tok). | **Moyen** : 1–3 tours et jusqu'à 4K tok perdus. | Modèle + friction codemode |

**Preuves faibles / anecdotes (1–2 runs, à ne pas sur-corriger)** : édition devinée de mémoire échouant sur `NOTES.md` (C2 T18–T20, 1 run) ; fichiers laissés dans `/tmp` (A4, C2, coût nul) ; mélange EN/FR dans les commentaires intermédiaires (A4, B1, B2, B4, cosmétique).

---

### 3. Audit de `AGENTS-actuel.md`

- **Confirmées par les données** :
  - *Facts, not guesses* (A4 prétend relire sans lire ; C1 affirme sans tester).
  - *Method #4* (vérifier que chaque règle/fonction est appelée où il faut : cible C1 et G1-claude).
  - *Limits* : ne pas installer sans accord (B4 T14 envisage `npx playwright install`) ; arrêter après échec répété (B1/B4 Chrome).
  - *French text* (1–2/5 partout — mais doit imposer une relecture **sur disque**, pas de mémoire).
- **Contredite / contre-productive** :
  - *Method #5 (`TODO.md` > 5 étapes)* : **à supprimer**. Le modèle gère très bien 5 fichiers / 7 bugs sans checklist ; créer/éditer/supprimer un `TODO.md` ajoute des tours (= relances de réflexion, coût n°1 en local d'après `RAPPORT-codemode.md`).
  - *« Answer in English »* : trop rigide quand la tâche ou l'utilisateur est en français (préférer la langue de l'utilisateur).
- **Inutiles / redondantes** (déjà acquises sans règles) : *Method #1* (lire avant d'éditer), *#2* (petits diffs), première moitié de *#3* (lancer les tests), *#7* (résumé final), *macOS* (`python3` et `sed -i ''` déjà bien utilisés, coût faible si gardé).
- **Non évaluables par ce banc** : `browser_check`/`browser_eval`, `web_search` (à garder pour l'usage réel).
- **Manquantes** : déléguer calculs/dates au code ; couper les boucles d'hésitation ; tester directement chaque contrat public ; lectures ciblées + heredocs ; arrêt immédiat sur `Operation not permitted`.

---

### 4. Six règles candidates (générales, ≤ 25 mots, impératif anglais)

1. **`Use python3 or node to verify dates, math, regexes, and expected test values instead of computing them mentally.`** (18 mots)
   - *Cible* : calculs mentaux faux (#2).
   - *Mesure* : taux d'échecs causés par les tests du modèle au 1er run + tokens de réflexion sur tâches algorithmiques.

2. **`Follow explicit specifications literally; once a simple compliant design works, implement and test it instead of re-debating alternatives.`** (18 mots)
   - *Cible* : boucles d'hésitation (#1).
   - *Mesure* : caractères de réflexion par run et durée murale sur tâches ambiguës/bugfix (objectif : −25 % sans baisse de score).

3. **`Test every public function and specification rule directly; never assume a helper already enforces the contract.`** (16 mots)
   - *Cible* : exigences oubliées (#3).
   - *Mesure* : taux de réussite aux tests cachés sur plusieurs essais répétés (éliminer les échecs type C1 34/36).

4. **`If a command fails with permission denied or an unsupported capability, do not retry with new flags; switch approaches or report it.`** (22 mots)
   - *Cible* : acharnement sur commandes bloquées (#5).
   - *Mesure* : nombre d'appels consécutifs en erreur identique (objectif : 0 réessai).

5. **`Read large files in targeted slices, and pass multi-line scripts via heredocs or files to avoid output truncation and escaping errors.`** (21 mots)
   - *Cible* : troncatures et erreurs d'échappement (#6).
   - *Mesure* : occurrences de `truncated output` et `SyntaxError` dans les traces codemode/bash.

6. **`For user-facing French text, keep phrasing simple, then extract and proofread the actual strings from disk for typos and grammar before finishing.`** (22 mots)
   - *Cible* : français faible et relecture de mémoire (#4).
   - *Mesure* : nombre de fautes résiduelles et note « Textes /5 » en relecture aveugle sur tâches web/rédactionnelles.