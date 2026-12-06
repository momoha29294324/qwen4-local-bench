# Corrections apportées

## 1. Visionneuse : photo cliquée avec un filtre actif
**Fichier :** `js/main.js`
- `ouvrirLightbox()` cherchait la position du clic dans la liste de **tous** les liens de la galerie (`.galerie__lien`), alors que la liste de diapositives (`diapositives`) ne contient que les photos **visibles**. Avec un filtre actif, les index ne correspondaient plus et une autre photo s'ouvrait.
- Correction : chaque diapositive mémorise sa carte (`carte: carte`) et `ouvrirLightbox()` recherche la position par identité de carte dans les seules photos visibles. Les flèches et le clavier parcouraient déjà `diapositives` (photos visibles uniquement) : le défilement reste donc limité aux photos affichées.

## 2. Menu mobile fermé : liens encore accessibles au Tab
**Fichier :** `css/style.css` (règle `.nav` dans `@media (max-width: 900px)`)
- Le menu fermé était masqué par `opacity: 0` + `pointer-events: none`, mais restait focusable au clavier.
- Ajout de `visibility: hidden` sur `.nav` fermée et `visibility: visible` sur `.nav--ouverte`, avec `visibility` dans la `transition` (le menu reste visible pendant l'animation d'ouverture/fermeture). Un élément `visibility: hidden` ne peut pas recevoir le focus.

## 3. Accessibilité de la visionneuse
**Fichiers :** `realisations.html`, `js/main.js`
- La visionneuse est maintenant déclarée comme boîte de dialogue : `role="dialog"`, `aria-modal="true"`, `aria-label="Visionneuse de photos"`.
- L'image `<img data-img-lightbox>` n'a plus de `src=""` vide (attribut supprimé) et possède des dimensions par défaut (`width="2000" height="1334"`). À l'ouverture, `afficher()` recopie en plus les attributs `width`/`height` de la photo affichée, pour des dimensions exactes dès l'affichage.

## 4. Fautes et contenu
- `mentions-legales.html` : « exploitingée » → « **exploitée** » (rubrique Éditeur du site).
- `index.html` : « ergothérapeques » → « **ergothérapeutes** » (réponse FAQ accessibilité PMR).
- `mentions-legales.html` : le titre de photo affiché « null » pour `images/douche-vitree-pierre-beige.jpg` a été remplacé par « **Shower tile bathroom interior** », titre déduit du slug de la source rawpixel (le champ Openverse d'origine était vide).
- `index.html` : dans le JSON-LD, `"image"` est passé de `"images/hero-baignoire-brique.jpg"` (relatif) à `"https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg"` (absolu).

## 5. Logo coupé sur 3 lignes
**Fichier :** `css/style.css` (règle `.logo`)
- `.logo` était en `display: flex; flex-direction: column` : le texte « Atelier », le `<span>Roux</span>` et le `<small>` devenaient trois éléments flex, donc trois lignes.
- Passage en `display: block` : « Atelier Roux » et « Salles de bain » s'enchaînent en flux normal — 1 ligne sur ordinateur, 2 lignes au maximum sur mobile quand l'espace manque.

## 6. Règle CSS orpheline `.entete__cta`
**Fichier :** `css/style.css`
- La règle `.entete__cta { display: none; }` (dans `@media (max-width: 900px)`) ne ciblait aucun élément : aucune classe `entete__cta` n'existe dans le HTML. La règle a été **supprimée** (le CTA du menu mobile, `.nav__cta`, est déjà géré par sa propre règle et reste visible dans le menu déroulant).

## 7. Galerie mal classée
**Fichier :** `realisations.html`
- `images/baignoire-brique-douche-vitree.jpg` (baignoire îlot) : déplacée de `data-categorie="douches"` vers `data-categorie="baignoires"` ; `data-cat` et le libellé affiché passés de « Douches » à « Baignoires ».
- `images/detail-robinet.jpg` (gros plan du robinet sur baignoire blanche) : déplacée de `data-categorie="meubles"` vers `data-categorie="baignoires"` ; `data-cat` et le libellé affiché passés de « Meubles & vasques » à « Baignoires ».
- Répartition finale : Douches 2, Baignoires 7, Meubles & vasques 2, Petits espaces 1 (12 photos, inchangées).
