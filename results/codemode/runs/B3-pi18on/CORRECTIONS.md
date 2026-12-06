# CORRECTIONS — Atelier Roux

Corrections demandées dans BUGFIX.md, appliquées le 2025-12-05.

## 1. Visionneuse : photo cliquée ≠ photo ouverte (avec filtre actif)

- **js/main.js** : `ouvrirLightbox()` cherchait la position du clic dans la liste de **tous** les liens de la galerie, alors que les diapositives affichées sont celles **visibles** après filtrage — d'où le décalage. La fonction recherche désormais l'index de la photo cliquée (comparaison `src`) dans la liste `diapositives` déjà filtrée par `collecterDiapositives()`. La photo cliquée s'ouvre toujours, et les flèches/clavier parcourent uniquement les photos visibles.

## 2. Menu mobile : liens focusables alors que le menu est fermé

- **css/style.css** : dans le media query `max-width: 900px`, le menu fermé passe de `opacity: 0; pointer-events: none` (mais encore affiché et focusable) à `display: none` ; `.nav--ouverte` repasse en `display: flex`. Les liens d'un menu fermé ne peuvent plus recevoir le focus au clavier.
- **js/main.js** : ajout de `majInertNav()` — au chargement et à chaque fermeture, le menu fermé reçoit `inert` + `hidden` (double sécurité, y compris pour les navigateurs sans support de `inert`) ; ils sont retirés à l'ouverture.

## 3. Accessibilité de la visionneuse

- **realisations.html** : la visionneuse est déclarée comme dialogue : `role="dialog"`, `aria-modal="true"`, `aria-label="Visionneuse de photos"`.
- **realisations.html** : l'image de la visionneuse n'a plus `src=""` (attribut supprimé) et possède des dimensions par défaut (`width="1334" height="1330"`), cohérentes avec le gabarit des photos de la galerie.

## 4. Fautes et contenu

- **mentions-legales.html** : « exploitingée » → « exploitée ».
- **index.html** : « ergothérapeques » → « ergothérapeutes » (FAQ, réponse sur l'adaptation seniors).
- **mentions-legales.html** : le titre « null » du crédit de `images/douche-vitree-pierre-beige.jpg` est remplacé par « Free shower tile bathroom interior » (titre d'origine de la photo, d'après le lien source rawpixel).
- **index.html** : dans le JSON-LD, `"image"` passe de `images/hero-baignoire-brique.jpg` (relatif) à `https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg` (absolu).

## 5. Logo : « Atelier Roux — Salles de bain » sur 3 lignes

- **css/style.css** : `.logo` reçoit `white-space: nowrap` (la règle de base s'applique à toutes les largeurs). Le logo est une colonne de 2 lignes (marque + « Salles de bain ») ; avec `nowrap`, « Atelier Roux » ne peut plus se casser en deux lignes : 2 lignes maximum sur mobile, 1 ligne par élément sur ordinateur.

## 6. Règle CSS orpheline `.entete__cta`

- **css/style.css** : la règle `.entete__cta { display: none; }` (media query 900px) supprimée — aucun élément de la page ne porte cette classe ; le vrai bouton « Devis gratuit » est `.nav__cta`, qui est déjà géré dans le menu mobile.

## 7. Galerie mal classée

- **realisations.html** :
  - `baignoire-brique-douche-vitree.jpg` (baignoire îlot) : déplacée de « Douches » vers « Baignoires » (`data-categorie`, `data-cat` et libellé `.galerie__cat`).
  - `detail-robinet.jpg` (gros plan du robinet sur baignoire blanche) : déplacée de « Meubles & vasques » vers « Baignoires » (même attributs).

## Vérifications effectuées

- `node --check js/main.js` : syntaxe OK.
- JSON-LD de index.html : valide (parsé avec Python).
- Les fonctionnalités existantes (comparateur avant/après, FAQ, formulaire, filtres, animations, swipe de la visionneuse, piège de focus) n'ont pas été modifiées.
