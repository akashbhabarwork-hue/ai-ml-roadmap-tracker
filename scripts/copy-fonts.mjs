// Copies the Inter (UI) and Outfit (display) font files into www/fonts so the app works offline.
import { mkdirSync, copyFileSync } from "node:fs";

const WEIGHTS = [400, 500, 600, 700];
const FAMILIES = ["inter", "outfit"];
const OUT_DIR = "www/fonts";

mkdirSync(OUT_DIR, { recursive: true });
for (const family of FAMILIES) {
  for (const w of WEIGHTS) {
    copyFileSync(`node_modules/@fontsource/${family}/files/${family}-latin-${w}-normal.woff2`, `${OUT_DIR}/${family}-${w}.woff2`);
  }
}
