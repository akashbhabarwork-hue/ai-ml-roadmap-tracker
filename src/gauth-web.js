// Google sign-in for the web version, with Google Identity Services (the "token model").
// The app asks only for the drive.file scope, so it sees just the files it made in Drive.
// The access token lasts about an hour. It is kept for this browser tab only (sessionStorage),
// never in IndexedDB, a backup file or Drive.
const GIS_SRC = "https://accounts.google.com/gsi/client";
const SCOPE = "https://www.googleapis.com/auth/drive.file";
const TOKEN_KEY = "rt-gtoken";

export class AuthError extends Error {
  constructor(message, code) { super(message); this.code = code; }
}

let gisPromise = null;
/** Loads Google's sign-in script once. Settings calls this early so a tap on Connect opens the popup straight away. */
export function loadGis() {
  if (typeof window === "undefined") return Promise.reject(new AuthError("No browser here.", "SETUP_NEEDED"));
  if (window.google?.accounts?.oauth2) return Promise.resolve();
  if (!gisPromise) {
    gisPromise = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = GIS_SRC;
      s.async = true;
      s.onload = () => resolve();
      s.onerror = () => { gisPromise = null; reject(new AuthError("Couldn't reach Google sign-in. Check your connection.", "NETWORK")); };
      document.head.appendChild(s);
    });
  }
  return gisPromise;
}

function saved() {
  try {
    const t = JSON.parse(sessionStorage.getItem(TOKEN_KEY) || "null");
    if (t && t.token && t.exp > Date.now() + 60e3) return t.token;
  } catch { /* a broken entry is the same as none */ }
  return null;
}
export function forgetWebToken() { try { sessionStorage.removeItem(TOKEN_KEY); } catch {} }

/**
 * An access token for Drive. Without `interactive` it only returns a token this tab already has,
 * because Google's popup may open only after a tap.
 */
export async function webToken(clientId, { interactive = false, hint = "" } = {}) {
  const t = saved();
  if (t) return t;
  if (!interactive) throw new AuthError("Google needs you to sign in again. Tap Sync now.", "NEEDS_SIGN_IN");
  if (!clientId) throw new AuthError("Add a Google OAuth client ID for the web version first (see the setup details).", "SETUP_NEEDED");
  await loadGis();
  return new Promise((resolve, reject) => {
    let client;
    try {
      client = window.google.accounts.oauth2.initTokenClient({
        client_id: clientId,
        scope: SCOPE,
        hint: hint || undefined,
        callback: (r) => {
          if (r.error) {
            const code = r.error === "access_denied" ? "CANCELLED" : "SIGN_IN_FAILED";
            return reject(new AuthError(r.error_description || `Google sign-in answered: ${r.error}`, code));
          }
          if (!window.google.accounts.oauth2.hasGrantedAllScopes(r, SCOPE)) {
            return reject(new AuthError("Google Drive access wasn't allowed. Tick the Drive box when Google asks.", "CANCELLED"));
          }
          const exp = Date.now() + (Number(r.expires_in) || 3600) * 1000;
          try { sessionStorage.setItem(TOKEN_KEY, JSON.stringify({ token: r.access_token, exp })); } catch {}
          resolve(r.access_token);
        },
        error_callback: (e) => {
          const type = e?.type || "";
          if (type === "popup_closed") reject(new AuthError("Google sign-in closed before Drive was connected.", "CANCELLED"));
          else if (type === "popup_failed_to_open") reject(new AuthError("The browser blocked Google's sign-in window. Allow pop-ups for this site and try again.", "SIGN_IN_FAILED"));
          else reject(new AuthError(e?.message || "Google sign-in didn't finish.", "SIGN_IN_FAILED"));
        },
      });
    } catch (e) {
      return reject(new AuthError(`Google sign-in couldn't start: ${e.message || e}. Check the client ID.`, "SETUP_NEEDED"));
    }
    client.requestAccessToken();
  });
}

export function revokeWebToken(token) {
  forgetWebToken();
  if (token && window.google?.accounts?.oauth2) {
    try { window.google.accounts.oauth2.revoke(token, () => {}); } catch {}
  }
}
