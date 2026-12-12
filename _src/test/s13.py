"""Foto delle schermate «Rese di riferimento» nella web (per il gestore), con un Firestore finto. uso: s13.py URL CARTELLA"""
import asyncio, sys, json, re, time, os
from urllib.parse import urlparse
from playwright.async_api import async_playwright
URL, OUT = (sys.argv[1], sys.argv[2]) if __name__ == '__main__' else (None, None)
INV = json.dumps({'c': 'ABCD-2345', 't': int(time.time() * 1000), 'a': '2026-11-20', 'ok': True})
SPL = "(()=>{var s=document.getElementById('spl');if(s&&!s.hidden){var b=s.querySelector('[data-splic=completa]')||s.querySelector('button');b&&b.click()}})()"
RRQ = {}
def enc(v):
    if isinstance(v, str): return {'stringValue': v}
    if isinstance(v, int): return {'integerValue': str(v)}
    if isinstance(v, float): return {'doubleValue': v}
    if isinstance(v, list): return {'arrayValue': {'values': [enc(x) for x in v]}}
    if isinstance(v, dict): return {'mapValue': {'fields': {k: enc(x) for k, x in v.items()}}}
async def ext(route):
    req = route.request; u = urlparse(req.url)
    if u.hostname in ('127.0.0.1', 'localhost'): return await route.continue_()
    if u.hostname != 'firestore.googleapis.com': return await route.abort()
    if req.method == 'GET':
        m = re.search(r'/documents/rrq/([A-Z0-9]{16})$', u.path)
        if m and m.group(1) in RRQ:
            return await route.fulfill(status=200, body=json.dumps({'fields': {k: enc(v) for k, v in RRQ[m.group(1)].items()}}), content_type='application/json')
        return await route.fulfill(status=503, body='{}', content_type='application/json')
    for w in json.loads(req.post_data)['writes']:
        nm = (w.get('update') or {}).get('name', '')
        if '/rrq/' in nm: RRQ[nm.split('/')[-1]] = {'st': 'attesa'}
    await route.fulfill(status=200, body='{}', content_type='application/json')
ROWS = [{'n': 1, 's': 1.5, 'g': 13.4, 'r': 58}, {'n': 1, 's': 2.5, 'g': 22.4, 'r': 62}, {'n': 1, 's': 4, 'g': 35.6, 'r': 68}, {'n': 3, 's': 2.5, 'g': 64, 'r': 41}]
async def run(p, w, h, mob, tag):
    b = await p.chromium.launch()
    c = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mob, has_touch=mob, locale='it-IT', device_scale_factor=2 if mob else 1)
    await c.route('**/*', ext)
    await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang','it');localStorage.setItem('rm_inv',%r);localStorage.setItem('rm_st','{}');localStorage.setItem('cu_xintro','1');localStorage.setItem('cu_rese','[{\"c\":{\"n\":1,\"s\":2.5},\"g\":21.5,\"t\":%d}]')}}catch(e){}" % (INV, int(time.time() * 1000) - 864e5))
    pg = await c.new_page(); ev = pg.evaluate
    await pg.goto(URL); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(800)
    await ev("()=>window.__MR.open()"); await pg.wait_for_timeout(500)
    await ev("()=>(document.getElementById('rrqE')||document.getElementById('rrqOpen')).scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
    await pg.screenshot(path=f'{OUT}/{tag}-1-le-mie-rese.png')
    await ev("()=>document.getElementById('rrqOpen').click()"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f'{OUT}/{tag}-2-note-e-richiesta.png')
    await ev("()=>document.getElementById('rrqAcc').click()"); await ev("()=>document.getElementById('rrqAsk').click()"); await pg.wait_for_timeout(1200)
    await pg.screenshot(path=f'{OUT}/{tag}-3-in-attesa.png')
    rid = list(RRQ)[-1]; RRQ[rid] = {'st': 'ok', 'v': 1, 'nt': 'Misurate su cavi FG16OR16', 'rese': ROWS}
    await ev("()=>document.getElementById('rrqCk').click()"); await pg.wait_for_timeout(1200)
    await ev("()=>{var b=document.getElementById('rrqBd');b.scrollTop=b.scrollHeight}"); await pg.wait_for_timeout(300)
    await pg.screenshot(path=f'{OUT}/{tag}-4-autorizzata.png')
    await ev("()=>document.getElementById('rrqAcc').click()"); await ev("()=>document.getElementById('rrqImp').click()"); await pg.wait_for_timeout(700)
    await pg.screenshot(path=f'{OUT}/{tag}-5-importate.png')
    await b.close()
async def main():
    async with async_playwright() as p:
        await run(p, 390, 844, True, 'telefono')
        await run(p, 1280, 860, False, 'pc')
if __name__ == '__main__':
    asyncio.run(main())
