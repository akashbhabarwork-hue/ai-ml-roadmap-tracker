// Original SVG illustrations: "Bit" the study robot, plus props for each scene.
// Every SVG gets unique gradient ids so many can live on one page.

let seq = 0;

const HONEY = ["#FFE7A3", "#FFC845", "#E79B12"];

function defs(id) {
  return `<defs>
    <radialGradient id="body${id}" cx="35%" cy="28%" r="80%">
      <stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#F6F1E7"/><stop offset="1" stop-color="#DCD2BF"/>
    </radialGradient>
    <linearGradient id="visor${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#3A3550"/><stop offset="1" stop-color="#16131F"/>
    </linearGradient>
    <radialGradient id="honey${id}" cx="35%" cy="30%" r="75%">
      <stop offset="0" stop-color="${HONEY[0]}"/><stop offset=".5" stop-color="${HONEY[1]}"/><stop offset="1" stop-color="${HONEY[2]}"/>
    </radialGradient>
    <radialGradient id="glow${id}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#FFF6D6"/><stop offset="1" stop-color="#FFF6D6" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="metal${id}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E4DACA"/>
    </linearGradient>
    <filter id="soft${id}" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#8A6A2A" flood-opacity=".18"/>
    </filter>
  </defs>`;
}

function orb(id, x, y, r) {
  return `<g><circle cx="${x}" cy="${y}" r="${r}" fill="url(#honey${id})"/>
    <ellipse cx="${x - r * 0.35}" cy="${y - r * 0.4}" rx="${r * 0.32}" ry="${r * 0.2}" fill="#fff" opacity=".75"/></g>`;
}

const ARMS = {
  down: [[66, 122, 50, 148], [134, 122, 150, 148]],
  wave: [[66, 122, 50, 148], [134, 118, 160, 90]],
  cheer: [[66, 118, 40, 90], [134, 118, 160, 90]],
  think: [[66, 122, 50, 148], [134, 124, 116, 106]],
  hold: [[66, 124, 82, 146], [134, 124, 118, 146]],
};

// The robot itself, drawn in a 200×200 box.
function robot(id, pose = "down", happy = false) {
  const arms = ARMS[pose] || ARMS.down;
  const armSvg = arms
    .map(
      ([x1, y1, x2, y2]) => `<path d="M${x1} ${y1} L${x2} ${y2}" stroke="#E6DCC8" stroke-width="14" stroke-linecap="round"/>
      <path d="M${x1} ${y1} L${x2} ${y2}" stroke="#FBF7EF" stroke-width="8" stroke-linecap="round"/>
      <circle cx="${x2}" cy="${y2}" r="8.5" fill="url(#honey${id})"/>`
    )
    .join("");
  const eyes = happy
    ? `<path d="M73 79 q9 -12 18 0" stroke="#FFD25A" stroke-width="5.5" fill="none" stroke-linecap="round"/>
       <path d="M109 79 q9 -12 18 0" stroke="#FFD25A" stroke-width="5.5" fill="none" stroke-linecap="round"/>`
    : `<ellipse cx="82" cy="75" rx="13" ry="14" fill="url(#glow${id})" opacity=".5"/>
       <ellipse cx="118" cy="75" rx="13" ry="14" fill="url(#glow${id})" opacity=".5"/>
       <ellipse cx="82" cy="75" rx="6.5" ry="8.5" fill="#FFD25A"/><ellipse cx="118" cy="75" rx="6.5" ry="8.5" fill="#FFD25A"/>
       <circle cx="80" cy="72" r="2" fill="#fff"/><circle cx="116" cy="72" r="2" fill="#fff"/>`;
  return `<g>
    <ellipse cx="100" cy="186" rx="46" ry="7" fill="#7A5A1E" opacity=".13"/>
    <rect x="80" y="158" width="15" height="22" rx="7.5" fill="#2E2A3C"/>
    <rect x="105" y="158" width="15" height="22" rx="7.5" fill="#2E2A3C"/>
    ${armSvg}
    <rect x="62" y="104" width="76" height="66" rx="30" fill="url(#body${id})" stroke="#E3D9C6" stroke-width="1.5"/>
    <rect x="83" y="124" width="34" height="22" rx="11" fill="#EFE7D8"/>
    <circle cx="92" cy="135" r="3.4" fill="#FFC845"/><circle cx="100" cy="135" r="3.4" fill="#F59E0B"/><circle cx="108" cy="135" r="3.4" fill="#FFC845"/>
    <line x1="100" y1="34" x2="100" y2="18" stroke="#CFC3AB" stroke-width="4" stroke-linecap="round"/>
    ${orb(id, 100, 14, 7.5)}
    <circle cx="45" cy="74" r="10" fill="url(#honey${id})"/><circle cx="155" cy="74" r="10" fill="url(#honey${id})"/>
    <rect x="46" y="34" width="108" height="80" rx="36" fill="url(#body${id})" stroke="#E3D9C6" stroke-width="1.5"/>
    <rect x="58" y="50" width="84" height="50" rx="24" fill="url(#visor${id})"/>
    <path d="M70 58 q12 -6 28 -5" stroke="#fff" stroke-width="3" stroke-linecap="round" fill="none" opacity=".22"/>
    ${eyes}
    <path d="M92 92 q8 5 16 0" stroke="#FFD25A" stroke-width="3" fill="none" stroke-linecap="round" opacity=".85"/>
  </g>`;
}

// ---------- props (scene coordinates, 320×220) ----------
const PROPS = {
  code: (id) => `<g filter="url(#soft${id})">
      <rect x="196" y="74" width="98" height="70" rx="12" fill="#1F1B2C"/>
      <rect x="203" y="81" width="84" height="56" rx="7" fill="#2B2740"/>
      <text x="245" y="117" text-anchor="middle" font-family="ui-monospace,monospace" font-size="22" font-weight="700" fill="#FFC845">&lt;/&gt;</text>
      <rect x="210" y="89" width="26" height="4" rx="2" fill="#8B85A8"/><rect x="240" y="89" width="14" height="4" rx="2" fill="#5EEAD4"/>
      <rect x="210" y="126" width="40" height="4" rx="2" fill="#8B85A8"/>
      <path d="M186 146 h118 l-8 12 h-102 z" fill="url(#metal${id})" stroke="#E0D5C1"/>
    </g>
    <g transform="translate(206 40)" filter="url(#soft${id})"><rect width="44" height="26" rx="13" fill="#fff"/><text x="22" y="18" text-anchor="middle" font-family="ui-monospace,monospace" font-size="14" font-weight="800" fill="#1F1B2C">{ }</text></g>`,
  neural: (id) => {
    const cols = [[214, [70, 110, 150]], [252, [56, 92, 128, 164]], [290, [90, 130]]];
    let lines = "";
    for (let c = 0; c < cols.length - 1; c++)
      for (const y1 of cols[c][1]) for (const y2 of cols[c + 1][1])
        lines += `<line x1="${cols[c][0]}" y1="${y1}" x2="${cols[c + 1][0]}" y2="${y2}" stroke="#D9CDB6" stroke-width="1.6"/>`;
    const nodes = cols
      .map(([x, ys], ci) => ys.map((y, i) => (ci === 1 && i === 1) || (ci === 2 && i === 0) ? orb(id, x, y, 9) : `<circle cx="${x}" cy="${y}" r="9" fill="#fff" stroke="#E0D5C1" stroke-width="2"/>`).join(""))
      .join("");
    return `<g filter="url(#soft${id})">${lines}${nodes}</g>`;
  },
  chat: (id) => `<g filter="url(#soft${id})">
      <path d="M196 50 h86 a16 16 0 0 1 16 16 v24 a16 16 0 0 1 -16 16 h-58 l-14 12 v-12 h-14 a16 16 0 0 1 -16 -16 v-24 a16 16 0 0 1 16 -16z" fill="#fff"/>
      <rect x="196" y="66" width="70" height="6" rx="3" fill="#E6DCC8"/><rect x="196" y="80" width="48" height="6" rx="3" fill="#E6DCC8"/>
      <path d="M214 124 h70 a14 14 0 0 1 14 14 v16 a14 14 0 0 1 -14 14 h-6 v12 l-14 -12 h-50 a14 14 0 0 1 -14 -14 v-16 a14 14 0 0 1 14 -14z" fill="#1F1B2C"/>
      <circle cx="226" cy="146" r="4.5" fill="#FFC845"/><circle cx="242" cy="146" r="4.5" fill="#FFC845"/><circle cx="258" cy="146" r="4.5" fill="#FFC845"/>
    </g>`,
  trophy: (id) => `<g filter="url(#soft${id})">
      <path d="M214 60 h64 v22 a32 32 0 0 1 -64 0z" fill="url(#honey${id})"/>
      <path d="M214 68 h-14 a14 14 0 0 0 14 20" stroke="#E79B12" stroke-width="6" fill="none"/>
      <path d="M278 68 h14 a14 14 0 0 1 -14 20" stroke="#E79B12" stroke-width="6" fill="none"/>
      <rect x="238" y="112" width="16" height="18" fill="#E79B12"/>
      <rect x="222" y="130" width="48" height="14" rx="5" fill="#1F1B2C"/>
      <ellipse cx="232" cy="70" rx="7" ry="10" fill="#fff" opacity=".55"/>
      <path d="M246 74 l4 8 9 1 -7 6 2 9 -8 -5 -8 5 2 -9 -7 -6 9 -1z" fill="#fff" opacity=".9"/>
    </g>`,
  quiz: (id) => `<g filter="url(#soft${id})">
      <circle cx="252" cy="92" r="40" fill="#fff"/>
      <text x="252" y="110" text-anchor="middle" font-family="system-ui,sans-serif" font-size="52" font-weight="800" fill="#1F1B2C">?</text>
      <circle cx="292" cy="56" r="16" fill="#1F1B2C"/><path d="M285 56 l5 5 9 -10" stroke="#FFC845" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    </g>`,
  mic: (id) => `<g filter="url(#soft${id})">
      <rect x="230" y="56" width="40" height="66" rx="20" fill="#1F1B2C"/>
      <rect x="236" y="62" width="28" height="54" rx="14" fill="#2B2740"/>
      <path d="M244 72 v34 M256 72 v34 M250 66 v46" stroke="#4B4566" stroke-width="2"/>
      <path d="M220 106 a30 30 0 0 0 60 0" stroke="#D9CDB6" stroke-width="6" fill="none" stroke-linecap="round"/>
      <rect x="246" y="136" width="8" height="18" fill="#D9CDB6"/><rect x="230" y="152" width="40" height="8" rx="4" fill="#D9CDB6"/>
      <path d="M290 70 q10 20 0 40 M300 62 q16 28 0 56" stroke="#FFC845" stroke-width="4" fill="none" stroke-linecap="round"/>
    </g>`,
  notes: (id) => `<g filter="url(#soft${id})">
      <g transform="rotate(8 250 110)"><rect x="210" y="52" width="84" height="108" rx="12" fill="#fff"/>
      <rect x="210" y="52" width="16" height="108" rx="8" fill="url(#honey${id})"/>
      <rect x="236" y="72" width="46" height="6" rx="3" fill="#E6DCC8"/><rect x="236" y="88" width="38" height="6" rx="3" fill="#E6DCC8"/>
      <rect x="236" y="104" width="44" height="6" rx="3" fill="#E6DCC8"/><rect x="236" y="120" width="28" height="6" rx="3" fill="#E6DCC8"/></g>
      <g transform="rotate(-35 286 150)"><rect x="280" y="96" width="12" height="70" rx="3" fill="#1F1B2C"/><path d="M280 166 h12 l-6 12z" fill="#FFC845"/></g>
    </g>`,
  projects: (id) => `<g filter="url(#soft${id})">
      <rect x="208" y="112" width="50" height="46" rx="10" fill="#fff"/><rect x="262" y="112" width="40" height="46" rx="10" fill="#1F1B2C"/>
      <rect x="228" y="62" width="52" height="48" rx="10" fill="url(#honey${id})"/>
      <path d="M244 86 l8 8 14 -16" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="233" cy="135" r="7" fill="#FFC845"/><rect x="274" y="130" width="16" height="5" rx="2.5" fill="#FFC845"/>
    </g>`,
  focus: (id) => `<g filter="url(#soft${id})">
      <circle cx="252" cy="104" r="48" fill="#fff"/>
      <circle cx="252" cy="104" r="38" fill="none" stroke="#F1E9DA" stroke-width="8"/>
      <path d="M252 66 a38 38 0 1 1 -36 26" fill="none" stroke="url(#honey${id})" stroke-width="8" stroke-linecap="round"/>
      <path d="M252 84 v22 l14 8" stroke="#1F1B2C" stroke-width="5" fill="none" stroke-linecap="round"/>
      <rect x="244" y="46" width="16" height="10" rx="3" fill="#1F1B2C"/>
    </g>`,
  welcome: (id) => `${orb(id, 268, 58, 11)}${orb(id, 292, 120, 8)}${orb(id, 56, 120, 9)}`,
};

const POSES = { code: "wave", neural: "think", chat: "wave", trophy: "cheer", quiz: "think", mic: "wave", notes: "think", projects: "cheer", focus: "think", welcome: "wave" };

export function scene(kind = "welcome", { happy } = {}) {
  const id = `s${++seq}`;
  const prop = (PROPS[kind] || PROPS.welcome)(id);
  const pose = POSES[kind] || "wave";
  const centered = kind === "welcome";
  const mx = centered ? 80 : 18;
  return `<svg class="illo" viewBox="0 0 320 220" role="img" aria-label="Illustration">
    ${defs(id)}
    <circle cx="${centered ? 160 : 150}" cy="118" r="102" fill="url(#glow${id})"/>
    ${orb(id, centered ? 52 : 176, 40, 7)}${orb(id, centered ? 270 : 300, 186, 6)}${orb(id, 30, 170, 5)}
    ${prop}
    <g transform="translate(${mx} 14) scale(0.98)" filter="url(#soft${id})">${robot(id, pose, happy ?? (pose === "cheer"))}</g>
  </svg>`;
}

export function mascot(pose = "wave", happy = false) {
  const id = `m${++seq}`;
  return `<svg class="mascot" viewBox="0 0 200 200" role="img" aria-label="Bit the robot">${defs(id)}
    <circle cx="100" cy="104" r="92" fill="url(#glow${id})"/>
    <g filter="url(#soft${id})">${robot(id, pose, happy)}</g></svg>`;
}

export function phaseScene(week) {
  if (week <= 4) return scene("code");
  if (week <= 8) return scene("neural");
  if (week <= 11) return scene("chat");
  return scene("trophy");
}
