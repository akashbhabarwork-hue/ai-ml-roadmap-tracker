// In-memory stand-in for src/db.js, with the same calls, used by the Node tests.
const stores = new Map();
export const storeNames = ["kv", "notes", "projects", "recordings", "plans", "pages", "files", "snippets"];
for (const s of storeNames) stores.set(s, new Map());
const keyOf = (store, value, key) => (store === "kv" ? key : value.id);
export async function put(store, value, key) { stores.get(store).set(keyOf(store, value, key), { ...value }); }
export async function get(store, key) { const v = stores.get(store).get(key); return v === undefined ? undefined : { ...v }; }
export async function getAll(store) { return [...stores.get(store).values()].map((v) => ({ ...v })); }
export async function remove(store, key) { stores.get(store).delete(key); }
export async function clear(store) { stores.get(store).clear(); }
export const onChange = () => {};
