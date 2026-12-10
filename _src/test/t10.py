"""Web (6.43.0): «Immagine accanto ai dati» nella web, senza AI e senza dati che escono dal dispositivo.
Si apre lo screenshot, si passa ai dati e ritorno, resta dopo la ricarica (IndexedDB), «Leggi con l'AI» ha l'etichetta
«solo su claude.ai», nessuna richiesta fuori dal sito, nessuna immagine nel localStorage, Informativa con la riga nuova.
uso: t10.py URL [CARTELLA_FILE]   (di solito test/w52, con shot.png)"""
import asyncio, sys, json, time, os
from playwright.async_api import async_playwright
URL = sys.argv[1]; DIRF = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'w52')
INV = json.dumps({'c': 'ABCD-2345', 't': int(time.time() * 1000), 'a': '2026-11-20', 'ok': True})
SPL = "(()=>{var s=document.getElementById('spl');if(s&&!s.hidden){var b=s.querySelector('[data-splic=completa]')||s.querySelector('button');b&&b.click()}})()"
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:300] if not c else ''))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        c = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='it-IT')
        ext = []
        async def route(r):
            if r.request.url.startswith(URL) or r.request.url.startswith('blob:') or r.request.url.startswith('data:'): return await r.continue_()
            ext.append(r.request.url); return await r.abort()
        await c.route('**/*', route)
        await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang','it');localStorage.setItem('rm_inv',%r);localStorage.setItem('rm_st','{}');localStorage.setItem('cu_xintro','1')}}catch(e){}" % INV)
        pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); ev = pg.evaluate
        await pg.goto(URL); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(800)
        chk('riga «Immagine» in Per metraggio', await ev("()=>{var e=document.getElementById('ivBtnM');return !!(e&&e.getClientRects().length)}"))
        await pg.set_input_files('#ivRowM input[type=file]', DIRF + '/shot.png'); await pg.wait_for_timeout(1200)
        s = await ev("()=>window.__IV.state()")
        chk('lo screenshot si apre', s['open'] and s['n'] == 1, s)
        await ev("()=>document.getElementById('ivMo').click()"); await pg.wait_for_timeout(300)
        lab = await ev("()=>{var a=document.getElementById('ivAi');return a?[a.getAttribute('data-rmai'),a.classList.contains('rmAiB')]:null}")
        chk('«Leggi con l’AI» con l’etichetta «solo su claude.ai»', lab and lab[1] and 'claude.ai' in (lab[0] or ''), lab)
        await ev("()=>document.getElementById('ivMo').click()")
        await ev("()=>document.getElementById('ivX').click()"); await pg.wait_for_timeout(300)
        chk('«Dati ⇄» e «Immagine ⇄»', not (await ev("()=>window.__IV.state().open")) and await ev("()=>{var e=document.getElementById('ivTg');return !!(e&&!e.hidden)}"))
        await pg.reload(); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(1200)
        chk('dopo la ricarica l’immagine c’è ancora (solo su questo dispositivo)', (await ev("()=>window.__IV.state().n")) == 1)
        chk('nessuna immagine nel localStorage', await ev("()=>{for(var i=0;i<localStorage.length;i++){var v=localStorage.getItem(localStorage.key(i))||'';if(/data:image|blob:/.test(v))return false}return true}"))
        oth = [u for u in ext if 'googleapis.com' not in u]   # Firestore: solo la verifica dell'accesso, come sempre
        chk('nessuna richiesta fuori dal sito (a parte la verifica dell’accesso)', not oth, oth[:5])
        chk('nessun errore', not errs, errs[:5])
        await b.close()
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto(URL + 'privacy.html'); await pg.wait_for_timeout(600)
        t = await pg.evaluate("()=>document.body.innerText")
        chk('Informativa: immagini di «Immagine» sul dispositivo, 24 ore', 'le immagini che apri con «Immagine»' in t and '24 ore' in t, t[:300])
        await b.close()
    print('ESITO %d su %d' % (sum(OK), len(OK)))
asyncio.run(main())
