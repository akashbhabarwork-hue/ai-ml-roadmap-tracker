// Stand-ins for the Capacitor plugins that src/backup.js and src/ai.js import. Nothing is shared or written to disk.
export const Capacitor = { isNativePlatform: () => false, getPlatform: () => "web" };
export const Directory = { Cache: "CACHE" };
export const Encoding = { UTF8: "utf8" };
export const Filesystem = { writeFile: async () => ({ uri: "mock://file" }), appendFile: async () => {} };
export const Share = { share: async () => {} };
export const CapacitorHttp = { request: async () => { throw new Error("not used in tests"); } };
