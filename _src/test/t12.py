"""Web (6.45.0): area riservata con Firebase finto (test/fakefb): logo, installabile solo dopo l'accesso del gestore,
numero delle richieste nel titolo, tabella delle rese di riferimento (dal file della copia di sicurezza o incollata, solo tipo,
sezione, g/m e %), autorizza/rifiuta/ritira/elimina le richieste, invio della versione nuova, parti che non si caricano.
uso: t12.py CARTELLA_DIST   (costruisce una copia con admin.min.js finto e la serve su 127.0.0.1:8772)"""
import asyncio, sys, json, os, shutil, subprocess, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(HERE)
DIST = os.path.abspath(sys.argv[1]); TMP = '/tmp/w12'; PORT = 8772; URL = 'http://127.0.0.1:%d/' % PORT
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:300] if not c else ''))
shutil.rmtree(TMP, ignore_errors=True); shutil.copytree(DIST, TMP)
subprocess.run(['npx', 'esbuild', 'src/admin.js', '--bundle', '--format=iife', '--target=es2019', '--log-level=warning',
                '--alias:firebase/app=./test/fakefb/app.js', '--alias:firebase/auth=./test/fakefb/auth.js',
                '--alias:firebase/firestore/lite=./test/fakefb/firestore.js', '--outfile=' + TMP + '/admin.min.js'], cwd=WEB, check=True)
srv = subprocess.Popen([sys.executable, os.path.join(HERE, 'serve.py'), TMP, str(PORT)]); time.sleep(0.8)
OWN = 'gestore@example.org'
NOW = int(time.time() * 1000)
def ts(ms): return "new (window.__TS)(%d)" % ms
SEED = """window.__FOWNER=%r;window.__FDB={requests:{AAAAAAAAAAAAAAAA:{st:'attesa'}},
 rrq:{QWERTYUIOPASDFGH:{st:'attesa'},ZXCVBNMLKJHGFDSA:{st:'ok',v:1,nt:'',rese:[{n:1,s:2.5,g:22}]},PPPPPPPPPPPPPPPP:{st:'no'}},
 access:{config:{auto:false,open:true}},codes:{},stats:{}};""" % OWN
BACKUP = {'app': 'Ramometro', 'v': 1, 'ver': '6.45.0', 'at': NOW, 'ls': {'cu_rese': json.dumps([
    {'c': {'n': 1, 's': 2.5}, 'g': 22.4, 'r': 41, 'n': 'cantiere di Mestre', 't': 2000, 'ng': 3},
    {'c': {'n': 1, 's': 2.5}, 'g': 21, 't': 1000},
    {'c': {'n': 4, 's': 6}, 'g': 240, 't': 1500},
    {'n': 'senza sezione', 'g': 30, 't': 1}]), 'cu_lang': 'it'}, 'hist': []}

async def page(b, user, deny=None, w=390, h=844, mobile=True):
    c = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile, locale='it-IT')
    ext = []
    async def route(r):
        if r.request.url.startswith(URL): return await r.continue_()
        ext.append(r.request.url); return await r.abort()
    await c.route('**/*', route)
    await c.add_init_script(SEED + "window.__FUSER=%s;window.__FDENY=%s;" % (json.dumps(user), json.dumps(deny or [])))
    pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL + 'admin.html'); await pg.wait_for_timeout(700)
    return c, pg, errs, ext

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # prima dell'accesso
        c, pg, errs, ext = await page(b, OWN); ev = pg.evaluate
        chk('robots noindex,nofollow', await ev("()=>document.querySelector('meta[name=robots]').content") == 'noindex,nofollow')
        chk('logo dell’area riservata nell’intestazione', await ev("()=>{var i=document.querySelector('header .alogo');return !!(i&&i.complete&&i.naturalWidth>100)}"))
        chk('prima dell’accesso: nessun manifest, niente «Installa»', await ev("()=>!document.querySelector('link[rel=manifest]')&&document.getElementById('inst').hidden&&document.getElementById('instN').hidden"))
        await ev("()=>{var e=new Event('beforeinstallprompt');e.prompt=function(){window.__pr=(window.__pr||0)+1};e.userChoice=Promise.resolve({outcome:'accepted'});window.dispatchEvent(e)}")
        await pg.wait_for_timeout(100)
        chk('… anche se il browser permette l’installazione', await ev("()=>document.getElementById('inst').hidden"))
        for f in ['admin.webmanifest', 'icons/admin-192.png', 'icons/admin-512.png', 'icons/admin-512m.png', 'icons/admin-180.png']:
            st = await ev("(u)=>fetch(u).then(function(r){return r.status})", URL + f)
            chk('file %s' % f, st == 200, st)
        man = await ev("()=>fetch('admin.webmanifest').then(function(r){return r.json()})")
        chk('manifest: id «admin», nome, ambito solo admin.html, icona maskable', man['id'] == 'admin' and man['scope'] == 'admin.html' and 'Area riservata' in man['name'] and any(i.get('purpose') == 'maskable' for i in man['icons']), man)
        # accesso del gestore
        await pg.click('#in'); await pg.wait_for_timeout(600)
        chk('gestore: area visibile', await ev("()=>!document.getElementById('app').hidden"))
        chk('manifest aggiunto solo ora', await ev("()=>{var l=document.querySelector('link[rel=manifest]');return !!l&&l.getAttribute('href')==='admin.webmanifest'}"))
        chk('«Installa l’area riservata» (il browser lo permette)', await ev("()=>!document.getElementById('inst').hidden"))
        await pg.click('#inst'); await pg.wait_for_timeout(200)
        chk('… e apre la richiesta del browser', await ev("()=>window.__pr") == 1)
        chk('dopo: il tasto sparisce, restano le istruzioni', await ev("()=>document.getElementById('inst').hidden&&!document.getElementById('instN').hidden"))
        chk('titolo con le richieste in attesa: 1 accesso + 1 rese = (2)', (await ev("()=>document.title")).startswith('(2) '), await ev("()=>document.title"))
        t = await ev("()=>document.getElementById('rrqPend').innerText")
        chk('richiesta delle rese in attesa con il codice QWE-RTY', 'QWE-RTY' in t, t)
        chk('senza tabella non si può autorizzare', await ev("()=>document.querySelector('#rrqPend button[data-q=ok]').disabled"))
        chk('«Carica una tabella nuova» aperto se non c’è la tabella', await ev("()=>document.getElementById('rifEd').open"))
        # tabella incollata
        await pg.fill('#rifTx', 'Tipo;Sezione;g/m;%\n1;2,5;22,3;41\n3x2,5;64;\n9;2,5;1;1\n1;3;5;5\n1;1,5;13,4;\n2;4;abc;'); await pg.click('#rifPrev'); await pg.wait_for_timeout(200)
        t = await ev("()=>document.getElementById('rifPv').innerText")
        chk('anteprima incollata: 3 sezioni, 4 valori, versione 1 (righe sbagliate scartate)', '3 sezioni, 4 valori' in t and 'versione 1' in t, t[:200])
        await pg.click('#rifSave'); await pg.wait_for_timeout(300)
        R = await ev("()=>window.__FDB.rese.rif")
        chk('salvata la versione 1', R and R['v'] == 1 and len(R['rese']) == 3, R)
        # dal file della copia di sicurezza
        await ev("()=>{document.getElementById('rifEd').open=true}")
        await pg.set_input_files('#rifFile', files=[{'name': 'Ramometro-copia.json', 'mimeType': 'application/json', 'buffer': json.dumps(BACKUP).encode()}]); await pg.wait_for_timeout(400)
        t = await ev("()=>document.getElementById('rifPv').innerText")
        chk('dal file: 2 sezioni (una per sezione, la più recente), versione 2', '2 sezioni, 3 valori' in t and 'versione 2' in t, t[:200])
        await pg.fill('#rifNt', 'Misurate su cavi FG16'); await pg.click('#rifSave'); await pg.wait_for_timeout(300)
        R = await ev("()=>window.__FDB.rese.rif")
        keys = set(k for x in R['rese'] for k in x)
        chk('versione 2 con la nota; solo tipo, sezione, g/m e % (niente note, date, prove)', R['v'] == 2 and R['nt'] == 'Misurate su cavi FG16' and keys <= {'n', 's', 'g', 'r'} and all(isinstance(x['n'], int) for x in R['rese']), R)
        chk('1x2,5 = la riga più recente (22,4 g/m, 41 %)', any(x['n'] == 1 and x['s'] == 2.5 and x['g'] == 22.4 and x['r'] == 41 for x in R['rese']), R['rese'])
        # autorizza
        await ev("()=>document.querySelector('#rrqPend button[data-q=ok]').click()"); await pg.wait_for_timeout(300)
        Q = await ev("()=>window.__FDB.rrq.QWERTYUIOPASDFGH")
        chk('Autorizza: la tabella (versione 2, nota) è copiata nella richiesta', Q['st'] == 'ok' and Q['v'] == 2 and Q['nt'] == 'Misurate su cavi FG16' and len(Q['rese']) == 2 and 'dec' in Q, Q)
        chk('titolo: (1)', (await ev("()=>document.title")).startswith('(1) '), await ev("()=>document.title"))
        chk('«Invia la versione 2 agli autorizzati (1)» per chi ha la 1', await ev("()=>{var b=document.getElementById('rrqPush');return !b.hidden&&/versione 2 agli autorizzati \\(1\\)/.test(b.textContent)}"))
        await pg.click('#rrqPush'); await pg.wait_for_timeout(300)
        Z = await ev("()=>window.__FDB.rrq.ZXCVBNMLKJHGFDSA")
        chk('inviata: l’altra richiesta ha la versione 2', Z['v'] == 2 and len(Z['rese']) == 2 and await ev("()=>document.getElementById('rrqPush').hidden"), Z)
        await ev("()=>[].filter.call(document.querySelectorAll('#rrqOk tr'),function(r){return /ZXC-VBN/.test(r.textContent)})[0].querySelector('button[data-q=rev]').click()"); await pg.wait_for_timeout(300)
        Z = await ev("()=>window.__FDB.rrq.ZXCVBNMLKJHGFDSA")
        chk('Ritira: stato «rev» e tabella tolta dalla richiesta', Z['st'] == 'rev' and 'rese' not in Z and 'v' not in Z, Z)
        await ev("()=>document.querySelector('#rrqNo button[data-q=del]').click()"); await pg.wait_for_timeout(200)
        chk('Elimina chiede un secondo tocco', len(await ev("()=>Object.keys(window.__FDB.rrq)")) == 3)
        await ev("()=>document.querySelector('#rrqNo button[data-q=del]').click()"); await pg.wait_for_timeout(300)
        chk('… poi elimina', len(await ev("()=>Object.keys(window.__FDB.rrq)")) == 2)
        await pg.screenshot(path='/tmp/w12_phone.png', full_page=True)
        await pg.click('#out'); await pg.wait_for_timeout(400)
        chk('Esci: manifest tolto, titolo senza numero', await ev("()=>!document.querySelector('link[rel=manifest]')&&document.title==='Area riservata · Ramometro'&&document.getElementById('instN').hidden"))
        chk('nessuna richiesta fuori dal sito', not ext, ext[:3])
        chk('nessun errore', not errs, errs[:3])
        await c.close()
        # un altro account
        c, pg, errs, ext = await page(b, 'altro@example.org'); ev = pg.evaluate
        await pg.click('#in'); await pg.wait_for_timeout(600)
        chk('altro account: area nascosta, «Accesso riservato», nessun manifest', await ev("()=>document.getElementById('app').hidden&&/riservato/.test(document.getElementById('msg').textContent)&&!document.querySelector('link[rel=manifest]')"))
        await c.close()
        # regole non ancora aggiornate: il resto si vede lo stesso
        c, pg, errs, ext = await page(b, OWN, ['rrq', 'rese'], 1280, 900, False); ev = pg.evaluate
        await pg.click('#in'); await pg.wait_for_timeout(700)
        m = await ev("()=>document.getElementById('msg').textContent")
        chk('regole vecchie: area visibile, messaggio su cosa non si è caricato', await ev("()=>!document.getElementById('app').hidden") and 'tabella delle rese' in m and 'regole del database' in m, m)
        chk('… accessi e codici funzionano', 'AAA-AAA' in await ev("()=>document.getElementById('pend').innerText"))
        await pg.screenshot(path='/tmp/w12_pc.png', full_page=True)
        chk('PC: nessun errore', not errs, errs[:3])
        await c.close()
        await b.close()
    srv.terminate()
    print('ESITO %d su %d' % (sum(OK), len(OK)))
asyncio.run(main())
