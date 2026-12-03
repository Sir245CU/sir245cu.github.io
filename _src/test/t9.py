"""Web 1.11.1 (6.42.2): Importa i cavi con uno screenshot nella web (senza AI).
Messaggio chiaro con File, Incolla (evento e tasto) e PDF scansionato, in italiano, inglese e veneto;
«solo su claude.ai» su Scritta sul cavo; Aiuto, Guida e nota dei formati; testo incollato letto senza AI.
uso: t9.py URL [CARTELLA_FILE]   (di solito test/w52, con shot.png e scan.pdf)"""
import asyncio, sys, json, time, base64
from playwright.async_api import async_playwright
import os
URL = sys.argv[1]; DIRF = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'w52')
INV = json.dumps({'c': 'ABCD-2345', 't': int(time.time() * 1000), 'a': '2026-11-20', 'ok': True})
SPL = "(()=>{var s=document.getElementById('spl');if(s&&!s.hidden){var b=s.querySelector('[data-splic=completa]')||s.querySelector('button');b&&b.click()}})()"
MSG = {'it': 'Nella versione web non c’è l’AI, quindi immagini e PDF scansionati non si leggono.',
       'en': 'The web version has no AI, so images and scanned PDFs can’t be read.',
       'vec': 'Ne ła version web no ghe xe l’AI, cuindi imàjini e PDF scansionài no i se leze.'}
PDF = {'it': 'Nel PDF non trovo una tabella di testo leggibile.', 'en': 'I can’t find a readable text table in the PDF.', 'vec': 'Inte’l PDF no cato na tabèła de testo łejìbiłe.'}
OK = []
def chk(n, c, x=''):
    OK.append(bool(c)); print(('  ok  ' if c else '  !!  ') + n + (' — ' + str(x)[:300] if not c else ''))
PNG = base64.b64encode(open(DIRF + '/shot.png', 'rb').read()).decode()
async def run(p, lang):
    b = await p.chromium.launch()
    c = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='it-IT')
    async def route(r):
        if r.request.url.startswith(URL): return await r.continue_()
        return await r.abort()
    await c.route('**/*', route)
    await c.add_init_script("try{if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');localStorage.setItem('cu_lang','%s');localStorage.setItem('rm_inv',%r);localStorage.setItem('rm_st','{}');localStorage.setItem('cu_xintro','1')}}catch(e){}" % (lang, INV))
    pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); ev = pg.evaluate
    await pg.goto(URL); await pg.wait_for_timeout(2500); await ev(SPL); await pg.wait_for_timeout(800)
    # conta le richieste di lettura con l'AI (sample)
    await ev("()=>{window.__SAMN=0;var C=window.claude,u=C.use;C.use=function(n){if(n==='sample')window.__SAMN++;return u.apply(C,arguments)}}")
    async def imp():
        await ev("()=>{var o=document.getElementById('imOv');if(o.hidden)window.__GO('imp')}"); await pg.wait_for_timeout(700)
    async def back():
        await ev("()=>{var b=document.getElementById('imStop');if(b&&b.offsetParent)b.click()}"); await pg.wait_for_timeout(200)
    async def summ():
        for i in range(40):
            await pg.wait_for_timeout(250)
            t = await ev("()=>document.getElementById('imSum').innerText")
            if t and '…' not in t[-2:]: return t
        return t
    await imp()
    # «solo su claude.ai» su Scritta sul cavo
    lab = await ev("()=>{var e=document.getElementById('imCabT');return e?[e.classList.contains('rmAiB'),e.getAttribute('data-rmai')]:null}")
    chk(lang + ': Scritta sul cavo con l’etichetta «solo su claude.ai»', lab and lab[0] and lab[1], lab)
    # nota «Formati e colonne accettati»
    li = await ev("()=>{var L=document.querySelectorAll('#imOv details.note li');for(var i=0;i<L.length;i++)if(/Sorgenti|Sources|Sorxenti/.test(L[i].textContent))return L[i].textContent;return ''}")
    chk(lang + ': nota dei formati senza «lette da Claude», tradotta', li and 'Claude:' not in li and 'claude.ai' in li and li.startswith({'it':'Sorgenti','en':'Sources','vec':'Sorxenti'}[lang]), li)
    # Aiuto di Importa
    await ev("()=>{var b=document.querySelector('#imOv [data-help]');b&&b.click()}"); await pg.wait_for_timeout(500)
    h = await ev("()=>document.getElementById('hpOv').innerText")
    chk(lang + ': Aiuto di Importa con la nota della web, tradotta', {'it':'Nella versione web','en':'In the web version','vec':'Ne ła version web'}[lang] in h and 'claude.ai' in h, h[:500])
    await ev("()=>{var x=document.querySelector('#hpOv .x,#hpOv [data-x],#hpX');x&&x.click()}")
    # File con un'immagine
    await pg.set_input_files('#imInp', DIRF + '/shot.png'); t = await summ()
    chk(lang + ': File con uno screenshot → messaggio chiaro', MSG[lang] in t and 'sample' not in t, t)
    # Incolla (evento) con un'immagine
    await back(); await imp()
    await ev("""(b64)=>{var by=Uint8Array.from(atob(b64),function(c){return c.charCodeAt(0)});var f=new File([by],'shot.png',{type:'image/png'});var dt=new DataTransfer();dt.items.add(f);
      document.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true}))}""", PNG); t = await summ()
    chk(lang + ': Incolla (Ctrl+V) uno screenshot → messaggio chiaro', MSG[lang] in t, t)
    # tasto Incolla con un'immagine negli appunti
    await back(); await imp()
    await ev("""(b64)=>{var by=Uint8Array.from(atob(b64),function(c){return c.charCodeAt(0)});var bl=new Blob([by],{type:'image/png'});
      Object.defineProperty(navigator,'clipboard',{configurable:true,value:{read:async function(){return [{types:['image/png'],getType:async function(){return bl}}]},readText:async function(){return ''}}});
      document.getElementById('imPaste').click()}""", PNG); t = await summ()
    chk(lang + ': tasto Incolla con uno screenshot → messaggio chiaro', MSG[lang] in t, t)
    # PDF scansionato
    await back(); await imp()
    await pg.set_input_files('#imInp', DIRF + '/scan.pdf'); t = await summ()
    chk(lang + ': PDF scansionato → messaggio chiaro', PDF[lang] in t and MSG[lang] in t, t)
    # testo copiato da uno screenshot e incollato: si legge senza AI
    await back(); await imp()
    n0 = await ev("()=>window.__SAMN")
    TXT = 'FG16OR16 5x6 26 m 3,20 €/m\nFG16OR16 3G2,5 50 m 1,10 €/m\nCavo 4x16 30 m 4,50 €/m'
    await ev("""(t)=>{var dt=new DataTransfer();dt.setData('text/plain',t);document.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true}))}""", TXT)
    await pg.wait_for_timeout(1500)
    r = await ev("()=>({n:document.querySelectorAll('#imList li').length,go:!document.getElementById('imGo').disabled,s:window.__SAMN,t:document.getElementById('imList').innerText.slice(0,300)})")
    chk(lang + ': testo incollato → 3 cavi letti, senza AI', r['n'] == 3 and r['go'] and r['s'] == n0, r)
    # Guida (dati)
    g = await ev("()=>{var o={};window.__HLP.G.forEach(function(it){if(it.t==='Foto o screenshot'||it.t==='Cattura a scorrimento')o[it.t]=it.h});return o}")
    chk(lang + ': Guida «Foto o screenshot» e «Cattura a scorrimento» con la nota della web', 'solo nella versione su claude.ai' in g.get('Cattura a scorrimento', '') and 'Lens' in g.get('Foto o screenshot', ''), g)
    chk(lang + ': nessun errore', not errs, errs)
    await b.close()
async def main():
    async with async_playwright() as p:
        for lang in ('it', 'en', 'vec'):
            await run(p, lang)
    print('ESITO %d su %d' % (sum(OK), len(OK)))
asyncio.run(main())
