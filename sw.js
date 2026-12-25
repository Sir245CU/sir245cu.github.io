const C='rm-4a22d5572e';const F=["./", "index.html", "manifest.json", "privacy.html", "avvertenze.html", "fonts/fonts.css", "icons/icon-192x192.png", "icons/icon-512x512.png"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin||/\/admin[^/]*$/.test(u.pathname))return;
const d=r.mode==='navigate'||/(\/|\.html|version\.json)$/.test(u.pathname);
const q=/[?&]av_[utx]=/.test(u.search),h=q?u.origin+u.pathname:u.href,k=q?h:r; /* annuncio da Condividi: il link non va in rete */
e.respondWith(fetch(d?new Request(h,{cache:'no-cache',credentials:'same-origin'}):r).then(x=>{if(x.ok){const y=x.clone();caches.open(C).then(c=>c.put(k,y))}return x}).catch(()=>caches.match(k).then(x=>x||caches.match('index.html'))))});
