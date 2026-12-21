"""Web: «Azzera l'app» (6.50.2). Storico, rese, impostazioni e i dati del «cloud» del dispositivo (IndexedDB rm-local)
devono sparire; l'accesso resta; dopo la ricarica si riparte dalla scelta della lingua. uso: t15.py URL"""
import asyncio, sys, json, time
from playwright.async_api import async_playwright
URL = sys.argv[1]
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:400] if not c else ''))
INV = json.dumps({'c': 'ABCD-2345', 't': int(time.time() * 1000), 'a': '2026-11-20', 'ok': True})
SPL = "(()=>{var s=document.getElementById('spl');if(s&&!s.hidden){var b=s.querySelector('[data-splic=completa]')||s.querySelector('button');b&&b.click()}})()"
IDB = """()=>new Promise(function(res){try{var r=indexedDB.open('rm-local',1);r.onupgradeneeded=function(){r.result.createObjectStore('docs')};
  r.onsuccess=function(){var db=r.result;try{var tx=db.transaction('docs','readonly'),st=tx.objectStore('docs'),o={},q=st.openCursor();
  q.onsuccess=function(){var c=q.result;if(c){o[c.key]=c.value;c.continue()}else{db.close();res(o)}};q.onerror=function(){db.close();res({err:1})}}catch(e){db.close();res({err:String(e)})}};
  r.onerror=function(){res({err:'open'})}}catch(e){res({err:String(e)})}})"""
ST = """()=>{var a=[];for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);if(k.indexOf('cu_')===0)a.push(k)}
  var h=-1;try{h=window.__CU.hist().length}catch(e){}return{keys:a.length,lang:localStorage.getItem('cu_lang'),rese:localStorage.getItem('cu_rese'),inv:!!localStorage.getItem('rm_inv'),hist:h,
  lg:!!(document.getElementById('lgFirst')&&!document.getElementById('lgFirst').hidden)}}"""
def nstor(o):
    n = 0
    for k, v in o.items():
        if isinstance(v, dict) and k.endswith('/storico'): n += len(v.get('items') or [])
    return n

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (390, 1280):
            c = await b.new_context(viewport={'width': w, 'height': 844}, is_mobile=w < 600, has_touch=w < 600, locale='it-IT')
            async def route(r):
                if r.request.url.startswith(URL): return await r.continue_()
                return await r.abort()
            await c.route('**/*', route)
            await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang','it');localStorage.setItem('rm_inv',%r);localStorage.setItem('rm_st','{}');localStorage.setItem('cu_rese',%r)}}catch(e){}"
                                    % (INV, json.dumps([{'c': {'n': 1, 's': 2.5}, 'g': 22.4, 'r': 62, 't': 1}])))
            pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            loads = []; pg.on('load', lambda: loads.append(1))
            await pg.goto(URL); await pg.wait_for_timeout(2500); ev = pg.evaluate
            await ev(SPL); await pg.wait_for_timeout(600)
            await ev("()=>window.__GO('ex')"); await pg.wait_for_timeout(1000)
            await ev("()=>{var b=document.getElementById('sv1');b&&b.click()}"); await pg.wait_for_timeout(3500)
            s0 = await ev(ST); d0 = await ev(IDB)
            chk('%d px: prima: un calcolo nello storico, rese salvate' % w, s0['hist'] >= 1 and s0['rese'], (s0, list(d0)[:6]))
            await ev("()=>window.__AZ.open()"); await pg.wait_for_timeout(600)
            await pg.fill('#azW', 'AZZERA'); await pg.dispatch_event('#azW', 'input')
            await ev("()=>document.getElementById('azGo').click()")
            for _ in range(20):
                await pg.wait_for_timeout(500)
                try:
                    if len(loads) >= 2 and (await ev("()=>document.readyState")) == 'complete': break
                except Exception: pass
            await pg.wait_for_timeout(2500)
            s1 = await ev(ST); d1 = await ev(IDB)
            chk('%d px: dopo la ricarica: scelta della lingua, come la prima volta' % w, s1['lg'] and s1['lang'] is None, s1)
            chk('%d px: rese e impostazioni cancellate' % w, s1['rese'] is None, s1)
            chk('%d px: storico vuoto anche nel «cloud» del dispositivo (rm-local)' % w, nstor(d1) == 0, {k: (v if not isinstance(v, dict) else list(v)[:5]) for k, v in d1.items()})
            chk('%d px: accesso alla web tenuto' % w, s1['inv'])
            await ev("()=>{var b=document.querySelector('#lgFirst [data-lgf=it]');b&&b.click()}"); await pg.wait_for_timeout(2500)
            await ev(SPL); await pg.wait_for_timeout(800)
            s2 = await ev(ST)
            chk('%d px: scelta la lingua, storico vuoto e niente rese' % w, s2['hist'] == 0 and s2['rese'] is None, s2)
            await pg.reload(); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(600)
            s3 = await ev(ST)
            chk('%d px: riaprendo l’app i dati non tornano' % w, s3['hist'] == 0 and s3['rese'] is None and not s3['lg'], s3)
            # dopo l'azzeramento l'app si usa di nuovo: un calcolo nuovo resta salvato anche ricaricando due volte
            await ev("()=>window.__GO('ex')"); await pg.wait_for_timeout(1000)
            await ev("()=>{var b=document.getElementById('sv1');b&&b.click()}"); await pg.wait_for_timeout(3500)
            for _ in range(2):
                await pg.reload(); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(800)
            s4 = await ev(ST); d4 = await ev(IDB)
            chk('%d px: un calcolo nuovo resta dopo due ricariche (anche nel «cloud» del dispositivo)' % w, s4['hist'] >= 1 and nstor(d4) >= 1 and not s4['lg'], (s4, nstor(d4)))
            chk('%d px: nessun errore' % w, not errs, errs[:3])
            await c.close()
        await b.close()
    print('ESITO %d su %d' % (sum(OK), len(OK)))
asyncio.run(main())
