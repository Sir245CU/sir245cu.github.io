// Ramometro · area riservata al gestore: accessi, rese di riferimento (6.45.0), codici d'invito e statistiche anonime
import { initializeApp } from 'firebase/app';
import { getAuth, GoogleAuthProvider, signInWithPopup, signInWithRedirect, getRedirectResult, onAuthStateChanged, signOut } from 'firebase/auth';
import { getFirestore, collection, doc, getDoc, getDocs, setDoc, updateDoc, deleteDoc, deleteField, Timestamp } from 'firebase/firestore/lite';

const app = initializeApp(window.__RM_FB);
const auth = getAuth(app);
const db = getFirestore(app);
getRedirectResult(auth).catch(() => {});
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const SITE = 'https://sir245cu.github.io';
const AB = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';

function msg(t, bad) { const m = $('msg'); m.textContent = t || ''; m.className = 'msg' + (bad ? ' bad' : ''); }
function fdate(ms) { return ms ? new Date(ms).toLocaleDateString('it-IT') : '—'; }
function randCode() { const a = new Uint32Array(8); crypto.getRandomValues(a); let s = ''; for (let i = 0; i < 8; i++) s += AB[a[i] % AB.length]; return s.slice(0, 4) + '-' + s.slice(4); }

$('in').onclick = async () => {
  const p = new GoogleAuthProvider();
  try { await signInWithPopup(auth, p); } catch (e) { if (/popup/.test(e.code || '')) return signInWithRedirect(auth, p); msg('Accesso non riuscito: ' + (e.code || e.message), true); }
};
$('out').onclick = () => signOut(auth);

onAuthStateChanged(auth, async u => {
  $('who').textContent = u ? u.email : '';
  $('in').hidden = !!u; $('out').hidden = !u;
  $('app').hidden = true; owner(false); clearInterval(autoT);
  if (!u) { msg('Accedi con l’account del gestore.'); return; }
  msg('Carico…');
  // 6.45.0: prima la prova che sei il gestore (l'elenco delle richieste lo legge solo lui), poi ogni parte per conto suo
  try { await loadReqs(); }
  catch (e) { msg(e && e.code === 'permission-denied' ? 'Accesso riservato al gestore dell’app (oppure le regole del database non sono ancora aggiornate).' : 'Errore: ' + (e.code || e.message), true); return; }
  owner(true); $('app').hidden = false;
  const bad = [];
  for (const [f, n] of [[loadAccess, 'impostazioni dell’accesso'], [loadRif, 'tabella delle rese'], [loadRrq, 'richieste delle rese'], [loadCodes, 'codici d’invito'], [loadStats, 'statistiche']]) {
    try { await f(); } catch (e) { bad.push(n + (e && e.code === 'permission-denied' ? ' (regole del database da aggiornare)' : '')); }
  }
  msg(bad.length ? 'Non caricato: ' + bad.join(', ') + '.' : '', bad.length > 0);
  startAuto();
});

/* ---------- 6.45.0: installabile come app solo dopo l'accesso del gestore; numero delle richieste in attesa ---------- */
let isOwner = false, bip = null, nAcc = 0, nRrq = 0;
window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); bip = e; paintInst(); });
window.addEventListener('appinstalled', () => { bip = null; paintInst(); msg('Area riservata installata: la trovi tra le app.'); });
function standalone() { try { return matchMedia('(display-mode: standalone)').matches || navigator.standalone === true; } catch (e) { return false; } }
function owner(on) {
  isOwner = on;
  let l = document.querySelector('link[rel="manifest"]');
  if (on && !l) { l = document.createElement('link'); l.rel = 'manifest'; l.href = 'admin.webmanifest'; document.head.appendChild(l); }
  if (!on && l) l.remove();
  if (!on) { nAcc = nRrq = 0; badge(); }
  paintInst();
}
function insText() {
  const ua = navigator.userAgent || '';
  if (/iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return 'iPhone e iPad: in Safari tocca Condividi, poi «Aggiungi alla schermata Home». L’app installata ha dati suoi: dentro dovrai accedere di nuovo con Google.';
  if (/Android/.test(ua)) return 'Android: in Chrome menu ⋮, poi «Installa app» (o «Aggiungi a schermata Home»).';
  return 'PC: in Chrome o Edge tocca l’icona Installa nella barra dell’indirizzo, oppure menu ⋮ › «Trasmetti, salva e condividi» › «Installa pagina come app».';
}
function paintInst() {
  const st = standalone();
  $('inst').hidden = !(isOwner && bip && !st);
  $('instN').hidden = !(isOwner && !bip && !st);
  $('instT').textContent = insText() + ' L’installazione compare solo dopo il tuo accesso; i dati restano protetti dall’accesso con il tuo account Google.';
}
$('inst').onclick = async () => { if (!bip) return; const e = bip; bip = null; try { e.prompt(); await e.userChoice; } catch (err) {} paintInst(); };
function badge() {
  const n = nAcc + nRrq;
  document.title = (n ? '(' + n + ') ' : '') + 'Area riservata · Ramometro';
  try { if (n && navigator.setAppBadge) navigator.setAppBadge(n); else if (navigator.clearAppBadge) navigator.clearAppBadge(); } catch (e) {}
}

/* ---------- codici d'invito ---------- */
let codes = [];
async function loadCodes() {
  const s = await getDocs(collection(db, 'codes'));
  codes = s.docs.map(d => ({ id: d.id, ...d.data() })).sort((a, b) => (b.at?.toMillis?.() || 0) - (a.at?.toMillis?.() || 0));
  paintCodes();
}
function state(c) {
  if (!c.on) return 'Ritirato';
  if ((c.used || 0) >= (c.max || 0)) return 'Esaurito';
  if (c.exp && c.exp.toMillis() < Date.now()) return 'Scaduto per nuove attivazioni';
  return 'Attivo';
}
function paintCodes() {
  const t = $('codes');
  if (!codes.length) { t.innerHTML = '<p class="mut">Nessun codice. Creane uno qui sopra.</p>'; return; }
  t.innerHTML = '<div class="tw"><table class="rq"><thead><tr><th>Codice</th><th>Attivazioni</th><th>Attivabile fino al</th><th>Stato</th><th>Creato</th><th></th></tr></thead><tbody>' +
    codes.map(c => `<tr><td class="code">${esc(c.id)}</td><td data-l="Attivazioni">${c.used || 0} di ${c.max || 0}</td><td data-l="Attivabile fino al">${c.exp ? fdate(c.exp.toMillis()) : 'nessun limite'}</td><td data-l="Stato">${state(c)}</td><td data-l="Creato">${c.at ? fdate(c.at.toMillis()) : '—'}</td>
      <td class="acts"><button data-a="copy" data-c="${esc(c.id)}">Copia</button>${navigator.share ? `<button data-a="share" data-c="${esc(c.id)}">Invia</button>` : ''}<button data-a="${c.on ? 'off' : 'on'}" data-c="${esc(c.id)}">${c.on ? 'Ritira' : 'Riattiva'}</button><button data-a="del" data-c="${esc(c.id)}" class="bad">Elimina</button></td></tr>`).join('') +
    '</tbody></table></div><p class="mut">Ritirare o eliminare un codice blocca l’app sui dispositivi che lo usano (alla prossima apertura con rete); i loro dati restano sul dispositivo e si possono esportare.</p>';
}
function invite(c) { return `Ecco il tuo codice d’invito per Ramometro: ${c}\nApri ${SITE} e scrivilo alla prima apertura.`; }
let armed = '';
$('codes').onclick = async e => {
  const b = e.target.closest('button[data-a]'); if (!b) return;
  const c = b.dataset.c, a = b.dataset.a;
  try {
    if (a === 'copy') { await navigator.clipboard.writeText(invite(c)); msg('Messaggio con il codice ' + c + ' copiato.'); return; }
    if (a === 'share') { await navigator.share({ text: invite(c) }); return; }
    if (a === 'del') {
      if (armed !== c) { armed = c; b.textContent = 'Tocca ancora'; setTimeout(() => { if (armed === c) { armed = ''; b.textContent = 'Elimina'; } }, 3000); return; }
      armed = ''; await deleteDoc(doc(db, 'codes', c)); msg('Codice ' + c + ' eliminato.');
    } else await updateDoc(doc(db, 'codes', c), { on: a === 'on' });
    await loadCodes();
  } catch (err) { if (err && err.name === 'AbortError') return; msg('Operazione non riuscita: ' + (err.code || err.message), true); }
};
$('mk').onclick = async () => {
  const max = Math.max(1, Math.min(500, parseInt($('max').value, 10) || 1));
  const d = $('exp').value ? new Date($('exp').value + 'T23:59:59') : null;
  $('mk').disabled = true;
  try {
    let c = '';
    for (let i = 0; i < 5; i++) { c = randCode(); const s = await getDoc(doc(db, 'codes', c)); if (!s.exists()) break; }
    await setDoc(doc(db, 'codes', c), { max, used: 0, on: true, exp: d ? Timestamp.fromDate(d) : null, at: Timestamp.now() });
    msg('Creato il codice ' + c + '. Copialo o invialo dall’elenco.');
    await loadCodes();
  } catch (e) { msg('Creazione non riuscita: ' + (e.code || e.message), true); }
  $('mk').disabled = false;
};

/* ---------- statistiche ---------- */
const COLS = [['att', 'Dispositivi attivi'], ['ap', 'Aperture'], ['rq', 'Richieste d’accesso'], ['nuovi', 'Nuovi dispositivi'], ['cm', 'Calcoli a metro'], ['cw', 'Calcoli per peso'], ['cs', 'Somme'],
  ['vg', 'Esito «Margine ok»'], ['vt', 'Esito «Margine basso»'], ['vn', 'Esito «In perdita»'], ['sv', 'Salvataggi'], ['co', 'Copie riepilogo'], ['st', 'Stampe PDF'],
  ['tel', 'Da telefono'], ['pc', 'Da PC'], ['pwa', 'Da app installata'], ['r7', 'Tornati dopo 7+ giorni'], ['r30', 'Tornati dopo 30+ giorni']];
function pad(n) { return (n < 10 ? '0' : '') + n; }
function ymd(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
async function loadStats() {
  const s = await getDocs(collection(db, 'stats'));
  const all = {}; s.docs.forEach(d => { all[d.id] = d.data(); });
  const days = []; const now = new Date();
  for (let i = 29; i >= 0; i--) { const d = new Date(now); d.setDate(now.getDate() - i); days.push(ymd(d)); }
  const g = (id, k) => (all[id] && all[id][k]) || 0;
  const tot = all.tot || {};
  const thisM = 'm-' + ymd(now).slice(0, 7);
  const sum = (k, n) => days.slice(-n).reduce((a, d) => a + g('d-' + d, k), 0);
  const calc = n => sum('cm', n) + sum('cw', n) + sum('cs', n);
  const us = tot.us || 0, un = tot.un || 0;
  const bars = (el, rows) => { const t = Math.max(1, ...rows.map(r => r[1])); $(el).innerHTML = '<div class="bars">' + rows.map(([l, v]) => `<span>${l}</span><i style="width:${Math.round(v * 100 / t)}%"></i><b>${v}</b>`).join('') + '</div>'; };
  const rq = tot.rq || 0, k = n => tot[n] || 0;
  bars('src', [['Passaparola', k('kpp')], ['Fiera o evento', k('kfi')], ['Internet', k('kin')], ['Altro', k('kal')], ['Non ha risposto', Math.max(0, rq - k('kpp') - k('kfi') - k('kin') - k('kal'))]]);
  bars('uso', [['Privato', k('upr')], ['Professionale', k('upf')], ['Non ha risposto', Math.max(0, rq - k('upr') - k('upf'))]]);
  $('kpi').innerHTML = [
    ['Attivi questo mese', g(thisM, 'att'), 'dispositivi diversi'],
    ['Attivi oggi', g('d-' + days[29], 'att'), 'dispositivi'],
    ['Calcoli in 30 giorni', calc(30), 'completi'],
    ['Richieste d’accesso', rq, (tot.ra || 0) + ' approvate in automatico'],
    ['Dispositivi entrati', tot.nuovi || 0, 'con richiesta o codice'],
    ['«Ti è utile?»', us + un ? Math.round(us * 100 / (us + un)) + ' % sì' : '—', us + ' sì · ' + un + ' no']
  ].map(([t, v, s]) => `<div class="kpi"><small>${t}</small><b>${v}</b><small>${s}</small></div>`).join('');
  // grafico: dispositivi attivi al giorno, ultimi 30 giorni
  const vals = days.map(d => g('d-' + d, 'att')), mx = Math.max(1, ...vals), W = 600, H = 160, bw = W / 30;
  $('chart').innerHTML = `<svg viewBox="0 0 ${W} ${H + 22}" role="img" aria-label="Dispositivi attivi al giorno negli ultimi 30 giorni">` +
    vals.map((v, i) => { const h = Math.round(v / mx * H); return `<rect x="${i * bw + 2}" y="${H - h}" width="${bw - 4}" height="${h}" rx="2"><title>${days[i]}: ${v}</title></rect>`; }).join('') +
    `<line x1="0" y1="${H}" x2="${W}" y2="${H}"/><text x="0" y="${H + 16}">${fdate(Date.parse(days[0]))}</text><text x="${W}" y="${H + 16}" text-anchor="end">oggi</text><text x="${W}" y="12" text-anchor="end">max ${mx}</text></svg>`;
  // tabella giornaliera (più recenti in alto)
  const rows = days.slice().reverse().filter(d => all['d-' + d]);
  $('days').innerHTML = rows.length ? '<div class="tw"><table><thead><tr><th>Giorno</th>' + COLS.map(c => `<th>${c[1]}</th>`).join('') + '</tr></thead><tbody>' +
    rows.map(d => '<tr><td>' + fdate(Date.parse(d)) + '</td>' + COLS.map(c => `<td>${g('d-' + d, c[0])}</td>`).join('') + '</tr>').join('') + '</tbody></table></div>' : '<p class="mut">Ancora nessun dato negli ultimi 30 giorni.</p>';
  // mesi e versioni
  const ms = Object.keys(all).filter(k => k.startsWith('m-')).sort().reverse().slice(0, 12);
  $('months').innerHTML = ms.length ? '<div class="tw"><table><thead><tr><th>Mese</th><th>Dispositivi attivi</th><th>Nuove attivazioni</th></tr></thead><tbody>' +
    ms.map(m => `<tr><td>${m.slice(2)}</td><td>${g(m, 'att')}</td><td>${g(m, 'nuovi')}</td></tr>`).join('') + '</tbody></table></div>' : '<p class="mut">Nessun dato.</p>';
  const vs = Object.keys(all).filter(k => k.startsWith('v-')).sort().reverse();
  $('vers').innerHTML = vs.length ? '<div class="tw"><table><thead><tr><th>Versione</th><th>Giorni-dispositivo</th></tr></thead><tbody>' +
    vs.map(v => `<tr><td>${esc(v.slice(2))}</td><td>${g(v, 'att')}</td></tr>`).join('') + '</tbody></table></div>' : '<p class="mut">Nessun dato.</p>';
}
$('rl').onclick = async () => { msg('Aggiorno…'); try { await loadReqs(); await loadRrq(); await loadStats(); await loadCodes(); msg(''); } catch (e) { msg('Errore: ' + (e.code || e.message), true); } };

/* ---------- accesso: approvazione manuale o automatica ---------- */
async function loadAccess() {
  const s = await getDoc(doc(db, 'access', 'config'));
  const c = s.exists() ? s.data() : {};
  document.querySelector('input[name=am][value=' + (c.auto ? 'auto' : 'man') + ']').checked = true;
  $('open').checked = c.open !== false;
  $('mxd').value = c.maxDay || 0;
  note(c);
}
function note(c) {
  $('accNote').textContent = c.open === false ? 'Nuove richieste chiuse: chi apre l’app per la prima volta non può chiedere l’accesso.'
    : c.auto ? 'Approvazione automatica: chi chiede l’accesso entra subito' + (c.maxDay ? `, fino a ${c.maxDay} al giorno; oltre il limite le richieste restano in attesa.` : '.')
    : 'Approvazione manuale: ogni richiesta aspetta che tu la approvi qui sotto.';
}
$('sva').onclick = async () => {
  const c = { auto: document.querySelector('input[name=am]:checked').value === 'auto', open: $('open').checked, maxDay: Math.max(0, Math.min(1000, parseInt($('mxd').value, 10) || 0)) };
  $('sva').disabled = true;
  try { await setDoc(doc(db, 'access', 'config'), c); note(c); msg('Impostazioni dell’accesso salvate.'); } catch (e) { msg('Salvataggio non riuscito: ' + (e.code || e.message), true); }
  $('sva').disabled = false;
};

/* ---------- richieste d'accesso ---------- */
const SRCL = { pp: 'Passaparola', fi: 'Fiera o evento', in: 'Internet', al: 'Altro' }, USOL = { pr: 'Privato', pf: 'Professionale' };
const shown = r => r.slice(0, 3) + '-' + r.slice(3, 6);
const fdt = t => t ? t.toDate().toLocaleString('it-IT', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—';
let reqs = [];
async function loadReqs() {
  const s = await getDocs(collection(db, 'requests'));
  reqs = s.docs.map(d => ({ id: d.id, ...d.data() })).sort((a, b) => (b.at?.toMillis?.() || 0) - (a.at?.toMillis?.() || 0));
  paintReqs();
}
function rrow(r, acts) {
  return `<tr><td class="code">${esc(shown(r.id))}</td><td data-l="Arrivata">${fdt(r.at)}</td><td data-l="Come ci ha conosciuto">${SRCL[r.src] || '—'}</td><td data-l="Uso">${USOL[r.uso] || '—'}</td><td class="acts">${acts}</td></tr>`;
}
function rtable(list, acts, empty) {
  return list.length ? '<div class="tw"><table class="rq"><thead><tr><th>Codice</th><th>Arrivata</th><th>Come ci ha conosciuto</th><th>Uso</th><th></th></tr></thead><tbody>' + list.map(r => rrow(r, acts(r))).join('') + '</tbody></table></div>' : `<p class="mut">${empty}</p>`;
}
function paintReqs() {
  const pend = reqs.filter(r => r.st === 'attesa'), ok = reqs.filter(r => r.st === 'ok'), no = reqs.filter(r => r.st === 'no');
  $('pendT').textContent = 'Richieste in attesa' + (pend.length ? ' (' + pend.length + ')' : '');
  nAcc = pend.length; badge();
  $('okAll').hidden = pend.length < 2; $('okAll').textContent = 'Approva tutte (' + pend.length + ')';
  $('pend').innerHTML = rtable(pend, r => `<button data-r="ok" data-i="${r.id}" class="p">Approva</button><button data-r="no" data-i="${r.id}" class="bad">Rifiuta</button>`, 'Nessuna richiesta in attesa.');
  $('appr').innerHTML = rtable(ok, r => `<button data-r="no" data-i="${r.id}">Ritira</button><button data-r="del" data-i="${r.id}" class="bad">Elimina</button>`, 'Ancora nessun accesso approvato.') +
    (ok.length ? '<p class="mut">Ritirare o eliminare un accesso blocca l’app su quel dispositivo alla prossima apertura con rete; i dati restano sul dispositivo e si possono esportare.</p>' : '');
  $('rej').innerHTML = rtable(no, r => `<button data-r="ok" data-i="${r.id}">Approva</button><button data-r="del" data-i="${r.id}" class="bad">Elimina</button>`, 'Nessuna.');
}
let armedR = '';
async function onReq(e) {
  const b = e.target.closest('button[data-r]'); if (!b) return;
  const id = b.dataset.i, a = b.dataset.r;
  try {
    if (a === 'del') {
      if (armedR !== id) { armedR = id; b.textContent = 'Tocca ancora'; setTimeout(() => { if (armedR === id) { armedR = ''; b.textContent = 'Elimina'; } }, 3000); return; }
      armedR = ''; await deleteDoc(doc(db, 'requests', id));
    } else await updateDoc(doc(db, 'requests', id), { st: a, dec: Timestamp.now() });
    await loadReqs();
  } catch (err) { msg('Operazione non riuscita: ' + (err.code || err.message), true); }
}
['pend', 'appr', 'rej'].forEach(k => { $(k).onclick = onReq; });
$('okAll').onclick = async () => {
  $('okAll').disabled = true;
  try { for (const r of reqs.filter(r => r.st === 'attesa')) await updateDoc(doc(db, 'requests', r.id), { st: 'ok', dec: Timestamp.now() }); await loadReqs(); msg('Richieste approvate.'); }
  catch (e) { msg('Operazione non riuscita: ' + (e.code || e.message), true); }
  $('okAll').disabled = false;
};
let autoT = 0;
function startAuto() { clearInterval(autoT); autoT = setInterval(() => { if (document.visibilityState === 'visible') { loadReqs().catch(() => {}); loadRrq().catch(() => {}); } }, 60000); }


/* ---------- 6.45.0: rese di riferimento (tabella del gestore e richieste degli utenti) ---------- */
const SEZ = [0.5, 0.75, 1, 1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240];
const TIPI = ['Unipolare', '2 poli', '3 poli', '4 poli', '5 poli'];
const nfi = x => Number(x).toLocaleString('it-IT', { maximumFractionDigits: 2 });
let rif = null, pv = null, rrqs = [];
/* solo tipo, sezione, g/m e %: note, date e conteggi delle prove restano fuori; una riga per sezione (la più recente) */
function clean(list) {
  const best = {};
  for (const y of list) {
    if (!y || typeof y !== 'object') continue;
    const c = y.c && typeof y.c === 'object' ? y.c : y;
    const n = +c.n, s = SEZ.find(v => Math.abs(v - +c.s) < 1e-6);
    if (!(Number.isInteger(n) && n >= 1 && n <= 5) || s === undefined) continue;
    const g = +y.g > 0 && +y.g <= 20000 ? Math.round(+y.g * 100) / 100 : 0, r = +y.r > 0 && +y.r <= 100 ? Math.round(+y.r * 100) / 100 : 0;
    if (!g && !r) continue;
    const k = n + '|' + s, t = +y.t || 0;
    if (!best[k] || t > best[k].t) best[k] = { n, s, g, r, t };
  }
  return Object.values(best).sort((a, b) => a.n - b.n || a.s - b.s).map(({ n, s, g, r }) => { const o = { n, s }; if (g) o.g = g; if (r) o.r = r; return o; });
}
function num(x) { x = String(x || '').replace('%', '').replace(/\s/g, ''); if (!x) return 0; if (x.includes(',')) x = x.replace(/\./g, '').replace(',', '.'); const v = Number(x); return isFinite(v) ? v : NaN; }
function parseIn(txt) {
  txt = String(txt || '').trim();
  if (!txt) throw new Error('Scegli il file o incolla le righe.');
  if (txt[0] === '{' || txt[0] === '[') {
    let j; try { j = JSON.parse(txt); } catch (e) { throw new Error('Il file non si legge: serve il file della Copia di sicurezza dell’app.'); }
    let a = null;
    if (Array.isArray(j)) a = j;
    else if (j && j.ls && j.ls.cu_rese !== undefined) { try { a = typeof j.ls.cu_rese === 'string' ? JSON.parse(j.ls.cu_rese) : j.ls.cu_rese; } catch (e) { a = null; } }
    else if (j && Array.isArray(j.rese)) a = j.rese;
    if (!Array.isArray(a)) throw new Error('Nel file non c’è la tabella Le mie rese.');
    return clean(a);
  }
  const rows = [];
  for (const line of txt.split(/\r?\n/)) {
    const p = line.split(/[;\t]/).map(x => x.trim()); if (p.length < 2) continue;
    const m = p[0].match(/^([1-5])\s*[x×]\s*([\d.,]+)/i);
    if (m) rows.push({ n: +m[1], s: num(m[2]), g: num(p[1]), r: num(p[2]) });
    else rows.push({ n: num(p[0]), s: num(String(p[1]).replace(/mm.*$/i, '')), g: num(p[2]), r: num(p[3]) });
  }
  return clean(rows);
}
function grid(list) {
  if (!list || !list.length) return '<p class="mut">Nessuna riga.</p>';
  const m = {}; list.forEach(x => { m[x.n + '|' + x.s] = x; });
  const used = [1, 2, 3, 4, 5].filter(n => list.some(x => x.n === n));
  const cell = x => x ? (x.g ? nfi(x.g) + ' g/m' : '') + (x.g && x.r ? '<br>' : '') + (x.r ? '<small>' + nfi(x.r) + ' %</small>' : '') : '—';
  return '<div class="tw"><table class="rif"><thead><tr><th>Sezione (mm²)</th>' + used.map(n => `<th>${TIPI[n - 1]}</th>`).join('') + '</tr></thead><tbody>' +
    SEZ.filter(s => used.some(n => m[n + '|' + s])).map(s => `<tr><td>${nfi(s)}</td>` + used.map(n => `<td>${cell(m[n + '|' + s])}</td>`).join('') + '</tr>').join('') + '</tbody></table></div>';
}
function vals(list) { return list.reduce((a, x) => a + (x.g ? 1 : 0) + (x.r ? 1 : 0), 0); }
async function loadRif() { const s = await getDoc(doc(db, 'rese', 'rif')); rif = s.exists() ? s.data() : null; paintRif(); }
function paintRif() {
  $('rifInfo').innerHTML = rif && rif.rese && rif.rese.length
    ? `Versione <b>${rif.v}</b> del ${rif.at ? fdate(rif.at.toMillis()) : '—'}: ${rif.rese.length} sezioni, ${vals(rif.rese)} valori.` + (rif.nt ? ` Nota: «${esc(rif.nt)}».` : '')
    : 'Non hai ancora salvato una tabella: prima di autorizzare una richiesta, carica la tua qui sotto.';
  $('rifTab').innerHTML = rif && rif.rese ? '<details><summary class="mut">Vedi la tabella</summary>' + grid(rif.rese) + '</details>' : '';
  if (!$('rifNt').value && rif && rif.nt) $('rifNt').value = rif.nt;
  $('rifEd').open = !(rif && rif.rese && rif.rese.length);
  paintRrq();
}
$('rifFile').onchange = async () => { const f = $('rifFile').files[0]; if (!f) return; try { $('rifTx').value = await f.text(); $('rifPrev').click(); } catch (e) { msg('File non letto: ' + e.message, true); } };
$('rifPrev').onclick = () => {
  pv = null; $('rifSave').disabled = true;
  try {
    pv = parseIn($('rifTx').value);
    if (!pv.length) throw new Error('Nessuna resa valida trovata: servono tipo (1–5), sezione e almeno g/m o %.');
    const nv = (rif && +rif.v || 0) + 1;
    $('rifPv').innerHTML = `<p><b>${pv.length} sezioni, ${vals(pv)} valori.</b> Diventerà la versione ${nv}.</p>` + grid(pv);
    $('rifSave').disabled = false; $('rifSave').textContent = 'Salva come versione ' + nv;
  } catch (e) { $('rifPv').innerHTML = '<p class="msg bad">' + esc(e.message) + '</p>'; }
};
$('rifSave').onclick = async () => {
  if (!pv || !pv.length) return;
  $('rifSave').disabled = true;
  const v = (rif && +rif.v || 0) + 1, nt = $('rifNt').value.trim().slice(0, 200);
  try {
    await setDoc(doc(db, 'rese', 'rif'), { v, at: Timestamp.now(), nt, rese: pv });
    pv = null; $('rifPv').innerHTML = ''; $('rifTx').value = ''; $('rifFile').value = '';
    await loadRif(); msg('Tabella salvata: versione ' + v + '.' + (rrqs.some(r => r.st === 'ok') ? ' Per mandarla a chi è già autorizzato usa «Invia la versione».' : ''));
  } catch (e) { msg('Salvataggio non riuscito: ' + (e.code || e.message), true); $('rifSave').disabled = false; }
};
const RST = { attesa: 'In attesa', ok: 'Autorizzata', no: 'Rifiutata', rev: 'Ritirata' };
async function loadRrq() {
  const s = await getDocs(collection(db, 'rrq'));
  rrqs = s.docs.map(d => ({ id: d.id, ...d.data() })).sort((a, b) => (b.at?.toMillis?.() || 0) - (a.at?.toMillis?.() || 0));
  paintRrq();
}
function rqTable(list, acts, empty) {
  return list.length ? '<div class="tw"><table class="rq"><thead><tr><th>Codice</th><th>Arrivata</th><th>Stato</th><th>Versione</th><th></th></tr></thead><tbody>' +
    list.map(r => `<tr><td class="code">${esc(shown(r.id))}</td><td data-l="Arrivata">${fdt(r.at)}</td><td data-l="Stato">${RST[r.st] || esc(r.st || '—')}${r.dec ? ' · ' + fdt(r.dec) : ''}</td><td data-l="Versione">${r.v ? r.v + (rif && +rif.v > +r.v ? ' (c’è la ' + rif.v + ')' : '') : '—'}</td><td class="acts">${acts(r)}</td></tr>`).join('') +
    '</tbody></table></div>' : `<p class="mut">${empty}</p>`;
}
function paintRrq() {
  if (!$('rrqPend')) return;
  const pend = rrqs.filter(r => r.st === 'attesa'), ok = rrqs.filter(r => r.st === 'ok'), no = rrqs.filter(r => r.st === 'no' || r.st === 'rev');
  nRrq = pend.length; badge();
  $('rrqT').textContent = 'Rese di riferimento: richieste in attesa' + (pend.length ? ' (' + pend.length + ')' : '');
  const has = !!(rif && rif.rese && rif.rese.length);
  $('rrqPend').innerHTML = rqTable(pend, r => `<button data-q="ok" data-i="${r.id}" class="p"${has ? '' : ' disabled title="Prima salva la tua tabella"'}>Autorizza</button><button data-q="no" data-i="${r.id}" class="bad">Rifiuta</button>`, 'Nessuna richiesta in attesa.');
  $('rrqOk').innerHTML = rqTable(ok, r => `<button data-q="rev" data-i="${r.id}">Ritira</button><button data-q="del" data-i="${r.id}" class="bad">Elimina</button>`, 'Ancora nessuna richiesta autorizzata.');
  $('rrqNo').innerHTML = rqTable(no, r => `<button data-q="ok" data-i="${r.id}"${has ? '' : ' disabled'}>Autorizza</button><button data-q="del" data-i="${r.id}" class="bad">Elimina</button>`, 'Nessuna.');
  const old = has ? ok.filter(r => +r.v !== +rif.v) : [];
  $('rrqPush').hidden = !old.length; $('rrqPush').textContent = 'Invia la versione ' + (rif ? rif.v : '') + ' agli autorizzati (' + old.length + ')';
}
function give() { return { v: +rif.v, nt: rif.nt || '', rese: rif.rese }; }
let armedQ = '';
async function onRrq(e) {
  const b = e.target.closest('button[data-q]'); if (!b) return;
  const id = b.dataset.i, a = b.dataset.q, ref = doc(db, 'rrq', id);
  try {
    if (a === 'del') {
      if (armedQ !== id) { armedQ = id; b.textContent = 'Tocca ancora'; setTimeout(() => { if (armedQ === id) { armedQ = ''; b.textContent = 'Elimina'; } }, 3000); return; }
      armedQ = ''; await deleteDoc(ref); msg('Richiesta ' + shown(id) + ' eliminata.');
    } else if (a === 'ok') {
      if (!(rif && rif.rese && rif.rese.length)) { msg('Prima salva la tua tabella delle rese di riferimento.', true); return; }
      await updateDoc(ref, { st: 'ok', dec: Timestamp.now(), ...give() }); msg('Richiesta ' + shown(id) + ' autorizzata (versione ' + rif.v + ').');
    } else {
      await updateDoc(ref, { st: a, dec: Timestamp.now(), rese: deleteField(), v: deleteField(), nt: deleteField() });
      msg('Richiesta ' + shown(id) + (a === 'no' ? ' rifiutata.' : ' ritirata: la tabella è stata tolta dalla richiesta.'));
    }
    await loadRrq();
  } catch (err) { msg('Operazione non riuscita: ' + (err.code || err.message), true); }
}
['rrqPend', 'rrqOk', 'rrqNo'].forEach(k => { $(k).onclick = onRrq; });
$('rrqPush').onclick = async () => {
  if (!(rif && rif.rese)) return;
  $('rrqPush').disabled = true; let n = 0;
  try { for (const r of rrqs.filter(r => r.st === 'ok' && +r.v !== +rif.v)) { await updateDoc(doc(db, 'rrq', r.id), { ...give(), up: Timestamp.now() }); n++; } msg('Versione ' + rif.v + ' inviata a ' + n + (n === 1 ? ' richiesta.' : ' richieste.') + ' Gli utenti la vedono con «Controlla aggiornamenti» o alla prossima apertura.'); }
  catch (e) { msg('Invio interrotto dopo ' + n + ': ' + (e.code || e.message), true); }
  $('rrqPush').disabled = false; await loadRrq();
};
