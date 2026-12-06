# CORRECTIONS.md

Corrections apportées au site Atelier Roux, conformément à BUGFIX.md.

## 1. Visionneuse : photo cliquée toujours ouverte (filtres)

**Fichier :** `js/main.js`

- `collecterDiapositives()` mémorise désormais la carte d'origine de chaque photo (`carte`) ainsi que ses dimensions.
- `ouvrirLightbox()` ne calcule plus la position dans la liste de **tous** les liens de la galerie (qui inclut les photos masquées par un filtre), mais dans la liste des photos **visibles** uniquement. La photo cliquée s'ouvre donc toujours, filtre actif ou non, et les flèches (boutons, touches gauche/droite, swipe) parcourent uniquement les photos visibles.

## 2. Menu mobile fermé non focusable

**Fichier :** `css/style.css`

- Dans la media query `max-width: 900px`, le menu fermé (`.nav`) reçoit `visibility: hidden` (et la transition `visibility` pour l'ouverture/fermeture), tandis que `.nav--ouverte` reçoit `visibility: visible`. Un élément `visibility: hidden` est retiré du ordre de tabulation : les liens du menu fermé ne sont plus accessibles à la touche Tab.

## 3. Accessibilité de la visionneuse

**Fichier :** `realisations.html`

- La visionneuse est déclarée comme boîte de dialogue : `role="dialog"`, `aria-modal="true"` et `aria-label="Visionneuse de photos"`.
- L'attribut `src=""` (source vide invalide) a été supprimé de l'image de la visionneuse.

**Fichier :** `js/main.js`

- Les dimensions (`width`/`height`) de chaque photo de la galerie sont maintenant reportées sur l'image de la visionneuse à l'ouverture (et retirées à la fermeture), afin qu'elle ait des dimensions dès qu'elle affiche une photo.

## 4. Fautes et contenu

- **`mentions-legales.html`** : « exploitingée » corrigé en « exploitée ».
- **`index.html`** : « ergothérapeques » corrigé en « ergothérapeutes » (réponse FAQ).
- **`mentions-legales.html`** : le mot « null » dans le crédit de `images/douche-vitree-pierre-beige.jpg` a été supprimé (la ligne ne mentionne plus de titre d'œuvre inventé).
- **`index.html`** : dans le JSON-LD, `"image"` passe de `images/hero-baignoire-brique.jpg` (relatif) à `https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg` (absolu).

## 5. Logo en-tête

**Fichier :** `css/style.css`

- `.logo` passait de `flex-direction: column` à un flux en ligne (`align-items: baseline; flex-wrap: wrap`) : « Atelier Roux » et « Salles de bain » tiennent sur une seule ligne sur ordinateur et se replient au plus sur deux lignes sur mobile, au lieu de se découper sur trois lignes.

## 6. Règle CSS orpheline

**Fichier :** `css/style.css`

- La règle `.entete__cta` (dans `@media (max-width: 900px)`) ne correspond à aucun élément du site : elle a été supprimée.

## 7. Galerie mal classée

**Fichier :** `realisations.html`

- « Baignoire îlot et douche vitrée, mur de briques » (`baignoire-brique-douche-vitree.jpg`) : déplacée de « Douches » vers « Baignoires » (`data-categorie`, `data-cat` et libellé visible).
- « Détail robinetterie chromée » (`detail-robinet.jpg`, gros plan d'un mitigeur sur une baignoire) : déplacée de « Meubles & vasques » vers « Baignoires » (`data-categorie`, `data-cat` et libellé visible).

## Vérifications

- `node --check js/main.js` : syntaxe JavaScript valide.
- JSON-LD de `index.html` : toujours un JSON valide, image en URL absolue.
- Compteurs de la galerie : 12 réalisations au total (2 Douches, 7 Baignoires, 2 Meubles & vasques, 1 Petits espaces).
- Aucune autre modification : design, textes (hors fautes corrigées) et structure inchangés ; comparateur avant/après, FAQ, formulaire, filtres et animations non touchés.
