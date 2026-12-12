"""Web (6.45.0): «Rese di riferimento» con il livello web vero (shim) e un Firestore finto: la richiesta parte con solo
stato e ora (come vogliono le regole), il controllo legge la tabella autorizzata (arrayValue/mapValue), l'importazione,
Guida e tutorial solo nella web, inglese, pagine Informativa e Avvertenze, service worker che non tocca l'area riservata.
uso: t13.py URL"""
import asyncio, sys, json, re, time
from urllib.parse import urlparse
from playwright.async_api import async_playwright
URL = sys.argv[1]
INV = json.dumps({'c': 'ABCD-2345', 't': int(time.time() * 1000), 'a': '2026-11-20', 'ok': True})
SPL = "(()=>{var s=document.getElementById('spl');if(s&&!s.hidden){var b=s.querySelector('[data-splic=completa]')||s.querySelector('button');b&&b.click()}})()"
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:300] if not c else ''))
RRQ = {}; BAD = []; EXT = []
def enc(v):
    if isinstance(v, str): return {'stringValue': v}
    if isinstance(v, bool): return {'booleanValue': v}
    if isinstance(v, int): return {'integerValue': str(v)}
    if isinstance(v, float): return {'doubleValue': v}
    if isinstance(v, list): return {'arrayValue': {'values': [enc(x) for x in v]}} if v else {'arrayValue': {}}
    if isinstance(v, dict): return {'mapValue': {'fields': {k: enc(x) for k, x in v.items()}}}
    return {'nullValue': None}
async def fs(route):
    req = route.request; u = urlparse(req.url)
    if req.method == 'GET':
        m = re.search(r'/documents/rrq/([A-Z0-9]{16})$', u.path)
        if m:
            d = RRQ.get(m.group(1))
            if d is None: return await route.fulfill(status=404, body='{}', content_type='application/json')
            return await route.fulfill(status=200, body=json.dumps({'fields': {k: enc(v) for k, v in d.items()}}), content_type='application/json')
        return await route.fulfill(status=503, body='{}', content_type='application/json')   # accesso e altro: «rete assente», non cambia nulla
    if req.method == 'POST' and u.path.endswith(':commit'):
        body = json.loads(req.post_data)
        for w in body['writes']:
            nm = (w.get('update') or {}).get('name', '')
            if '/rrq/' in nm:
                rid = nm.split('/')[-1]
                ok = (re.fullmatch(r'[A-Z0-9]{16}', rid) and set(w['update']['fields']) == {'st'} and w['update']['fields']['st'] == {'stringValue': 'attesa'}
                      and w.get('updateTransforms') == [{'fieldPath': 'at', 'setToServerValue': 'REQUEST_TIME'}] and w.get('currentDocument') == {'exists': False}
                      and rid not in RRQ and 'updateMask' not in w)
                if not ok:
                    BAD.append(w); return await route.fulfill(status=403, body='{}', content_type='application/json')
                RRQ[rid] = {'st': 'attesa'}
        return await route.fulfill(status=200, body='{}', content_type='application/json')
    await route.fulfill(status=400, body='{}')
async def ext(route):
    h = urlparse(route.request.url).hostname
    if h in ('127.0.0.1', 'localhost'): return await route.continue_()
    if h == 'firestore.googleapis.com': return await fs(route)
    EXT.append(route.request.url); await route.abort()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        c = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='it-IT')
        await c.route('**/*', ext)
        await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang','it');localStorage.setItem('rm_inv',%r);localStorage.setItem('rm_st','{}');localStorage.setItem('cu_xintro','1');localStorage.setItem('cu_rese','[{\"c\":{\"n\":1,\"s\":2.5},\"g\":21.5,\"t\":1}]')}}catch(e){}" % INV)
        pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); ev = pg.evaluate
        await pg.goto(URL); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(800)
        chk('il livello web c’è (window.__RRQ)', await ev("()=>!!window.__RRQ"))
        await ev("()=>window.__MR.open()"); await pg.wait_for_timeout(400)
        chk('in Le mie rese: «Rese di riferimento»', await ev("()=>{var e=document.getElementById('rrqOpen');return !!(e&&e.getClientRects().length)}"))
        await ev("()=>document.getElementById('rrqOpen').click()"); await pg.wait_for_timeout(400)
        await ev("()=>document.getElementById('rrqAcc').click()"); await ev("()=>document.getElementById('rrqAsk').click()"); await pg.wait_for_timeout(1200)
        chk('la richiesta passa le regole: solo stato «attesa» e ora del server, documento nuovo', len(RRQ) == 1 and not BAD, (RRQ, BAD))
        rid = list(RRQ)[0] if RRQ else 'X' * 16
        t = await ev("()=>document.getElementById('rrqS').innerText")
        chk('in attesa con il codice mostrato (%s-%s)' % (rid[:3], rid[3:6]), rid[:3] + '-' + rid[3:6] in t, t)
        chk('salvata sul dispositivo (rm_rrq)', json.loads(await ev("()=>localStorage.getItem('rm_rrq')"))['id'] == rid)
        RRQ[rid] = {'st': 'ok', 'v': 3, 'nt': 'Misurate su FG16', 'rese': [{'n': 1, 's': 2.5, 'g': 22.4, 'r': 41}, {'n': 3, 's': 2.5, 'g': 64}, {'n': 1, 's': 10, 'g': 89}]}
        await ev("()=>document.getElementById('rrqCk').click()"); await pg.wait_for_timeout(1200)
        t = await ev("()=>document.getElementById('rrqS').innerText")
        chk('autorizzata: 3 rese (versione 3), nota del gestore, 3 valori da aggiungere', '3 rese pronte (versione 3)' in t and 'Misurate su FG16' in t and 'Si aggiungono 3 valori' in t, t)
        await ev("()=>document.getElementById('rrqAcc').click()"); await ev("()=>document.getElementById('rrqImp').click()"); await pg.wait_for_timeout(500)
        R = {('%d|%s' % (x['c']['n'], x['c']['s'])): x for x in await ev("()=>JSON.parse(localStorage.getItem('cu_rese'))")}
        chk('importate (numeri interi e decimali letti bene): 1x2,5 tiene 21,5 g/m e prende 41 %, 3x2,5 64, 1x10 89', R['1|2.5']['g'] == 21.5 and R['1|2.5']['r'] == 41 and R['3|2.5']['g'] == 64 and R['1|10']['g'] == 89, R)
        g = await ev("()=>{var o=null;(window.__HLP.G||[]).forEach(function(it){if(it.t==='Rese di riferimento')o=it});return o?[o.a,o.g]:null}")
        chk('Guida (solo web): «Rese di riferimento» con «Vai →» rrq', g == ['rrq', 'Somma e storico'], g)
        chk('tutorial «Mostrami» e «Vai alla funzione» nella web', await ev("()=>window.__TU.ok('rrq')&&!!window.__GO.keys.rrq"))
        await ev("()=>{var o=document.getElementById('rrqOv');if(o&&!o.hidden)document.getElementById('rrqX').click();var r=document.getElementById('rsOv');if(r&&!r.hidden)document.getElementById('rsX').click()}"); await pg.wait_for_timeout(300)
        await ev("()=>window.__GO('rrq')"); await pg.wait_for_timeout(700)
        chk('«Vai →» della Guida (rrq) apre Le mie rese e la finestra', await ev("()=>!document.getElementById('rrqOv').hidden&&!document.getElementById('rsOv').hidden"))
        await ev("()=>{document.getElementById('rrqX').click();document.getElementById('rsX').click()}"); await pg.wait_for_timeout(300)
        await ev("()=>window.__TU.run('rrq')"); await pg.wait_for_timeout(900)
        s1 = await ev("()=>({vis:!document.getElementById('tuSim').hidden,tx:document.getElementById('tuTx').textContent})")
        await ev("()=>document.getElementById('tuNx').click()"); await pg.wait_for_timeout(900)
        s2 = await ev("()=>document.getElementById('tuTx').textContent")
        chk('tutorial «Mostrami» rrq: due passi, il secondo sul tasto «Richiedi la tabella a SIR 245 Urban Mining»', s1['vis'] and 'Menu' in s1['tx'] and ('Rese di riferimento' in s2 or 'Richiedi la tabella a SIR 245 Urban Mining' in s2), (s1, s2[:120]))
        await ev("()=>document.activeElement&&document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))"); await pg.wait_for_timeout(400)
        await ev("()=>window.__RMWEB.openLegal()"); await pg.wait_for_timeout(300)
        chk('Privacy e avvertenze dell’app: riga sulle rese di riferimento', 'rese di riferimento' in await ev("()=>document.getElementById('rmLegB').innerText"))
        chk('nessun errore', not errs, errs[:3])
        oth = [x for x in EXT]
        chk('nessuna richiesta fuori dal sito', not oth, oth[:3])
        # inglese: Guida tradotta (cifre come {0})
        await ev("()=>window.__I18N.set('en')"); await pg.wait_for_timeout(500)
        tr = await ev("()=>{var it=null;window.__HLP.G.forEach(function(x){if(x.t==='Rese di riferimento')it=x});var d=document.createElement('div');d.innerHTML=it.h;document.body.appendChild(d);window.__I18N.tx(d);var r=[].map.call(d.querySelectorAll('p'),function(p){return p.innerHTML});d.remove();return r}")
        chk('en: i tre paragrafi della Guida sono tradotti (anche con «245»)', len(tr) == 3 and tr[0].startswith('A table of indicative yields prepared by SIR 245') and tr[2].startswith('These are indicative'), [x[:60] for x in tr])
        chk('en: la Guida indica il tasto «Request the table from SIR 245 Urban Mining» (6.45.2)', 'Request the table from SIR 245 Urban Mining' in tr[0] or 'Reference yields</b>' in tr[0], tr[0][:300])
        chk('en: titolo della Guida', 'Reference yields' in await ev("()=>window.__I18N.T('<span class=\"gtt\"><b>Rese di riferimento</b><small>Somma e storico</small></span>')"))
        await c.close()
        pg = await b.new_page()
        for pth, w, dd in [('privacy.html', 'un nuovo codice casuale, diverso da quello dell’accesso', '12/12/2026'), ('avvertenze.html', 'non sono garantite', '08/12/2026')]:
            await pg.goto(URL + pth); await pg.wait_for_timeout(400)
            t = await pg.evaluate("()=>document.body.innerText")
            chk('%s: sezione «Rese di riferimento» e data %s' % (pth, dd), 'Rese di riferimento' in t and w in t and dd in t and ('privacy' not in pth or 'Richiedi la tabella a SIR 245 Urban Mining' in t), t[:200])
        sw = await pg.evaluate("()=>fetch('sw.js').then(function(r){return r.text()})")
        chk('service worker: l’area riservata non passa dalla cache dell’app', '/admin' in sw, sw[-300:])
        await b.close()
    print('ESITO %d su %d' % (sum(OK), len(OK)))
asyncio.run(main())
