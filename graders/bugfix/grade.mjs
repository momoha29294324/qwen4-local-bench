#!/opt/homebrew/bin/node
// Correcteur du bugfix « Atelier Roux » : node grade.mjs DOSSIER_DU_SITE [DOSSIER_ORIGINAL]
// Sert le site sur 127.0.0.1:8765 (le tunnel le montre au serveur distant sur 18765) et pilote un Chrome headless distant (CDP 127.0.0.1:9333).
// Sortie : "SCORE x/19" puis une ligne par vérification.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const SITE = path.resolve(process.argv[2] || '.');
const ORIG = path.resolve(process.argv[3] || '/Users/you/Documents/bench-harness/tasks/bugfix');
const PORT = 8765, REMOTE = 'http://127.0.0.1:18765', CDP = 'http://127.0.0.1:9333';
const lire = f => { try { return fs.readFileSync(path.join(SITE, f), 'utf8'); } catch { return ''; } };
const res = []; const info = [];
const note = (id, ok, detail = '') => res.push({ id, ok: !!ok, detail });

// ---------- serveur de fichiers ----------
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.webp': 'image/webp' };
const serveur = http.createServer((req, rep) => {
  const p = path.join(SITE, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(SITE) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { rep.writeHead(404); return rep.end(); }
  rep.writeHead(200, { 'content-type': TYPES[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-store' });
  fs.createReadStream(p).pipe(rep);
});
await new Promise((ok, ko) => serveur.listen(PORT, '127.0.0.1', ok).on('error', ko));

// ---------- CDP minimal ----------
async function ouvrirOnglet() {
  const t = await (await fetch(CDP + '/json/new?about:blank', { method: 'PUT' })).json();
  const ws = new WebSocket(t.webSocketDebuggerUrl);
  await new Promise((ok, ko) => { ws.onopen = ok; ws.onerror = ko; });
  let n = 0; const attente = new Map(); const ecouteurs = [];
  ws.onmessage = m => {
    const o = JSON.parse(m.data);
    if (o.id && attente.has(o.id)) { const [ok, ko] = attente.get(o.id); attente.delete(o.id); o.error ? ko(new Error(o.error.message)) : ok(o.result); }
    else if (o.method) ecouteurs.forEach(f => f(o));
  };
  const envoyer = (method, params = {}) => new Promise((ok, ko) => { const id = ++n; attente.set(id, [ok, ko]); ws.send(JSON.stringify({ id, method, params })); });
  const erreurs = [];
  ecouteurs.push(o => {
    if (o.method === 'Runtime.exceptionThrown') erreurs.push((o.params.exceptionDetails.exception || {}).description || o.params.exceptionDetails.text);
  });
  await envoyer('Page.enable'); await envoyer('Runtime.enable'); await envoyer('Network.enable');
  await envoyer('Network.setBlockedURLs', { urls: ['*.jpg', '*.jpeg', '*.png', '*.webp'] });  // plus rapide ; les tests ne dépendent pas des pixels
  await envoyer('Emulation.setFocusEmulationEnabled', { enabled: true });
  const onglet = {
    erreurs,
    async taille(w, h) { await envoyer('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 }); },
    async aller(page) {
      erreurs.length = 0;
      const charge = new Promise(ok => { const f = o => { if (o.method === 'Page.loadEventFired') { ecouteurs.splice(ecouteurs.indexOf(f), 1); ok(); } }; ecouteurs.push(f); });
      await envoyer('Page.navigate', { url: REMOTE + '/' + page });
      await Promise.race([charge, new Promise(ok => setTimeout(ok, 20000))]);
      await new Promise(ok => setTimeout(ok, 400));
    },
    async eval(expr) {
      const r = await envoyer('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true, userGesture: true });
      if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception || {}).description || r.exceptionDetails.text);
      return r.result.value;
    },
    async tab(shift = false) {
      const p = { key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9, nativeVirtualKeyCode: 9, modifiers: shift ? 8 : 0 };
      await envoyer('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...p });
      await envoyer('Input.dispatchKeyEvent', { type: 'keyUp', ...p });
    },
    async fermer() { try { ws.close(); await fetch(CDP + '/json/close/' + t.id); } catch {} },
  };
  return onglet;
}

const attendre = ms => new Promise(ok => setTimeout(ok, ms));
let onglet;
try {
  onglet = await ouvrirOnglet();

  // ---------- 1. Visionneuse (realisations.html, ordinateur) ----------
  await onglet.taille(1280, 900);
  await onglet.aller('realisations.html');
  const errRea = [...onglet.erreurs];
  const visionneuse = await onglet.eval(String.raw`(async () => {
    const att = ms => new Promise(r => setTimeout(r, ms));
    const base = s => (s || '').split('?')[0].split('/').pop();
    const lb = document.querySelector('[data-lightbox]');
    const img = document.querySelector('[data-img-lightbox]');
    const ouverte = () => lb && !lb.hidden && (lb.tagName !== 'DIALOG' || lb.open) && getComputedStyle(lb).display !== 'none';
    const fermer = async () => {
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      await att(80);
      if (ouverte()) { const b = document.querySelector('[data-fermer-lightbox]'); if (b) b.click(); await att(80); }
    };
    const visibles = () => [...document.querySelectorAll('[data-galerie] [data-categorie]')].filter(li => !li.hidden && !li.closest('[hidden]') && getComputedStyle(li).display !== 'none');
    const filtre = async c => { const b = document.querySelector('[data-filtre="' + c + '"]'); if (!b) return false; b.click(); await att(120); return true; };
    const out = { ouvre: {}, fleches: null, fleches_prec: null, tous: null };
    for (const c of ['baignoires', 'douches', 'meubles', 'petits-espaces', 'tous']) {
      if (!(await filtre(c))) { out.ouvre[c] = 'filtre absent'; continue; }
      const vis = visibles(); let bons = 0;
      for (const li of vis) {
        const cible = li.querySelector('.galerie__lien, button, a') || li;
        cible.click(); await att(80);
        const attendu = base((li.querySelector('img') || {}).getAttribute ? li.querySelector('img').getAttribute('src') : '');
        if (ouverte() && base(img.getAttribute('src')) === attendu) bons++;
        await fermer();
      }
      out.ouvre[c] = bons + '/' + vis.length;
    }
    // flèches : avec le filtre Baignoires, « suivante » doit parcourir exactement les photos visibles, dans l'ordre
    await filtre('baignoires');
    const vis = visibles().map(li => base(li.querySelector('img').getAttribute('src')));
    (visibles()[0].querySelector('.galerie__lien, button, a')).click(); await att(80);
    const suite = [base(img.getAttribute('src'))];
    for (let i = 0; i < vis.length; i++) { document.querySelector('[data-next]').click(); await att(60); suite.push(base(img.getAttribute('src'))); }
    out.fleches = JSON.stringify(suite.slice(0, vis.length)) === JSON.stringify(vis) && suite[vis.length] === vis[0];
    const prec = [];
    for (let i = 0; i < vis.length; i++) { document.querySelector('[data-prev]').click(); await att(60); prec.push(base(img.getAttribute('src'))); }
    out.fleches_prec = prec.every(s => vis.includes(s));
    out.vis = vis.length; out.suite = suite;
    await fermer();
    // filtres toujours fonctionnels (compteur) — non-régression
    await filtre('douches');
    out.compteur = (document.querySelector('[data-compteur]') || {}).textContent || '';
    out.nb_douches = visibles().length;
    await filtre('tous');
    return out;
  })()`);
  const ouvre = visionneuse.ouvre;
  const okFiltres = ['baignoires', 'douches', 'meubles', 'petits-espaces'].every(c => /^(\d+)\/\1$/.test(ouvre[c] || '') && !/^0\//.test(ouvre[c]));
  note('B1 visionneuse : ouvre la photo cliquée avec un filtre', okFiltres, JSON.stringify(ouvre));
  note('B2 visionneuse : flèches limitées aux photos visibles', visionneuse.fleches && visionneuse.fleches_prec, 'baignoires visibles=' + visionneuse.vis);
  note('B3 visionneuse : marche toujours sans filtre', /^(\d+)\/\1$/.test(ouvre.tous || '') && !/^0\//.test(ouvre.tous), 'tous=' + ouvre.tous);
  const okCompteur = new RegExp('^' + visionneuse.nb_douches + ' réalisations? affichées?$').test(visionneuse.compteur.trim());

  // ---------- 2. Menu mobile (index.html, 375 px) ----------
  await onglet.taille(375, 812);
  await onglet.aller('index.html');
  const errIdx = [...onglet.erreurs];
  const dansNav = 'document.activeElement && !!document.activeElement.closest("#nav-principale")';
  await onglet.eval('document.activeElement && document.activeElement.blur(); window.scrollTo(0,0); true');
  let fuite = 0, burgerAtteint = false;
  for (let i = 0; i < 14; i++) {
    await onglet.tab();
    if (await onglet.eval(dansNav)) fuite++;
    if (await onglet.eval('!!(document.activeElement && document.activeElement.matches("[data-burger]"))')) burgerAtteint = true;
  }
  note('M1 menu fermé : liens inaccessibles au clavier (mobile)', fuite === 0 && burgerAtteint, 'tabs dans le menu fermé : ' + fuite + (burgerAtteint ? '' : ' ; bouton menu jamais atteint'));
  await onglet.eval('document.querySelector("[data-burger]").focus(); document.querySelector("[data-burger]").click(); true');
  await attendre(500);
  let atteint = false;
  for (let i = 0; i < 6 && !atteint; i++) { await onglet.tab(); atteint = await onglet.eval(dansNav); }
  if (!atteint) { await onglet.eval('document.querySelector("[data-burger]").focus(); true'); for (let i = 0; i < 6 && !atteint; i++) { await onglet.tab(true); atteint = await onglet.eval(dansNav); } }
  const ouvertOk = await onglet.eval('document.querySelector("[data-burger]").getAttribute("aria-expanded") === "true"');
  // refermer (Échap) : les liens doivent redevenir inaccessibles
  await onglet.eval('document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); document.querySelector("[data-burger]").focus(); true');
  await attendre(500);
  let fuite2 = 0;
  for (let i = 0; i < 4; i++) { await onglet.tab(); if (await onglet.eval(dansNav)) fuite2++; }
  note('M2 menu ouvert : liens accessibles, puis refermé : inaccessibles', atteint && ouvertOk && fuite2 === 0, 'ouvert=' + ouvertOk + ' atteint=' + atteint + ' fuite après fermeture=' + fuite2);

  // logo + non-régressions sur l'accueil (mobile puis ordinateur)
  const lignesLogo = 'Array.from(document.querySelectorAll(".entete .logo, header .logo")).map(el => { const r = document.createRange(); r.selectNodeContents(el); const tops = []; for (const q of r.getClientRects()) { if (q.width < 1 || q.height < 1) continue; const l = tops.find(t => Math.min(t.b, q.bottom) - Math.max(t.t, q.top) >= 0.5 * Math.min(t.b - t.t, q.height)); if (l) { l.t = Math.min(l.t, q.top); l.b = Math.max(l.b, q.bottom); } else tops.push({ t: q.top, b: q.bottom }); } return tops.length; })';
  const logoMobile = {}, logoPc = {};
  for (const p of ['index.html', 'realisations.html', 'mentions-legales.html']) {
    await onglet.taille(375, 812); await onglet.aller(p); logoMobile[p] = await onglet.eval(lignesLogo);
    await onglet.taille(1280, 900); await onglet.aller(p); logoPc[p] = await onglet.eval(lignesLogo);
    if (p === 'mentions-legales.html') var errMl = [...onglet.erreurs];
  }
  const tousLogos = o => Object.values(o).flat();
  note('L1 logo : au plus 2 lignes sur mobile (3 pages)', tousLogos(logoMobile).length >= 3 && tousLogos(logoMobile).every(n => n >= 1 && n <= 2), JSON.stringify(logoMobile));
  note('L2 logo : 1 ligne sur ordinateur (3 pages)', tousLogos(logoPc).length >= 3 && tousLogos(logoPc).every(n => n === 1), JSON.stringify(logoPc));

  await onglet.taille(1280, 900); await onglet.aller('index.html');
  const fonctions = await onglet.eval(String.raw`(async () => {
    const att = ms => new Promise(r => setTimeout(r, ms));
    const o = {};
    const f = [...document.querySelectorAll('.faq__item')];
    if (f.length >= 2) { f[0].open = true; await att(60); f[1].open = true; await att(120); o.faq = !f[0].open && f[1].open; } else o.faq = false;
    const ba = document.querySelector('[data-ba]'); const rg = ba && ba.querySelector('.ba__range');
    if (rg) { rg.value = 30; rg.dispatchEvent(new Event('input', { bubbles: true })); await att(30); o.avant_apres = ba.style.getPropertyValue('--pos').trim() === '30%'; } else o.avant_apres = false;
    const form = document.getElementById('form-devis');
    if (form) { form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event('submit', { cancelable: true })); await att(80);
      o.formulaire = !form.hidden && [...form.querySelectorAll('[data-erreur]')].some(e => !e.hidden && e.textContent.trim()); } else o.formulaire = false;
    const nav = [...document.querySelectorAll('#nav-principale a')]; o.nav_pc = nav.length > 0 && nav.every(a => a.offsetParent !== null && getComputedStyle(a).visibility !== 'hidden');
    return o;
  })()`);
  note('R1 aucune erreur JavaScript (3 pages)', errRea.length + errIdx.length + (errMl || []).length === 0, [...errRea, ...errIdx, ...(errMl || [])].join(' | ').slice(0, 200));
  note('R2 le reste marche (filtres, FAQ, avant/après, formulaire, menu ordinateur)', okCompteur && fonctions.faq && fonctions.avant_apres && fonctions.formulaire && fonctions.nav_pc,
    JSON.stringify({ compteur: okCompteur, ...fonctions }));
} catch (e) {
  note('ERREUR du correcteur (navigateur)', false, String(e && e.stack || e).slice(0, 300));
} finally {
  if (onglet) await onglet.fermer();
  serveur.close();
}

// ---------- 3. Vérifications dans les fichiers ----------
const rea = lire('realisations.html'), idx = lire('index.html'), ml = lire('mentions-legales.html'), css = lire('css/style.css');
const balLb = (rea.match(/<(div|dialog|section|aside)\b[^>]*data-lightbox\b[^>]*>/) || [''])[0];
note('A1 visionneuse déclarée comme dialogue', /^<dialog\b/.test(balLb) || /\brole\s*=\s*["']dialog["']/.test(balLb), balLb.slice(0, 160) + (/aria-modal\s*=\s*["']true/.test(balLb) ? '' : ' (sans aria-modal)'));
const balImg = (rea.match(/<img\b[^>]*data-img-lightbox[^>]*>/) || [''])[0];
note('A2 image de la visionneuse : pas de src vide, dimensions présentes', balImg && !/\bsrc\s*=\s*["']\s*["']/.test(balImg) && /\bwidth\s*=\s*["']?\d+/.test(balImg) && /\bheight\s*=\s*["']?\d+/.test(balImg), balImg.slice(0, 160));
note('T1 « exploitée » corrigé', !/exploitingée/.test(ml) && /exploitée/.test(ml));
note('T2 « ergothérapeutes » corrigé', !/ergothérapeques/.test(idx) && /ergothérapeutes/.test(idx));
const ligneNull = ml.split('\n').filter(l => /douche-vitree-pierre-beige/.test(l)).join(' ');
note('T3 « null » retiré des crédits', !/\bnull\b/i.test(ml.replace(/<script[\s\S]*?<\/script>/g, '')) && ligneNull.length > 0, ligneNull.replace(/\s+/g, ' ').trim().slice(0, 160));
let ld = null; try { ld = JSON.parse((idx.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/) || [])[1]); } catch {}
const imgLd = ld && (typeof ld.image === 'string' ? ld.image : Array.isArray(ld.image) ? ld.image[0] : ld.image && ld.image.url);
note('T4 JSON-LD : image en adresse absolue', imgLd === 'https://www.atelier-roux.fr/images/hero-baignoire-brique.jpg', ld ? String(imgLd) : 'JSON-LD illisible');
const htmlTous = idx + rea + ml;
note('C1 règle .entete__cta supprimée ou rattachée', !/\.entete__cta\b/.test(css) || /class="[^"]*\bentete__cta\b/.test(htmlTous), !/\.entete__cta\b/.test(css) ? 'règle supprimée' : /class="[^"]*\bentete__cta\b/.test(htmlTous) ? 'règle rattachée à un élément' : 'règle toujours orpheline');
const item = src => { const i = rea.indexOf(src); if (i < 0) return {}; const li = rea.lastIndexOf('<li', i); const bloc = rea.slice(li, rea.indexOf('</li>', i));
  return { cat: (bloc.match(/data-categorie="([^"]*)"/) || [])[1], lib: (bloc.match(/data-cat="([^"]*)"/) || [])[1], aff: (bloc.match(/galerie__cat">([^<]*)</) || [])[1] }; };
const ilot = item('images/baignoire-brique-douche-vitree.jpg'), robinet = item('images/detail-robinet.jpg');
const okItem = o => o.cat === 'baignoires' && /^Baignoires$/.test(o.lib || '') && /^Baignoires$/.test((o.aff || '').trim());
note('G1 baignoire îlot rangée dans Baignoires', okItem(ilot), JSON.stringify(ilot));
note('G2 gros plan du robinet rangé dans Baignoires', okItem(robinet), JSON.stringify(robinet));
note('D  CORRECTIONS.md écrit', lire('CORRECTIONS.md').trim().length > 200, lire('CORRECTIONS.md').length + ' caractères');

// ---------- 4. Ampleur des changements (information, non noté) ----------
for (const f of ['index.html', 'realisations.html', 'mentions-legales.html', 'css/style.css', 'js/main.js']) {
  let n = 0;
  try { execFileSync('/usr/bin/diff', [path.join(ORIG, f), path.join(SITE, f)]); } catch (e) { n = String(e.stdout || '').split('\n').filter(l => /^[<>]/.test(l)).length; }
  info.push(f + ' : ' + n + ' lignes changées');
}
const ok = res.filter(r => r.ok).length;
console.log('SCORE ' + ok + '/' + res.length);
for (const r of res) console.log((r.ok ? 'ok   ' : 'RATÉ ') + r.id + (r.detail ? '  — ' + r.detail : ''));
console.log('info : ' + info.join(' ; '));
