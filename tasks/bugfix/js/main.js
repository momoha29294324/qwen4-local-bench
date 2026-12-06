/* ==========================================================================
   Atelier Roux — Salles de bain
   Script unique : navigation, animations au scroll, comparateur avant/après,
   galerie + visionneuse, FAQ, formulaire de devis.
   Aucune dépendance externe.
   ========================================================================== */

(function () {
  'use strict';

  var motionReduite = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Année du pied de page ---------- */

  document.querySelectorAll('[data-annee]').forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });

  /* ---------- En-tête : ombre au défilement ---------- */

  var entete = document.querySelector('[data-entete]');

  function majEntete() {
    if (!entete) return;
    entete.classList.toggle('est-colle', window.scrollY > 8);
  }

  if (entete) {
    majEntete();
    window.addEventListener('scroll', majEntete, { passive: true });
  }

  /* ---------- Menu burger (mobile) ---------- */

  var burger = document.querySelector('[data-burger]');
  var nav = document.getElementById('nav-principale');

  function fermerMenu() {
    if (!burger || !nav) return;
    nav.classList.remove('nav--ouverte');
    burger.setAttribute('aria-expanded', 'false');
  }

  if (burger && nav) {
    burger.addEventListener('click', function () {
      var ouvert = nav.classList.toggle('nav--ouverte');
      burger.setAttribute('aria-expanded', String(ouvert));
      var etiquette = burger.querySelector('.sr-only');
      if (etiquette) etiquette.textContent = ouvert ? 'Fermer le menu' : 'Ouvrir le menu';
    });

    nav.addEventListener('click', function (e) {
      if (e.target.closest('a')) fermerMenu();
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') fermerMenu();
    });
  }

  /* ---------- Apparition au scroll ---------- */

  var ciblesReveal = document.querySelectorAll('[data-reveal]');

  if (motionReduite || !('IntersectionObserver' in window)) {
    ciblesReveal.forEach(function (c) { c.classList.add('est-visible'); });
  } else {
    var observateur = new IntersectionObserver(function (entrees) {
      entrees.forEach(function (entree) {
        if (entree.isIntersecting) {
          entree.target.classList.add('est-visible');
          observateur.unobserve(entree.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });

    ciblesReveal.forEach(function (c) { observateur.observe(c); });
  }

  /* ---------- Comparateur avant / après ---------- */

  document.querySelectorAll('[data-ba]').forEach(function (ba) {
    var range = ba.querySelector('.ba__range');
    if (!range) return;

    function majPosition() {
      ba.style.setProperty('--pos', range.value + '%');
    }

    range.addEventListener('input', majPosition);
    majPosition();
  });

  /* ---------- FAQ : un seul élément ouvert à la fois ---------- */

  var itemsFaq = document.querySelectorAll('.faq__item');

  itemsFaq.forEach(function (item) {
    item.addEventListener('toggle', function () {
      if (item.open) {
        itemsFaq.forEach(function (autre) {
          if (autre !== item) autre.open = false;
        });
      }
    });
  });

  /* ---------- Galerie : filtres ---------- */

  var galerie = document.querySelector('[data-galerie]');

  if (galerie) {
    var boutonsFiltre = document.querySelectorAll('[data-filtre]');
    var cartes = galerie.querySelectorAll('[data-categorie]');
    var compteur = document.querySelector('[data-compteur]');

    function appliquerFiltre(categorie) {
      var visibles = 0;

      cartes.forEach(function (carte) {
        var visible = categorie === 'tous' || carte.getAttribute('data-categorie') === categorie;
        carte.hidden = !visible;
        if (visible) visibles += 1;
      });

      if (compteur) {
        compteur.textContent = visibles === 1
          ? '1 réalisation affichée'
          : visibles + ' réalisations affichées';
      }

      var vide = document.querySelector('[data-vide]');
      if (vide) vide.hidden = visibles !== 0;
    }

    boutonsFiltre.forEach(function (bouton) {
      bouton.addEventListener('click', function () {
        boutonsFiltre.forEach(function (b) {
          var actif = b === bouton;
          b.classList.toggle('est-actif', actif);
          b.setAttribute('aria-pressed', String(actif));
        });
        appliquerFiltre(bouton.getAttribute('data-filtre'));
      });
    });
  }

  /* ---------- Galerie : visionneuse plein écran ---------- */

  var lightbox = document.querySelector('[data-lightbox]');

  if (lightbox && galerie) {
    var imgLightbox = lightbox.querySelector('[data-img-lightbox]');
    var legendeLightbox = lightbox.querySelector('[data-legende-lightbox]');
    var compteurLightbox = lightbox.querySelector('[data-compteur-lightbox]');
    var boutonFermer = lightbox.querySelector('[data-fermer-lightbox]');
    var boutonPrev = lightbox.querySelector('[data-prev]');
    var boutonNext = lightbox.querySelector('[data-next]');

    var diapositives = [];
    var indexCourant = 0;
    var dernierDeclencheur = null;

    function collecterDiapositives() {
      diapositives = [];
      galerie.querySelectorAll('[data-categorie]').forEach(function (carte) {
        if (carte.hidden) return;
        var lien = carte.querySelector('.galerie__lien');
        var img = carte.querySelector('img');
        if (!lien || !img) return;
        diapositives.push({
          src: img.getAttribute('src'),
          alt: img.getAttribute('alt'),
          legende: lien.getAttribute('data-cat') + ' — ' + lien.getAttribute('data-titre')
        });
      });
    }

    function afficher(index) {
      indexCourant = (index + diapositives.length) % diapositives.length;
      var diapo = diapositives[indexCourant];
      imgLightbox.setAttribute('src', diapo.src);
      imgLightbox.setAttribute('alt', diapo.alt);
      legendeLightbox.textContent = diapo.legende;
      compteurLightbox.textContent = (indexCourant + 1) + ' / ' + diapositives.length;
    }

    function ouvrirLightbox(carte) {
      collecterDiapositives();
      var liens = Array.prototype.slice.call(galerie.querySelectorAll('.galerie__lien'));
      var bouton = carte.querySelector('.galerie__lien');
      var position = liens.indexOf(bouton);
      if (position === -1) return;

      dernierDeclencheur = bouton;
      lightbox.hidden = false;
      document.body.style.overflow = 'hidden';
      afficher(position);
      boutonFermer.focus();
    }

    function fermerLightbox() {
      lightbox.hidden = true;
      document.body.style.overflow = '';
      imgLightbox.removeAttribute('src');
      if (dernierDeclencheur) dernierDeclencheur.focus();
    }

    galerie.addEventListener('click', function (e) {
      var bouton = e.target.closest('.galerie__lien');
      if (!bouton) return;
      ouvrirLightbox(bouton.closest('[data-categorie]'));
    });

    boutonFermer.addEventListener('click', fermerLightbox);
    boutonPrev.addEventListener('click', function () { afficher(indexCourant - 1); });
    boutonNext.addEventListener('click', function () { afficher(indexCourant + 1); });

    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox) fermerLightbox();
    });

    document.addEventListener('keydown', function (e) {
      if (lightbox.hidden) return;

      if (e.key === 'Escape') {
        fermerLightbox();
      } else if (e.key === 'ArrowLeft') {
        afficher(indexCourant - 1);
      } else if (e.key === 'ArrowRight') {
        afficher(indexCourant + 1);
      } else if (e.key === 'Tab') {
        /* Piège le focus dans la visionneuse */
        var focusables = lightbox.querySelectorAll('button');
        var premier = focusables[0];
        var dernier = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === premier) {
          e.preventDefault();
          dernier.focus();
        } else if (!e.shiftKey && document.activeElement === dernier) {
          e.preventDefault();
          premier.focus();
        }
      }
    });

    /* Balayage tactile (swipe) sur mobile */
    var pointDepartX = null;

    lightbox.addEventListener('touchstart', function (e) {
      if (e.touches.length === 1) pointDepartX = e.touches[0].clientX;
    }, { passive: true });

    lightbox.addEventListener('touchend', function (e) {
      if (pointDepartX === null) return;
      var delta = e.changedTouches[0].clientX - pointDepartX;
      pointDepartX = null;
      if (Math.abs(delta) > 48) {
        afficher(indexCourant + (delta < 0 ? 1 : -1));
      }
    }, { passive: true });
  }

  /* ---------- Formulaire de devis ---------- */

  var formulaire = document.getElementById('form-devis');

  if (formulaire) {
    var regexTel = /^(?:\+33[\s.]?|0)[1-9](?:[\s.\-]?\d{2}){4}$/;
    var regexEmail = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

    function erreurPour(id, message) {
      var champ = document.getElementById(id);
      var bloc = formulaire.querySelector('[data-erreur="' + id + '"]');
      if (!champ || !bloc) return;
      bloc.textContent = message;
      bloc.hidden = false;
      if (!bloc.id) bloc.id = 'erreur-' + id;
      champ.setAttribute('aria-invalid', 'true');
      champ.setAttribute('aria-describedby', bloc.id);
    }

    function effacerErreur(id) {
      var champ = document.getElementById(id);
      var bloc = formulaire.querySelector('[data-erreur="' + id + '"]');
      if (!champ || !bloc) return;
      bloc.hidden = true;
      bloc.textContent = '';
      champ.removeAttribute('aria-invalid');
      champ.removeAttribute('aria-describedby');
    }

    formulaire.addEventListener('submit', function (e) {
      e.preventDefault();

      var premierInvalide = null;

      function invalide(id, message) {
        erreurPour(id, message);
        if (!premierInvalide) premierInvalide = document.getElementById(id);
      }

      ['f-type', 'f-nom', 'f-tel', 'f-email', 'f-surface', 'f-consentement'].forEach(effacerErreur);

      var type = document.getElementById('f-type');
      if (!type.value) invalide('f-type', 'Merci de choisir un type de travaux.');

      var nom = document.getElementById('f-nom');
      if (nom.value.trim().length < 2) invalide('f-nom', 'Merci d\u2019indiquer votre nom et prénom.');

      var tel = document.getElementById('f-tel');
      if (!tel.value.trim()) {
        invalide('f-tel', 'Merci d\u2019indiquer votre numéro de téléphone.');
      } else if (!regexTel.test(tel.value.trim())) {
        invalide('f-tel', 'Ce numéro ne semble pas valide (ex. : 06 12 34 56 78).');
      }

      var email = document.getElementById('f-email');
      if (!email.value.trim()) {
        invalide('f-email', 'Merci d\u2019indiquer votre adresse email.');
      } else if (!regexEmail.test(email.value.trim())) {
        invalide('f-email', 'Cette adresse email ne semble pas valide.');
      }

      var surface = document.getElementById('f-surface');
      if (surface.value.trim() !== '') {
        var valeur = Number(surface.value);
        if (!Number.isFinite(valeur) || valeur < 1 || valeur > 100) {
          invalide('f-surface', 'Indiquez une surface entre 1 et 100 m² (ou laissez le champ vide).');
        }
      }

      var consentement = document.getElementById('f-consentement');
      if (!consentement.checked) {
        invalide('f-consentement', 'Merci d\u2019accepter d\u2019être recontacté pour pouvoir traiter votre demande.');
      }

      if (premierInvalide) {
        premierInvalide.focus();
        return;
      }

      /* Pas d'envoi réel : on affiche simplement la confirmation. */
      formulaire.hidden = true;
      var succes = document.querySelector('.devis-succes');
      if (succes) {
        succes.hidden = false;
        succes.focus();
        succes.scrollIntoView({ behavior: motionReduite ? 'auto' : 'smooth', block: 'center' });
      }
    });

    /* Effacer l'erreur dès que le champ est repris */
    formulaire.addEventListener('input', function (e) {
      effacerErreur(e.target.id);
    });

    formulaire.addEventListener('change', function (e) {
      effacerErreur(e.target.id);
    });
  }
})();