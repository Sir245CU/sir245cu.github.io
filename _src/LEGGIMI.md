# Sorgenti della versione web di Ramometro

- `build.py`: dalla versione di produzione su claude.ai (`src/prod.html`, non incluso) al sito. Uso: `python3 build.py src/prod.html dist firebase-config.json`.
- `src/shim.js`: strato web (dati sul dispositivo, accesso su richiesta o codice, statistiche anonime, Privacy e avvertenze).
- `src/admin.js`, `src/admin.html`: area riservata (accesso, richieste, rese di riferimento, codici, statistiche). Dalla 1.12.0 il logo è in `src/adm/` (copiato in `icons/admin-*.png`) e `build.py` scrive `admin.webmanifest`, che la pagina collega solo dopo l'accesso del gestore.
- `src/pages.py`: testi di Informativa privacy e Avvertenze d'uso.
- `test/`: prove con Firestore finto (`t2.py` app, `t3.py` area riservata).
- Pacchetti npm: esbuild, firebase, @fontsource/ibm-plex-sans, @fontsource/ibm-plex-sans-condensed, @fontsource/archivo-black, pdfjs-dist@3.11.174, xlsx@0.18.5.
- `tools/mercato.py` e `tools/estrai_data.js`: dati di mercato. `build.py` scrive `data/base.json` (i dati incorporati nell'app); l'automazione `.github/workflows/mercato.yml` (giorni feriali, 7:41 e 17:41) legge borsa LME (Westmetall), cambio (BCE tramite Frankfurter) e titoli delle notizie (MINING.COM) e scrive `data/market.json`, che l'app legge all'apertura. Nessun dato personale, nessuna AI.
- `test/t4.py`: prove di borsa e notizie aggiornate, avvisi all'apertura, etichette «solo su claude.ai», pagina Avvisi della web.
- Prove della 1.12.0: `test/t10.py` (Immagine accanto ai dati), `test/t11.py` («Come installarla come app»), `test/t12.py CARTELLA_DIST` (area riservata con Firebase finto in `test/fakefb/`, costruita con `esbuild --alias`), `test/t13.py URL` (rese di riferimento con un Firestore finto che applica le regole), `test/s13.py URL CARTELLA` (foto delle schermate).
- Prove della 1.19.0: `test/t16.py CARTELLA_DIST` («Condividi › Ramometro» e Annunci valutati: `share_target` nel manifest, il link non va in rete, senza rete, accesso non ancora approvato, modulo spento).
- Le regole del database sono nella console Firebase (copia nel progetto Claude: `claude/ramometro-web-firestore.rules`). Non vanno messe qui: il repository è pubblico.
