# Corrections apportées

## 1. Visionneuse : photo cliquée != photo ouverte (avec filtre actif)
- **Fichier : `js/main.js`**
- `ouvrirLightbox()` calculait la position de la photo dans la liste de **tous** les liens de la galerie (`galerie.querySelectorAll('.galerie__lien')`), y compris les cartes masquées par le filtre, alors que `collecterDiapositives()` ne retenait que les cartes visibles → décalage d'index.
- Correction : chaque diapositive mémorise sa carte (`carte`), et la position de la photo cliquée est cherchée dans `diapositives` (uniquement les photos visibles). La visionneuse ouvre donc toujours la photo cliquée, et les flèches/clavier ne parcourent que les photos visibles.

## 2. Menu mobile : liens focusables alors que le menu est fermé
- **Fichier : `css/style.css`** (règles `.nav` / `.nav--ouverte` dans `@media (max-width: 900px)`)
- Le menu fermé n'était masqué que par `opacity: 0` + `pointer-events: none`, donc restait dans le sens de tabulation.
- Ajout de `visibility: hidden` sur `.nav` (fermé) et `visibility: visible` sur `.nav.nav--ouverte`, avec `visibility` ajoutée à la transition pour conserver l'animation d'ouverture/fermeture. Un menu fermé ne peut plus recevoir le focus au clavier.

## 3. Accessibilité de la visionneuse
- **Fichier : `realisations.html`**
- Ajout de `role="dialog"`, `aria-modal="true"` et `aria-label="Visionneuse de photos"` sur le conteneur `[data-lightbox]` : elle est désormais déclarée comme une fenêtre de dialogue pour les lecteurs d'écran.
- L'image `[data-img-lightbox]` avait `src=""` et aucune dimension : suppression du `src` vide et ajout d'attributs `width="2000" height="1330"` au chargement de la page.
- **Fichier : `js/main.js`** : à l'ouverture, les dimensions `width`/`height` de l'image de la galerie cliquée sont reportées sur l'image de la visionneuse (meilleur rendu, pas de décalage).

## 4. Fautes et contenu
- **`mentions-legales.html`** : « Entreprise individuelle exploit~~ing~~ée » → « exploitée ».
- **`index.html`** (FAQ) : « ergothérapeque~~s~~ » → « ergothérapeutes ».
- **`mentions-legales.html`** (crédits photos) : le titre « null » de `images/douche-vitree-pierre-beige.jpg` a été remplacé par « Shower tile bathroom interior » (titre déduit de l'URL source rawpixel `frshower_tile_bathroom_interior-image-…`).
- **`index.html`** (JSON-LD) : `"image": "images/hero-baignoire-brique.jpg"` → `"image": "https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg"` (URL absolue).

## 5. Logo coupé sur 3 lignes
- **Fichier : `css/style.css`**
- `.logo` était en `display: flex; flex-direction: column` : le texte « Atelier », le `<span>Roux</span>` et le `<small>` formaient trois éléments flex → trois lignes.
- Correction : `.logo` passe en `display: block` (« Atelier Roux » tient sur une ligne) et `.logo small` devient `inline-block` avec une marge à gauche → **1 ligne sur ordinateur**. Dans `@media (max-width: 900px)`, `.logo small` repasse en `display: block` (margin-left: 0) → **2 lignes sur mobile** (« Atelier Roux » puis « Salles de bain »).

## 6. Règle CSS orpheline `.entete__cta`
- **Fichier : `css/style.css`**
- La règle `.entete__cta { display: none; }` (dans `@media (max-width: 900px)`) ne ciblait aucun élément du site (le bouton CTA de navigation porte la classe `.nav__cta`). La règle a été **supprimée** ; le CTA reste bien masqué quand le menu est fermé grâce à la règle `.nav` (point 2).

## 7. Galerie mal classée (`realisations.html`)
- `images/baignoire-brique-douche-vitree.jpg` (baignoire îlot, mur de briques) : `data-categorie="douches"` → `data-categorie="baignoires"` (et libellés `data-cat` / `.galerie__cat` « Douches » → « Baignoires »).
- `images/detail-robinet.jpg` (gros plan du mitigeur sur une baignoire blanche) : `data-categorie="meubles"` → `data-categorie="baignoires"` (libellés « Meubles & vasques » → « Baignoires »).
- Répartition finale : Douches 2, Baignoires 7, Meubles & vasques 2, Petits espaces 1 (12 au total, le compteur reste exact).

## Vérifications
- `node --check js/main.js` : syntaxe JS valide.
- Aucune autre modification : design, textes (hors fautes corrigées), structure, comparateur avant/après, FAQ, formulaire, filtres et animations inchangés.
