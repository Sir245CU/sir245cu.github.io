"""Web (6.44.0): «Come installarla come app» nella pagina d'accesso. Passaggi per Android, iPhone e PC, «Installa ora» quando il
browser lo permette, inglese. uso: t11.py URL"""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:300] if not c else ''))
UA = {'android': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36',
      'ios': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1',
      'samsung': 'Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36',
      'pc': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'}
async def run(p, k, lang='it'):
    b = await p.chromium.launch()
    c = await b.new_context(viewport={'width': 390, 'height': 844}, user_agent=UA[k], is_mobile=k != 'pc', has_touch=k != 'pc')
    await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang','%s')}}catch(e){}" % lang)
    pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(2500)
    vis = await pg.evaluate("()=>{var b=document.getElementById('rmInsB');return !!(b&&b.getClientRects().length)}")
    chk(k + ' ' + lang + ': link «Come installarla come app» nella pagina d’accesso', vis)
    await pg.evaluate("()=>document.getElementById('rmInsB').click()"); await pg.wait_for_timeout(400)
    t = await pg.evaluate("()=>document.getElementById('rmIns').innerText")
    exp = {'android': ('Installa app', 'Install app'), 'ios': ('Aggiungi alla schermata Home', 'Add to Home Screen'), 'samsung': ('Aggiungi pagina a', 'Add page to'), 'pc': ('Installa pagina come app', 'Install page as app')}[k]
    chk(k + ' ' + lang + ': passaggi giusti', exp[0 if lang == 'it' else 1] in t, t)
    if k == 'ios':
        chk('ios: avviso dei dati separati', ('dati suoi' if lang == 'it' else 'its own data') in t, t)
    if k == 'android':
        chk('android: «Installa ora» nascosto senza il permesso del browser', not await pg.evaluate("()=>!document.getElementById('rmInsGo').hidden"))
        await pg.evaluate("()=>{var e=new Event('beforeinstallprompt');e.prompt=function(){window.__pr=1};e.userChoice=Promise.resolve({outcome:'accepted'});window.dispatchEvent(e)}"); await pg.wait_for_timeout(200)
        chk('android: con il permesso del browser compare «Installa ora»', await pg.evaluate("()=>!document.getElementById('rmInsGo').hidden"))
        await pg.evaluate("()=>document.getElementById('rmInsGo').click()"); await pg.wait_for_timeout(200)
        chk('android: «Installa ora» apre la richiesta del browser', await pg.evaluate("()=>window.__pr===1"))
    chk(k + ' ' + lang + ': nessun errore', not errs, errs[:3])
    await b.close()
async def main():
    async with async_playwright() as p:
        for k in ('android', 'ios', 'samsung', 'pc'): await run(p, k)
        await run(p, 'ios', 'en'); await run(p, 'android', 'en')
    print('ESITO %d su %d' % (sum(OK), len(OK)))
asyncio.run(main())
