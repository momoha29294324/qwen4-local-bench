# CORRECTIONS.md — Corrections demandées dans BUGFIX.md

## 1. Visionneuse : photo cliquée toujours ouverte (filtre actif)
- **js/main.js** — `ouvrirLightbox()` ne calcule plus la position dans la liste complète des liens (qui inclut les photos masquées par le filtre) mais dans la liste `diapositives` collectée à partir des seules photos **visibles**. La photo cliquée s'ouvre donc toujours, et les flèches / le clavier parcourent uniquement les photos visibles.

## 2. Menu mobile fermé hors du focus Tab
- **css/style.css** — dans la media query `max-width: 900px`, le menu fermé (`.nav`) reçoit `visibility: hidden` (et `.nav--ouverte` reçoit `visibility: visible`), avec `visibility` ajoutée à la `transition`. Un élément `visibility: hidden` est retiré du tabulateur : le menu fermé ne peut plus recevoir le focus, tout en conservant l'animation d'ouverture/fermeture.

## 3. Accessibilité de la visionneuse
- **realisations.html** — la visionneuse est déclarée comme boîte de dialogue : `role="dialog" aria-modal="true" aria-label="Visionneuse de photos"`.
- **realisations.html** — l'image `data-img-lightbox` n'a plus d'attribut `src=""` vide (le `src` est posé par le JS à l'ouverture) et porte des dimensions explicites `width="2000" height="1330"` (la CSS `width:auto; height:auto` garde l'affichage correct une fois la photo chargée).

## 4. Fautes et contenu
- **mentions-legales.html** — « exploitingée » corrigé en « exploitée ».
- **index.html** — « ergothérapeques » corrigé en « ergothérapeutes » (FAQ).
- **mentions-legales.html** — le « null » des crédits photo (fichier `images/douche-vitree-pierre-beige.jpg`) est remplacé par le titre réel de l'image rawpixel, « Shower tiled bathroom interior » (dérivé du nom de fichier source `frshower_tiled_bathroom_interior`).
- **index.html** — dans le JSON-LD, l'image passe de `images/hero-baignoire-brique.jpg` (relative) à `https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg` (absolue).

## 5. Logo de l'en-tête
- **css/style.css** — `.logo` n'est plus en `display: flex; flex-direction: column` : les nœuds texte et le `<span>` devenaient des éléments flex séparés, coupant « Atelier Roux — Salles de bain » en 3 lignes. Le logo est désormais en `display: block` avec `white-space: nowrap`, et le `<small>` est en ligne sur ordinateur (1 ligne) ; dans la media query `max-width: 900px`, le `<small>` passe en `display: block` (2 lignes maximum sur mobile : « Atelier Roux » puis « Salles de bain »).

## 6. Règle CSS orpheline
- **css/style.css** — la règle `.entete__cta { display: none; }` (media query `max-width: 900px`) ne correspond à aucun élément du site : elle a été supprimée. Le vrai bouton CTA mobile est `.nav__cta`, déjà géré par le menu burger.

## 7. Galerie mal classée (realisations.html)
- Photo `images/baignoire-brique-douche-vitree.jpg` (baignoire îlot, mur de briques, douche vitrée) : déplacée de « Douches » vers « Baignoires » (`data-categorie`, `data-cat` et libellé visible).
- Photo `images/detail-robinet.jpg` (gros plan d'un mitigeur chromé **sur une baignoire** blanche) : déplacée de « Meubles & vasques » vers « Baignoires » (idem).
- Répartition finale : Douches 2, Baignoires 7, Meubles & vasques 2, Petits espaces 1 (12 photos).

## Vérifications effectuées
- `node --check js/main.js` : syntaxe JS valide.
- Aucune occurrence restante de « entete__cta », « exploitingée » ou « ergothérapeques ».
- Les autres fonctionnalités (comparateur avant/après, FAQ, formulaire, filtres, animations, swipe de la visionneuse, piège de focus) sont inchangées.
