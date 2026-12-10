// Original SVG illustrations: "Bit" the study robot, plus props for each scene.
// Every SVG gets unique gradient ids so many can live on one page.

let seq = 0;

const HONEY = ["#D3D6FF", "#8F93F2", "#5B57C9"];

function defs(id) {
  return `<defs>
    <radialGradient id="body${id}" cx="35%" cy="28%" r="80%">
      <stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#EEF0FF"/><stop offset="1" stop-color="#C7CBF2"/>
    </radialGradient>
    <linearGradient id="visor${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#34378A"/><stop offset="1" stop-color="#17184A"/>
    </linearGradient>
    <radialGradient id="honey${id}" cx="35%" cy="30%" r="75%">
      <stop offset="0" stop-color="${HONEY[0]}"/><stop offset=".5" stop-color="${HONEY[1]}"/><stop offset="1" stop-color="${HONEY[2]}"/>
    </radialGradient>
    <radialGradient id="glow${id}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#E4E5FF"/><stop offset="1" stop-color="#E4E5FF" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="metal${id}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#D6D8F3"/>
    </linearGradient>
    <filter id="soft${id}" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#3F3B9A" flood-opacity=".18"/>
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
      ([x1, y1, x2, y2]) => `<path d="M${x1} ${y1} L${x2} ${y2}" stroke="#D9DBF5" stroke-width="14" stroke-linecap="round"/>
      <path d="M${x1} ${y1} L${x2} ${y2}" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round"/>
      <circle cx="${x2}" cy="${y2}" r="8.5" fill="url(#honey${id})"/>`
    )
    .join("");
  const eyes = happy
    ? `<path d="M71 82 q11 -17 22 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>
       <path d="M107 82 q11 -17 22 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>`
    : `<path d="M71 80 q11 -15 22 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>
       <path d="M107 80 q11 -15 22 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>`;
  return `<g>
    <ellipse cx="100" cy="186" rx="46" ry="7" fill="#3F3B9A" opacity=".13"/>
    <rect x="80" y="158" width="15" height="22" rx="7.5" fill="#5551BF"/>
    <rect x="105" y="158" width="15" height="22" rx="7.5" fill="#5551BF"/>
    ${armSvg}
    <rect x="62" y="104" width="76" height="66" rx="30" fill="url(#body${id})" stroke="#D3D6F1" stroke-width="1.5"/>
    <rect x="83" y="124" width="34" height="22" rx="11" fill="#E6E8FB"/>
    <circle cx="92" cy="135" r="3.4" fill="#8F93F2"/><circle cx="100" cy="135" r="3.4" fill="#6A6EE8"/><circle cx="108" cy="135" r="3.4" fill="#8F93F2"/>
    <line x1="100" y1="34" x2="100" y2="18" stroke="#B6BAEA" stroke-width="4" stroke-linecap="round"/>
    ${orb(id, 100, 14, 7.5)}
    <circle cx="45" cy="74" r="10" fill="url(#honey${id})"/><circle cx="155" cy="74" r="10" fill="url(#honey${id})"/>
    <rect x="46" y="34" width="108" height="80" rx="36" fill="url(#body${id})" stroke="#D3D6F1" stroke-width="1.5"/>
    <rect x="58" y="50" width="84" height="50" rx="24" fill="url(#visor${id})"/>
    <path d="M70 58 q12 -6 28 -5" stroke="#fff" stroke-width="3" stroke-linecap="round" fill="none" opacity=".22"/>
    ${eyes}
    <path d="M91 93 q9 6 18 0" stroke="#A9ECFF" stroke-width="3.2" fill="none" stroke-linecap="round"/>
  </g>`;
}

// ---------- props (scene coordinates, 320×220) ----------
const PROPS = {
  code: (id) => `<g filter="url(#soft${id})">
      <rect x="196" y="74" width="98" height="70" rx="12" fill="#2B2A6B"/>
      <rect x="203" y="81" width="84" height="56" rx="7" fill="#3A3985"/>
      <text x="245" y="117" text-anchor="middle" font-family="ui-monospace,monospace" font-size="22" font-weight="700" fill="#8F93F2">&lt;/&gt;</text>
      <rect x="210" y="89" width="26" height="4" rx="2" fill="#8E92D8"/><rect x="240" y="89" width="14" height="4" rx="2" fill="#7FE5D0"/>
      <rect x="210" y="126" width="40" height="4" rx="2" fill="#8E92D8"/>
      <path d="M186 146 h118 l-8 12 h-102 z" fill="url(#metal${id})" stroke="#D3D6F1"/>
    </g>
    <g transform="translate(206 40)" filter="url(#soft${id})"><rect width="44" height="26" rx="13" fill="#fff"/><text x="22" y="18" text-anchor="middle" font-family="ui-monospace,monospace" font-size="14" font-weight="800" fill="#2B2A6B">{ }</text></g>`,
  neural: (id) => {
    const cols = [[214, [70, 110, 150]], [252, [56, 92, 128, 164]], [290, [90, 130]]];
    let lines = "";
    for (let c = 0; c < cols.length - 1; c++)
      for (const y1 of cols[c][1]) for (const y2 of cols[c + 1][1])
        lines += `<line x1="${cols[c][0]}" y1="${y1}" x2="${cols[c + 1][0]}" y2="${y2}" stroke="#C6C9EE" stroke-width="1.6"/>`;
    const nodes = cols
      .map(([x, ys], ci) => ys.map((y, i) => (ci === 1 && i === 1) || (ci === 2 && i === 0) ? orb(id, x, y, 9) : `<circle cx="${x}" cy="${y}" r="9" fill="#fff" stroke="#D3D6F1" stroke-width="2"/>`).join(""))
      .join("");
    return `<g filter="url(#soft${id})">${lines}${nodes}</g>`;
  },
  chat: (id) => `<g filter="url(#soft${id})">
      <path d="M196 50 h86 a16 16 0 0 1 16 16 v24 a16 16 0 0 1 -16 16 h-58 l-14 12 v-12 h-14 a16 16 0 0 1 -16 -16 v-24 a16 16 0 0 1 16 -16z" fill="#fff"/>
      <rect x="196" y="66" width="70" height="6" rx="3" fill="#D9DBF5"/><rect x="196" y="80" width="48" height="6" rx="3" fill="#D9DBF5"/>
      <path d="M214 124 h70 a14 14 0 0 1 14 14 v16 a14 14 0 0 1 -14 14 h-6 v12 l-14 -12 h-50 a14 14 0 0 1 -14 -14 v-16 a14 14 0 0 1 14 -14z" fill="#2B2A6B"/>
      <circle cx="226" cy="146" r="4.5" fill="#8F93F2"/><circle cx="242" cy="146" r="4.5" fill="#8F93F2"/><circle cx="258" cy="146" r="4.5" fill="#8F93F2"/>
    </g>`,
  trophy: (id) => `<g filter="url(#soft${id})">
      <path d="M214 60 h64 v22 a32 32 0 0 1 -64 0z" fill="url(#honey${id})"/>
      <path d="M214 68 h-14 a14 14 0 0 0 14 20" stroke="#5B57C9" stroke-width="6" fill="none"/>
      <path d="M278 68 h14 a14 14 0 0 1 -14 20" stroke="#5B57C9" stroke-width="6" fill="none"/>
      <rect x="238" y="112" width="16" height="18" fill="#5B57C9"/>
      <rect x="222" y="130" width="48" height="14" rx="5" fill="#2B2A6B"/>
      <ellipse cx="232" cy="70" rx="7" ry="10" fill="#fff" opacity=".55"/>
      <path d="M246 74 l4 8 9 1 -7 6 2 9 -8 -5 -8 5 2 -9 -7 -6 9 -1z" fill="#fff" opacity=".9"/>
    </g>`,
  quiz: (id) => `<g filter="url(#soft${id})">
      <g transform="rotate(7 250 120)"><rect x="206" y="52" width="86" height="112" rx="14" fill="#fff"/>
      <rect x="236" y="44" width="26" height="14" rx="6" fill="#5B57C9"/>
      <path d="M220 84 l5 5 9 -10" stroke="#5B57C9" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/><rect x="242" y="82" width="38" height="6" rx="3" fill="#C6C9EE"/>
      <path d="M220 110 l5 5 9 -10" stroke="#5B57C9" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/><rect x="242" y="108" width="30" height="6" rx="3" fill="#C6C9EE"/>
      <path d="M220 136 l5 5 9 -10" stroke="#8F93F2" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/><rect x="242" y="134" width="36" height="6" rx="3" fill="#C6C9EE"/></g>
    </g>`,
  mic: (id) => `<g filter="url(#soft${id})">
      <rect x="230" y="56" width="40" height="66" rx="20" fill="#2B2A6B"/>
      <rect x="236" y="62" width="28" height="54" rx="14" fill="#3A3985"/>
      <path d="M244 72 v34 M256 72 v34 M250 66 v46" stroke="#6E72C4" stroke-width="2"/>
      <path d="M220 106 a30 30 0 0 0 60 0" stroke="#C6C9EE" stroke-width="6" fill="none" stroke-linecap="round"/>
      <rect x="246" y="136" width="8" height="18" fill="#C6C9EE"/><rect x="230" y="152" width="40" height="8" rx="4" fill="#C6C9EE"/>
      <path d="M290 70 q10 20 0 40 M300 62 q16 28 0 56" stroke="#8F93F2" stroke-width="4" fill="none" stroke-linecap="round"/>
    </g>`,
  notes: (id) => `<g filter="url(#soft${id})">
      <g transform="rotate(8 250 110)"><rect x="210" y="52" width="84" height="108" rx="12" fill="#fff"/>
      <rect x="210" y="52" width="16" height="108" rx="8" fill="url(#honey${id})"/>
      <rect x="236" y="72" width="46" height="6" rx="3" fill="#D9DBF5"/><rect x="236" y="88" width="38" height="6" rx="3" fill="#D9DBF5"/>
      <rect x="236" y="104" width="44" height="6" rx="3" fill="#D9DBF5"/><rect x="236" y="120" width="28" height="6" rx="3" fill="#D9DBF5"/></g>
      <g transform="rotate(-35 286 150)"><rect x="280" y="96" width="12" height="70" rx="3" fill="#2B2A6B"/><path d="M280 166 h12 l-6 12z" fill="#8F93F2"/></g>
    </g>`,
  projects: (id) => `<g filter="url(#soft${id})">
      <rect x="208" y="112" width="50" height="46" rx="10" fill="#fff"/><rect x="262" y="112" width="40" height="46" rx="10" fill="#2B2A6B"/>
      <rect x="228" y="62" width="52" height="48" rx="10" fill="url(#honey${id})"/>
      <path d="M244 86 l8 8 14 -16" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="233" cy="135" r="7" fill="#8F93F2"/><rect x="274" y="130" width="16" height="5" rx="2.5" fill="#8F93F2"/>
    </g>`,
  focus: (id) => `<g filter="url(#soft${id})">
      <circle cx="252" cy="104" r="48" fill="#fff"/>
      <circle cx="252" cy="104" r="38" fill="none" stroke="#E8E9FA" stroke-width="8"/>
      <path d="M252 66 a38 38 0 1 1 -36 26" fill="none" stroke="url(#honey${id})" stroke-width="8" stroke-linecap="round"/>
      <path d="M252 84 v22 l14 8" stroke="#2B2A6B" stroke-width="5" fill="none" stroke-linecap="round"/>
      <rect x="244" y="46" width="16" height="10" rx="3" fill="#2B2A6B"/>
    </g>`,
  welcome: () => ``,
};

// drawn on top of the robot so it can "hold" it
const FRONT = {
  welcome: (id) => `<g transform="rotate(-9 190 160)" filter="url(#soft${id})">
      <rect x="168" y="124" width="76" height="54" rx="9" fill="#5B57C9"/>
      <rect x="168" y="124" width="76" height="54" rx="9" fill="none" stroke="#7C80EE" stroke-width="2"/>
      <text x="206" y="158" text-anchor="middle" font-family="ui-monospace,monospace" font-size="19" font-weight="700" fill="#C9CCFF">&lt;/&gt;</text></g>
    <circle cx="170" cy="162" r="8" fill="url(#honey${id})"/><circle cx="238" cy="150" r="8" fill="url(#honey${id})" opacity="0"/>`,
};

const spark4 = (x, y, r, o = 0.9) => `<path d="M${x} ${y - r} Q${x} ${y} ${x + r} ${y} Q${x} ${y} ${x} ${y + r} Q${x} ${y} ${x - r} ${y} Q${x} ${y} ${x} ${y - r}Z" fill="#8F93F2" opacity="${o}"/>`;

const POSES = { code: "wave", neural: "think", chat: "wave", trophy: "cheer", quiz: "hold", mic: "wave", notes: "think", projects: "cheer", focus: "think", welcome: "hold" };

export function scene(kind = "welcome", { happy } = {}) {
  const id = `s${++seq}`;
  const prop = (PROPS[kind] || PROPS.welcome)(id);
  const front = FRONT[kind] ? FRONT[kind](id) : "";
  const pose = POSES[kind] || "wave";
  const centered = kind === "welcome";
  const mx = centered ? 62 : kind === "quiz" ? 40 : 18;
  const cx = centered ? 160 : kind === "quiz" ? 138 : 150;
  return `<svg class="illo" viewBox="0 0 320 220" role="img" aria-label="Illustration">
    ${defs(id)}
    <circle cx="${cx}" cy="124" r="${kind === "quiz" ? 92 : 102}" fill="url(#glow${id})" opacity="${kind === "quiz" ? 1 : 0.9}"/>
    ${spark4(centered ? 52 : 40, 56, 11)}${spark4(centered ? 270 : 292, centered ? 70 : 38, 8, 0.7)}${spark4(centered ? 280 : 306, 176, 6, 0.6)}
    ${orb(id, centered ? 52 : 176, 40, 6)}${orb(id, 30, 170, 5)}
    ${prop}
    <g transform="translate(${mx} 14) scale(0.98)" filter="url(#soft${id})">${robot(id, pose, happy ?? (pose === "cheer"))}</g>
    ${front}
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
