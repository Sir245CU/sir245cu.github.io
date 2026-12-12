"""Foto 6.45.2 nella web (Firestore finto): prima schermata con il tasto «Richiedi la tabella», note, richiesta inviata,
Le mie rese con il tasto accanto a «Compila la tabella». uso: s59.py URL CARTELLA"""
import asyncio, sys, time
from playwright.async_api import async_playwright
from s13 import ext, RRQ, INV, SPL, ROWS
URL, OUT = sys.argv[1], sys.argv[2]
async def run(p, w, h, mob, lg, tag):
    b = await p.chromium.launch()
    c = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mob, has_touch=mob, locale='it-IT', device_scale_factor=2 if mob else 1)
    await c.route('**/*', ext)
    await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang',%r);localStorage.setItem('rm_inv',%r);localStorage.setItem('rm_st','{}');localStorage.setItem('cu_xintro','1')}}catch(e){}" % (lg, INV))
    pg = await c.new_page(); ev = pg.evaluate
    await pg.goto(URL); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(900)
    await ev("()=>window.scrollTo(0,0)"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=f'{OUT}/{tag}-1-prima-schermata.png')
    await ev("()=>document.getElementById('rftHiR').click()"); await pg.wait_for_timeout(700)
    await pg.screenshot(path=f'{OUT}/{tag}-2-note.png')
    await ev("()=>document.getElementById('rrqAcc').click()"); await ev("()=>document.getElementById('rrqAsk').click()"); await pg.wait_for_timeout(1200)
    await ev("()=>document.getElementById('rrqX').click()"); await pg.wait_for_timeout(400)
    await ev("()=>window.scrollTo(0,0)"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=f'{OUT}/{tag}-3-richiesta-inviata.png')
    await ev("()=>window.__MR.open()"); await pg.wait_for_timeout(600)
    await ev("()=>document.getElementById('rrqOpen').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
    await pg.screenshot(path=f'{OUT}/{tag}-4-le-mie-rese.png')
    vis = await ev("()=>[!document.getElementById('rftHiR').hidden,document.getElementById('rrqOpen').textContent]")
    print(tag, vis)
    await b.close()
async def main():
    async with async_playwright() as p:
        for lg in ('it', 'en', 'vec'):
            for w in (360, 390):
                RRQ.clear()
                await run(p, w, 800 if w == 360 else 844, True, lg, f'{lg}-{w}')
        RRQ.clear(); await run(p, 1280, 860, False, 'it', 'it-pc')
asyncio.run(main())
