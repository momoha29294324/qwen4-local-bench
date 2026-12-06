# Corrections — relecture du site Atelier Roux

## 1. Visionneuse : photo cliquée ≠ photo ouverte (bug filtre)
- **js/main.js** — `ouvrirLightbox()` cherchait la position du clic dans la liste de *tous* les liens de la galerie, alors que `afficher()` parcourt les seules photos visibles (`diapositives`, filtrées). Avec un filtre actif, les index ne correspondaient plus et une autre photo s'ouvrait. La position est désormais cherchée par correspondance `src` de l'image cliquée dans `diapositives` (avec repli sur la légende), donc toujours la photo cliquée s'ouvre, filtre actif ou non, et les flèches ne parcourent que les photos visibles.

## 2. Menu mobile : liens accessibles au Tab alors que le menu est fermé
- **css/style.css** — dans le media query `max-width: 900px`, `.nav` (fermée) reçoit `visibility: hidden` et `.nav.nav--ouverte` reçoit `visibility: visible`. La fermeture reste animée (opacité/translation conservées) et un menu fermé n'est plus recevable au focus clavier.

## 3. Accessibilité de la visionneuse
- **realisations.html** — la visionneuse est déclarée comme boîte de dialogue : `role="dialog"`, `aria-modal="true"`, `aria-label="Visionneuse de photos"`.
- **realisations.html** — l'image de la visionneuse n'a plus d'attribut `src=""` vide au chargement de la page ; des dimensions (`width="2000" height="1330"`) sont fournies pour éviter tout décalage de mise en page.

## 4. Fautes et contenu
- **mentions-legales.html** — « exploitingée » corrigé en « exploitée ».
- **index.html** — « ergothérapeques » corrigé en « ergothérapeutes » (réponse FAQ).
- **mentions-legales.html** — le mot « null » dans les crédits photo (entrée `douche-vitree-pierre-beige.jpg`) remplacé par le titre réel de l'image Openverse : « Free shower tile bathroom interior image ».
- **index.html** — dans le JSON-LD, `"image"` passe de l'adresse relative `images/hero-baignoire-brique.jpg` à l'adresse absolue `https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg`.

## 5. Logo coupé sur 3 lignes dans l'en-tête
- **css/style.css** — `.logo` reçoit `flex-shrink: 0` et `white-space: nowrap`. Le logo ne se comprime plus dans la barre flex de l'en-tête : « Atelier Roux » tient sur une seule ligne (ordinateur comme mobile) et « Salles de bain » sur la seconde, soit 2 lignes au maximum au lieu de 3.

## 6. Règle CSS orpheline `.entete__cta`
- **css/style.css** — la règle `.entete__cta` (dans le media query `max-width: 900px`) ne correspond à aucun élément du HTML : elle est supprimée.

## 7. Galerie mal classée (realisations.html)
- **realisations.html** — la photo « Baignoire îlot et douche vitrée, mur de briques » (`baignoire-brique-douche-vitree.jpg`) passe de la catégorie « Douches » à « Baignoires » (`data-categorie`, libellé `data-cat` et badge visible).
- **realisations.html** — le gros plan « Détail robinetterie chromée » (`detail-robinet.jpg`) passe de « Meubles & vasques » à « Petits espaces » (mêmes trois attributs corrigés).

## Vérifications
- `node --check js/main.js` : syntaxe OK.
- Toutes les autres fonctionnalités (comparateur avant/après, FAQ, formulaire, filtres, animations, swipe tactile, piège de focus, Échap) sont inchangées.
