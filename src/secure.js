// API keys live outside IndexedDB so they never end up in a backup file.
// On Android they are encrypted with an Android Keystore key (see SecureKeysPlugin.java).
// In a desktop browser (development only) they fall back to localStorage.
import { Capacitor, registerPlugin } from "@capacitor/core";

const SecureKeys = registerPlugin("SecureKeys");
const WEB_PREFIX = "rt-secure:";
const name = (provider) => `apikey.${provider}`;

export const isHardwareBacked = () => Capacitor.isNativePlatform();

export async function getKey(provider) {
  if (Capacitor.isNativePlatform()) {
    const { value } = await SecureKeys.get({ name: name(provider) });
    return value || "";
  }
  return localStorage.getItem(WEB_PREFIX + name(provider)) || "";
}

export async function setKey(provider, value) {
  const v = String(value || "").trim();
  if (!v) return removeKey(provider);
  if (Capacitor.isNativePlatform()) return SecureKeys.set({ name: name(provider), value: v });
  localStorage.setItem(WEB_PREFIX + name(provider), v);
}

export async function removeKey(provider) {
  if (Capacitor.isNativePlatform()) return SecureKeys.remove({ name: name(provider) });
  localStorage.removeItem(WEB_PREFIX + name(provider));
}

export const maskKey = (k) => (k ? `${k.slice(0, 4)}••••${k.slice(-4)}` : "");
