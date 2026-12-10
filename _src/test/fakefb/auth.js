// finto firebase/auth: l'utente si sceglie con window.__FUSER (email) prima di toccare «Accedi con Google»
const L = [];
let cur = null;
const fire = () => L.forEach(f => { try { f(cur); } catch (e) { console.error(e); } });
export function getAuth() { return {}; }
export class GoogleAuthProvider {}
export async function signInWithPopup() { cur = { email: window.__FUSER || 'gestore@example.org' }; setTimeout(fire, 0); return { user: cur }; }
export async function signInWithRedirect() { return signInWithPopup(); }
export async function getRedirectResult() { return null; }
export function onAuthStateChanged(a, f) { L.push(f); setTimeout(() => f(cur), 0); return () => {}; }
export async function signOut() { cur = null; setTimeout(fire, 0); }
