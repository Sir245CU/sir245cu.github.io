"""Web 1.13.1: avviso «È disponibile una versione nuova di Ramometro» (version.json diverso dal numero di build della pagina),
in italiano e inglese, × che lo chiude, «Aggiorna» che ricarica, Guida. Serve la cartella servita (scrive version.json).
uso: python3 t14.py URL CARTELLA"""
import asyncio, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from s13 import ext, INV, SPL
URL, DIR = sys.argv[1], sys.argv[2]
VJ = os.path.join(DIR, 'version.json'); ORIG = open(VJ).read()
ok = ko = 0
def chk(n, c, x=''):
    global ok, ko
    if c: ok += 1; print('  ok ', n)
    else: ko += 1; print('  !!  %s — %s' % (n, str(x)[:300]))
def setv(b): open(VJ, 'w').write(json.dumps({'b': b, 'v': '9.9.9'}))
async def page(p, lang='it'):
    b = await p.chromium.launch(); c = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='it-IT')
    await c.route('**/*', ext)
    ls = {'cu_lang': lang, 'rm_inv': INV, 'rm_st': '{}', 'cu_xintro': '1'}
    await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');var o=%s;for(var k in o)localStorage.setItem(k,o[k])}}catch(e){}" % json.dumps(ls))
    pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(2500); await pg.evaluate(SPL)
    return b, pg, errs
TX = "()=>{var b=document.getElementById('rmUpd');return b?[b.querySelector('span').textContent,b.querySelector('.rmUpdGo').textContent,!!b.getClientRects().length]:null}"
async def main():
    async with async_playwright() as p:
        try:
            b, pg, errs = await page(p); ev = pg.evaluate
            await pg.wait_for_timeout(2500)
            chk('stessa versione: nessun avviso', await ev(TX) is None)
            chk('la pagina ha il suo numero di build, uguale a version.json', await ev("()=>window.__BUILD") == json.loads(ORIG)['b'])
            setv('zzzzzzzzzz'); await ev("()=>window.__RMUPD.check(true)"); await pg.wait_for_timeout(800)
            t = await ev(TX)
            chk('versione nuova pubblicata: avviso in alto con «Aggiorna»', t and t[0] == 'È disponibile una versione nuova di Ramometro.' and t[1] == 'Aggiorna' and t[2], t)
            cs = await ev("()=>{var b=document.getElementById('rmUpd'),g=b.querySelector('.rmUpdGo'),r=b.getBoundingClientRect(),q=g.getBoundingClientRect();return [getComputedStyle(g).backgroundColor,Math.round(q.height),r.left>=0&&r.right<=innerWidth]}")
            chk('«Aggiorna» verde pieno, alto almeno 40 px, avviso dentro lo schermo', cs[1] >= 40 and cs[2] and cs[0] != 'rgba(0, 0, 0, 0)', cs)
            await ev("()=>window.__I18N.set('en')"); await pg.wait_for_timeout(500)
            t = await ev(TX)
            chk('en: «A new version of Ramometro is available.» · «Update»', t and t[0] == 'A new version of Ramometro is available.' and t[1] == 'Update', t)
            await ev("()=>window.__I18N.set('it')"); await pg.wait_for_timeout(300)
            await ev("()=>document.querySelector('#rmUpd .rmUpdX').click()"); await pg.wait_for_timeout(300)
            await ev("()=>window.__RMUPD.check(true)"); await pg.wait_for_timeout(800)
            chk('× lo chiude e per questa volta non torna', await ev(TX) is None)
            g = await ev("()=>{var o=null;window.__HLP.G.forEach(function(x){if(x.t==='Installarla come app')o=x});return o&&o.h}")
            chk('Guida «Installarla come app»: riga sulla versione nuova', g and 'È disponibile una versione nuova di Ramometro' in g and '<b>Aggiorna</b>' in g, (g or '')[-300:])
            chk('nessun errore', not errs, errs[:3])
            await b.close()
            # all'apertura, da solo; «Aggiorna» ricarica la pagina
            b, pg, errs = await page(p); ev = pg.evaluate
            await ev("()=>{window.__mark=1}"); await pg.wait_for_timeout(3000)
            t = await ev(TX)
            chk('all’apertura con una versione nuova online: l’avviso arriva da solo', t and t[2], t)
            setv(json.loads(ORIG)['b'])
            async with pg.expect_navigation(timeout=8000):
                await ev("()=>document.querySelector('#rmUpd .rmUpdGo').click()")
            await pg.wait_for_timeout(2500); await pg.evaluate(SPL); await pg.wait_for_timeout(2500)
            chk('«Aggiorna» ricarica la pagina, poi niente avviso', await pg.evaluate("()=>window.__mark") is None and await pg.evaluate(TX) is None)
            chk('nessun errore (2)', not errs, errs[:3])
            await b.close()
        finally:
            open(VJ, 'w').write(ORIG)
    print('ESITO %d su %d' % (ok, ok + ko))
asyncio.run(main())
