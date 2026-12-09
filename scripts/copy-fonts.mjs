// Copies the Outfit font files into www/fonts so the app works offline.
import { mkdirSync, copyFileSync } from "node:fs";

const WEIGHTS = [400, 500, 600, 700];
const SRC_DIR = "node_modules/@fontsource/outfit/files";
const OUT_DIR = "www/fonts";

mkdirSync(OUT_DIR, { recursive: true });
for (const w of WEIGHTS) {
  copyFileSync(`${SRC_DIR}/outfit-latin-${w}-normal.woff2`, `${OUT_DIR}/outfit-${w}.woff2`);
}
