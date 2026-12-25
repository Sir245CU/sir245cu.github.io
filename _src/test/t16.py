"""Web: «Condividi › Ramometro» e Annunci valutati (6.52.0 · 1.19.0). uso: t16.py CARTELLA_DIST
Ha un server suo, che registra gli indirizzi chiesti: il link condiviso non deve mai arrivare in rete."""
import asyncio, sys, json, time, threading, http.server, socketserver, functools, urllib.parse, os
from playwright.async_api import async_playwright
DIST = os.path.abspath(sys.argv[1]); LOG = []
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(self, *a): pass
    def do_GET(self): LOG.append(self.path); return super().do_GET()
socketserver.TCPServer.allow_reuse_address = True
class S(socketserver.ThreadingMixIn, socketserver.TCPServer): daemon_threads = True
srv = S(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/' % srv.server_address[1]
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:400] if not c else ''))
INV = json.dumps({'c': 'ABCD-2345', 't': int(time.time() * 1000), 'a': '2026-11-20', 'ok': True})
AD = 'https://www.subito.it/elettricita/cavo-rame-4x10-100-metri-udine-646792014.htm'
SPL = "(()=>{var s=document.getElementById('spl');if(s&&!s.hidden){var b=s.querySelector('[data-splic=completa]')||s.querySelector('button');b&&b.click()}})()"
VIS = "(s)=>{var e=document.querySelector(s);return !!(e&&!e.hidden&&e.getClientRects().length)}"
def sh(**k): return URL + '?' + urllib.parse.urlencode(k)
RG = json.dumps([{'c': {'n': 4, 's': 10}, 'g': 360, 'r': 62, 't': 1766000000000}])
async def ctx(b, lang='it', inv=True, extra=None):
    c = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='it-IT', service_workers='allow')
    L = {'cu_lang': lang, 'rm_st': '{}', 'cu_rese': RG, 'cu_xintro': '1', 'cu_rv': '1'}
    if inv: L['rm_inv'] = INV
    L.update(extra or {})
    await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');var o=%s;for(var k in o)localStorage.setItem(k,o[k])}}catch(e){}" % json.dumps(L))
    pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    return c, pg, errs
async def entra(pg, u, w=2500):
    await pg.goto(u); await pg.wait_for_timeout(w); await pg.evaluate(SPL); await pg.wait_for_timeout(1300)
async def main():
    man = json.load(open(os.path.join(DIST, 'manifest.json')))
    chk('manifest: share_target in GET con titolo, testo e link', man.get('share_target') == {'action': './', 'method': 'GET', 'params': {'title': 'av_t', 'text': 'av_x', 'url': 'av_u'}} and man['id'] == './', man.get('share_target'))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'])
        for lang, nw, ga in (('it', 'Annuncio nuovo', 'Già valutato il'), ('en', 'New listing', 'Already checked on'), ('vec', 'Anunsio novo', 'Xa vałutà el')):
            c, pg, errs = await ctx(b, lang); ev = pg.evaluate
            await entra(pg, URL); await ev("()=>navigator.serviceWorker.register('sw.js').then(function(){return navigator.serviceWorker.ready}).then(function(){return 1})"); await pg.wait_for_timeout(800); LOG.clear()
            await entra(pg, sh(av_t='Cavo rame 4x10', av_x='Guarda cosa ho trovato su Subito: ' + AD + '?utm=1'))
            t = await ev("()=>document.getElementById('avR').innerText")
            chk(lang + ': condiviso dal testo: si apre «Annunci valutati» con il link', await ev(VIS, '#avOv') and (await ev("()=>document.getElementById('avU').value")) == AD and nw in t, t)
            chk(lang + ': l’indirizzo della pagina torna pulito', (await ev("()=>location.search")) == '', await ev("()=>location.href"))
            chk(lang + ': il link non è andato in rete', not any('av_' in x or 'subito' in x for x in LOG) and len(LOG) > 0, LOG[:5])
            chk(lang + ': riga su Android nella finestra', await ev(VIS, '#avWeb'))
            await ev("()=>document.querySelector('[data-ava=M]').click()"); await pg.wait_for_timeout(700)
            await ev("""()=>{document.querySelector('#seg [data-n="4"]').click();var s=document.getElementById('sez');s.value='10';s.dispatchEvent(new Event('change',{bubbles:true}));
              [['len','100'],['pc','200'],['pv','8']].forEach(function(a){var e=document.getElementById(a[0]);e.value=a[1];e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))})}"""); await pg.wait_for_timeout(500)
            await ev("()=>document.getElementById('sv1').click()"); await pg.wait_for_timeout(3200)
            await entra(pg, sh(av_u=AD)); t = await ev("()=>document.getElementById('avR').innerText")
            chk(lang + ': condiviso di nuovo: «Già valutato»', ga in t and '200' in t, t)
            if lang == 'it':
                g = await ev("()=>window.__HLP.G.filter(function(x){return x.t==='Annunci valutati'})[0].h"); chk('Guida web: «Condividi › Ramometro» e iPhone', 'Dal telefono Android' in g and 'iPhone' in g)
                await pg.reload(); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(1300); chk('ricaricando la pagina la finestra non si riapre', not await ev(VIS, '#avOv'))
                await c.set_offline(True); srv_off = True
                await entra(pg, sh(av_u=AD.replace('646792014', '650000111'))); t = await ev("()=>document.getElementById('avR').innerText"); chk('senza rete funziona lo stesso', nw in t and '650000111' in await ev("()=>document.getElementById('avU').value"), t); await c.set_offline(False)
                await entra(pg, sh(av_x='ciao, senza link')); t = await ev("()=>document.getElementById('avR').innerText"); chk('testo senza link: messaggio chiaro', 'Non trovo il link' in t, t)
                await entra(pg, sh(av_u='https://www.subito.it/annunci-friuli/vendita/usato/?q=cavo')); t = await ev("()=>document.getElementById('avR').innerText"); chk('pagina di ricerca: messaggio chiaro', 'pagina di ricerca' in t, t)
                await entra(pg, sh(av_t='<img src=x onerror=window.__xss=1>', av_x='<img src=x onerror=window.__xss=1> https://sito.it/a/<b>')); chk('testo ostile: nessun codice eseguito', not await ev("()=>window.__xss||0") and await ev("()=>!document.querySelector('#avOv img')"))
                await ev("()=>window.__AV.close()"); await ev("(q)=>window.__AV.share(q,false)", '?av_u=' + urllib.parse.quote(AD)); await pg.wait_for_timeout(700); chk('app già aperta (launchQueue): si apre la finestra', await ev(VIS, '#avOv'))
            miss = await ev("()=>{var I=window.__I18N;return document.getElementById('avOv').innerText}")
            if lang == 'en': chk('en: nessun testo italiano nella finestra', not any(x in miss for x in ('annuncio', 'Condividi', 'Incolla', 'valutat')), miss[:400])
            chk(lang + ': nessun errore', not errs, errs[:3]); await c.close()
        # senza accesso: la richiesta aspetta l'approvazione
        c, pg, errs = await ctx(b, 'it', inv=False); ev = pg.evaluate
        await entra(pg, sh(av_u=AD)); g = await ev(VIS, '#rmGate'); a = await ev(VIS, '#avOv'); chk('senza accesso: resta la pagina d’accesso, l’annuncio aspetta', g and not a and await ev("()=>!!sessionStorage.getItem('rm_share')"), (g, a))
        await ev("(i)=>localStorage.setItem('rm_inv',i)", INV); await pg.reload(); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(2500)
        chk('accesso approvato: si apre l’annuncio condiviso', await ev(VIS, '#avOv') and '646792014' in await ev("()=>document.getElementById('avU').value")); await c.close()
        # modulo spento
        c, pg, errs = await ctx(b, 'it', extra={'cu_mods': json.dumps({'av': True}), 'cu_m629': '1'}); ev = pg.evaluate
        await entra(pg, sh(av_u=AD)); chk('modulo spento: messaggio, nessuna finestra', not await ev(VIS, '#avOv') and 'Accendi' in (await ev("()=>document.getElementById('toast').textContent")), await ev("()=>document.getElementById('toast').textContent")); await c.close()
        await b.close()
    print('\n%d/%d' % (sum(OK), len(OK)))
asyncio.run(main())
