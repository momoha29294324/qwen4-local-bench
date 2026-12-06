# Corrections — Atelier Roux

Corrections demandées dans BUGFIX.md, une par problème.

## 1. Visionneuse : photo erronée quand un filtre est actif
- **Fichier :** `js/main.js`
- **Cause :** `ouvrirLightbox()` calculait la position de la photo cliquée dans la liste de *tous* les liens de la galerie, alors que les diapositives n'incluaient que les photos *visibles* — décalage dès qu'un filtre masquait des cartes.
- **Correctif :** chaque diapositive mémorise sa carte (`carte`), et la position est maintenant cherchée dans `diapositives` (photos visibles uniquement). La visionneuse ouvre donc toujours la photo cliquée, et les flèches/clavier parcourent uniquement les photos visibles.

## 2. Menu mobile : liens focusables alors que le menu est fermé
- **Fichier :** `css/style.css`
- **Correctif :** ajout de `visibility: hidden` sur `.nav` (fermée) et `visibility: visible` sur `.nav.nav--ouverte`, avec `visibility` incluse dans la transition. Un élément `visibility: hidden` sort du tabindex : ses liens ne peuvent plus recevoir le focus tant que le menu est fermé (la transition discrète de `visibility` préserve l'animation d'ouverture/fermeture).

## 3. Accessibilité de la visionneuse
- **Fichiers :** `realisations.html`, `js/main.js`
- **Correctifs :**
  - La visionneuse est déclarée comme boîte de dialogue : `role="dialog"`, `aria-modal="true"` et `aria-label="Visionneuse de photos"` sur le conteneur `[data-lightbox]`.
  - Attribut `src=""` supprimé de l'image (plus de source vide au chargement).
  - Dimensions ajoutées dynamiquement : `width`/`height` de la photo de la galerie sont copiés sur l'image de la visionneuse à l'ouverture (`afficher()`), et retirés à la fermeture.

## 4. Fautes et contenu
- **`mentions-legales.html`** : « exploitingée » → « exploitée ».
- **`index.html`** : « ergothérapeques » → « ergothérapeutes ».
- **`mentions-legales.html`** : le titre « null » du crédit photo `images/douche-vitree-pierre-beige.jpg` a été remplacé par « Shower tile bathroom interior », titre correspondant à la source d'origine (slug de l'URL source : `frshower_tile_bathroom_interior-image-…`).
- **`index.html`** : dans le JSON-LD, `"image"` est passé de `images/hero-baignoire-brique.jpg` (relatif) à `https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg` (absolu).

## 5. Logo coupé sur 3 lignes
- **Fichier :** `css/style.css`
- **Correctifs :**
  - `white-space: nowrap` sur `.logo` : le texte ne se découpe plus en plusieurs morceaux.
  - Nouvelle règle `@media (min-width: 901px)` : `.logo` passe en `flex-direction: row` (avec `align-items: baseline` et un léger interligne), donc le logo tient sur **1 ligne sur ordinateur** ; en dessous (mobile/tablette), il reste en colonne : « Atelier Roux » + « Salles de bain », soit **2 lignes maximum sur mobile**.

## 6. Règle CSS orpheline `.entete__cta`
- **Fichier :** `css/style.css`
- **Correctif :** la règle `.entete__cta { display: none; }` (dans le bloc `@media (max-width: 900px)`) a été **supprimée** : aucun élément du site ne porte cette classe (le bouton « Devis gratuit » de l'en-tête porte la classe `.nav__cta`, déjà gérée par les règles existantes).

## 7. Galerie mal classée (`realisations.html`)
- **Baignoire îlot / douche vitrée, mur de briques** (`baignoire-brique-douche-vitree.jpg`) : déplacée de « Douches » vers **« Baignoires »** (`data-categorie`, `data-cat` et libellé `.galerie__cat`).
- **Gros plan du robinet** (`detail-robinet.jpg`, mitigeur chromé sur baignoire blanche) : déplacé de « Meubles & vasques » vers **« Baignoires »** (même raison : la photo montre une baignoire, pas un meuble vasque).

## Vérifications
- `node --check js/main.js` : syntaxe OK.
- Aucune autre modification : design, textes (hors fautes corrigées), structure et fonctionnalités existantes (comparateur avant/après, FAQ, formulaire de devis, filtres, animations, piège de focus et swipe de la visionneuse) sont inchangés.
