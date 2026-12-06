**La priorité pour Pi est d’améliorer les tests que Qwen écrit lui-même.** Dans les cinq essais d’agenda, il a dû corriger au moins un scénario ou un résultat attendu. Dans un seul, C1, une exigence lui échappe malgré 27 tests locaux au vert. Les dix essais ont été réalisés sans `AGENTS.md` et portent sur trois tâches. Ils permettent de choisir des règles à tester, sans établir leur efficacité.

## Difficultés observées

| Difficulté | Preuve et fréquence | Coût et attribution |
|---|---|---|
| Tests fondés sur une prémisse fausse | **5/5 agendas.** C1 t.14 confond créneaux proposés et rendez-vous cumulés. C2 t.13 oublie la fin d’une plage horaire. C3 t.8 constate « So my test reservation itself is infeasible! ». Même erreur de trajet initial en C4 t.18 et G4 t.18. | Le modèle doit réécrire ses tests. Plus grave, une assertion peut réussir sans exercer la règle visée, comme le relève C4 t.13. Phénomène présent avec les deux modes d’outils. |
| Exigence reconnue mais manquée au point d’entrée public | **1/5 agendas**, cas isolé. C1 t.9 prévoit « also find_slots ignores cancelled ones ». T.19, il annonce « All 27 tests pass ». Le correcteur valide `active_bookings` mais échoue sur deux appels à `find_slots`, dont le plafond quotidien. | **34/36.** Le bilan des tests locaux est exact. C’est leur couverture qui donne au modèle une confiance excessive. |
| Hésitation devant une exigence explicite | **4/4 correctifs**, B1 t.8–11, B2 t.7, B3 t.6, B4 t.12–15. B4 t.14 écrit « Actually, maybe I'm overthinking the logo issue », puis réexamine si deux lignes sur ordinateur seraient acceptables alors que le brief en demande une. | Le seul tour 14 de B4 génère **4 126 tokens**. Les quatre solutions obtiennent 19/19. L’hésitation coûte du calcul, sans perte de points observée. Le navigateur indisponible complique la mesure des dimensions. |
| Lectures et écritures coûteuses | B2 et B3, **2/2 correctifs en codemode**, relisent des fichiers. B3 t.3 explique « The output was truncated » après une sortie de 23 989 tokens. C2 et C3, **2/2 agendas en codemode**, rencontrent une erreur de guillemets. C3 t.8 reçoit « SyntaxError: unexpected end of string », puis réécrit le fichier de tests entier. | Interaction modèle–outils. Malgré ces incidents, le codemode réduit les allers-retours de 58 % sur les correctifs. Sur l’agenda, il augmente les tokens générés de 26 %. |
| Vérifications mal calibrées | **2/4 correctifs** réessaient Chrome après un refus, B1 t.18–19 et B4 t.11–12 (« Operation not permitted »). **1/1 site Pi**, A4 t.17, annonce « ratio ≥ 4,5 partout » après des estimations sur certaines couleurs. Sa propre sortie t.12 montre aussi une image sans `loading`, en plus du hero. | Les relances coûtent des tours. Le bilan universel dépasse les contrôles exécutés. Le blocage du navigateur et l’absence de vision relèvent du banc. |
| Relecture française trop ciblée | **1/1 site Pi.** A4 t.9 repère « nous coordination l'ensemble », mais la relecture aveugle retrouve « Sol parfaitement plane » et « Désiré pour démarrer ». | Textes **1/5** chez Pi, **1–2/5** dans les cinq harness sur le même brief. Le signal dépasse Pi, mais repose sur une seule tâche rédactionnelle. |

## Que garder du fichier actuel ?

**À conserver.** Lire avant d’éditer, limiter les changements, exécuter les tests et en lire la sortie correspondent déjà aux bonnes habitudes de Qwen. Les quatre correctifs atteignent 19/19. G4 t.11–12 découvre, corrige et revérifie son propre oubli sur les jours de fermeture. C1 justifie le contrôle par le point d’entrée public. A4 justifie la relecture française et la mention explicite des limites dans le bilan.

**À reformuler.** L’anglais systématique cadre mal avec les demandes françaises. Après deux échecs, changer de méthode permet de poursuivre en autonomie. Les outils navigateur nommés, les captures et le contrôle syntaxique automatique supposent des capacités à vérifier dans le harness utilisé.

**Sans bénéfice démontré ici.** Le `TODO.md` obligatoire, la copie littérale de chaque chemin, la recherche web systématique et les rappels macOS. Les limites sur les opérations sensibles restent des préférences utilisateur. L’interdiction générale de supprimer contredit d’ailleurs l’ordre d’effacer `TODO.md`. Les lacunes les mieux documentées concernent la conception des tests et le coût des hésitations.

## Sept règles candidates

À comparer sur de nouvelles tâches, à version de Pi et mode d’outils constants.

| Règle à insérer | Cible et mesure |
|---|---|
| Derive expected results from the specification and check that test inputs satisfy every prerequisite. | Tests mal construits → nombre de scénarios corrigés. |
| Test each exception through the public entry point with inputs that would fail if the exception were ignored. | Couverture trompeuse → exceptions manquées au correcteur caché. |
| When reasoning repeats, run the smallest check that distinguishes the remaining possibilities. | Hésitation → tokens avant le premier contrôle décisif. |
| Batch independent inspections, return relevant excerpts, and use direct file tools for multiline edits when available. | Relectures et échappement → sorties tronquées, reprises et tokens. |
| After a tool reports a permission denial, switch to an available check and record what remains unverified. | Blocage → relances après refus. |
| Match each completion claim to a check you actually ran and state the scope of its result. | Bilan trop large → affirmations sans preuve correspondante. |
| Reread user-facing text in its requested language, checking agreement, natural phrasing, and consistency with the brief. | Qualité rédactionnelle → fautes restantes et note à l’aveugle. |