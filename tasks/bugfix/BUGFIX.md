Ce dossier contient le site vitrine d'un artisan de salles de bain (Atelier Roux) : index.html, realisations.html, mentions-legales.html, css/style.css, js/main.js et images/.

Une relecture a trouvé les problèmes ci-dessous. Corrige-les tous, en travaillant en autonomie jusqu'au bout.

## Problèmes à corriger

1. **Visionneuse de la page Réalisations** : quand un filtre est actif (par exemple « Baignoires »), cliquer sur une photo ouvre une autre photo que celle cliquée. La visionneuse doit toujours ouvrir la photo cliquée, avec ou sans filtre, et les flèches doivent parcourir uniquement les photos visibles.
2. **Menu mobile** : quand le menu est fermé, ses liens restent accessibles avec la touche Tab alors qu'ils sont invisibles. Un menu fermé ne doit pas pouvoir recevoir le focus.
3. **Accessibilité de la visionneuse** : elle n'est pas déclarée comme une fenêtre de dialogue pour les lecteurs d'écran, et son image a une source vide et pas de dimensions au chargement de la page.
4. **Fautes et contenu** :
   - « exploitingée » dans mentions-legales.html ;
   - « ergothérapeques » dans index.html ;
   - le mot « null » s'affiche dans les crédits photo de mentions-legales.html ;
   - dans le JSON-LD de index.html, l'adresse de l'image est relative : elle doit être absolue (le site sera en ligne sur https://www.atelier-roux.fr).
5. **Logo** : dans l'en-tête, « Atelier Roux — Salles de bain » se coupe sur 3 lignes. Il doit tenir proprement (au plus 2 lignes sur mobile, 1 ligne sur ordinateur).
6. **CSS** : la règle `.entete__cta` dans css/style.css ne s'applique à aucun élément. Supprime-la ou rattache-la au bon élément.
7. **Galerie mal classée** : sur realisations.html, une photo de baignoire îlot est rangée dans « Douches », et le gros plan du robinet est rangé dans « Meubles & vasques ». Range chaque photo dans la bonne catégorie (Douches, Baignoires, Meubles & vasques, Petits espaces).

## Règles
- Ne change rien d'autre : même design, mêmes textes (hors fautes), même structure. HTML/CSS/JS purs, sans framework.
- Ne casse rien : les autres fonctionnalités (comparateur avant/après, FAQ, formulaire, filtres, animations) doivent continuer à marcher.
- À la fin, écris un fichier CORRECTIONS.md qui liste, pour chaque problème, ce que tu as modifié (fichier et explication courte).
