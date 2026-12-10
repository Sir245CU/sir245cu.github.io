// finto firebase/firestore/lite: database in window.__FDB, permesso solo per window.__FOWNER; window.__FDENY = ['rrq', …] per simulare regole vecchie
const DEL = { __del: 1 };
export class Timestamp {
  constructor(ms) { this.ms = ms; }
  static now() { return new Timestamp(Date.now()); }
  static fromDate(d) { return new Timestamp(d.getTime()); }
  toMillis() { return this.ms; }
  toDate() { return new Date(this.ms); }
}
const DB = () => (window.__FDB = window.__FDB || {});
const own = () => !!(window.__FOWNER && window.__FUSER === window.__FOWNER);
function deny(col) { if (!own() || (window.__FDENY || []).includes(col)) { const e = new Error('Missing or insufficient permissions.'); e.code = 'permission-denied'; throw e; } }
const cpy = v => v instanceof Timestamp ? v : Array.isArray(v) ? v.map(cpy) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, cpy(x)])) : v;
export function getFirestore() { return {}; }
export function collection(db, col) { return { col }; }
export function doc(db, col, id) { return { col, id }; }
export function deleteField() { return DEL; }
export async function getDoc(r) { deny(r.col); const c = DB()[r.col] || {}, d = c[r.id]; return { id: r.id, exists: () => !!d, data: () => cpy(d) }; }
export async function getDocs(r) { deny(r.col); const c = DB()[r.col] || {}; return { docs: Object.keys(c).map(id => ({ id, data: () => cpy(c[id]) })) }; }
export async function setDoc(r, v) { deny(r.col); (DB()[r.col] = DB()[r.col] || {})[r.id] = cpy(v); (window.__FLOG = window.__FLOG || []).push(['set', r.col, r.id]); }
export async function updateDoc(r, v) { deny(r.col); const c = DB()[r.col] || {}; if (!c[r.id]) { const e = new Error('No document to update'); e.code = 'not-found'; throw e; }
  for (const [k, x] of Object.entries(v)) { if (x === DEL) delete c[r.id][k]; else c[r.id][k] = cpy(x); } (window.__FLOG = window.__FLOG || []).push(['update', r.col, r.id, Object.keys(v)]); }
export async function deleteDoc(r) { deny(r.col); const c = DB()[r.col] || {}; delete c[r.id]; (window.__FLOG = window.__FLOG || []).push(['delete', r.col, r.id]); }
