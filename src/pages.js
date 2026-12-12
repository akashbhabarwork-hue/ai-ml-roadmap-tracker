// Handwritten notes ("pages"): photos of paper notes, gallery images and finger or stylus sketches.
// Images are downscaled and re-encoded as JPEG so backups and Drive sync stay small,
// while handwriting stays readable (longest side up to 2200 px).
const MAX_SIDE = 2200;
const THUMB_SIDE = 420;
const QUALITY = 0.86;

async function decode(blob) {
  if (typeof createImageBitmap === "function") {
    try { return await createImageBitmap(blob, { imageOrientation: "from-image" }); } catch { /* fall back to <img> */ }
  }
  const url = URL.createObjectURL(blob);
  try {
    const img = new Image();
    img.decoding = "async";
    img.src = url;
    await img.decode();
    return img;
  } finally {
    URL.revokeObjectURL(url);
  }
}

function canvasBlob(canvas, type = "image/jpeg", quality = QUALITY) {
  return new Promise((resolve, reject) => canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("Couldn't encode the image."))), type, quality));
}

function draw(src, w, h, rotate = 0) {
  const turn = rotate % 180 !== 0;
  const c = document.createElement("canvas");
  c.width = turn ? h : w;
  c.height = turn ? w : h;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#fff"; // transparent PNGs and sketches become white paper, not black, in JPEG
  ctx.fillRect(0, 0, c.width, c.height);
  ctx.imageSmoothingQuality = "high";
  ctx.translate(c.width / 2, c.height / 2);
  ctx.rotate((rotate * Math.PI) / 180);
  ctx.drawImage(src, -w / 2, -h / 2, w, h);
  return c;
}

function fit(w, h, max) {
  const s = Math.min(1, max / Math.max(w, h));
  return [Math.max(1, Math.round(w * s)), Math.max(1, Math.round(h * s))];
}

// Turns any picked or captured image into { blob, thumb, w, h, mime }.
export async function processImage(file, rotate = 0) {
  if (file.type && !file.type.startsWith("image/")) throw new Error("That file isn't an image.");
  const src = await decode(file);
  const sw = src.width || src.naturalWidth;
  const sh = src.height || src.naturalHeight;
  if (!sw || !sh) throw new Error("Couldn't read that image.");
  const [w, h] = fit(sw, sh, MAX_SIDE);
  const big = draw(src, w, h, rotate);
  const [tw, th] = fit(sw, sh, THUMB_SIDE);
  const small = draw(src, tw, th, rotate);
  if (typeof src.close === "function") src.close();
  return { blob: await canvasBlob(big), thumb: await canvasBlob(small, "image/jpeg", 0.8), w: big.width, h: big.height, mime: "image/jpeg" };
}

export const rotateImage = (blob) => processImage(blob, 90);
export const makeThumb = async (blob) => (await processImage(blob)).thumb;

// ----- sketch pad -----
// A white page you write on with a finger or stylus. Stylus pressure changes the line width.
export function sketchPad(canvas) {
  const ctx = canvas.getContext("2d");
  const ratio = Math.min(2, window.devicePixelRatio || 1);
  const strokes = [];
  let current = null;
  let tool = { color: "#111827", width: 3, eraser: false };

  function size() {
    const r = canvas.getBoundingClientRect();
    canvas.width = Math.round(r.width * ratio);
    canvas.height = Math.round(r.height * ratio);
    redraw();
  }
  function paintStroke(s) {
    ctx.save();
    ctx.scale(ratio, ratio);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = s.eraser ? "#ffffff" : s.color;
    for (let i = 1; i < s.pts.length; i++) {
      const a = s.pts[i - 1];
      const b = s.pts[i];
      ctx.lineWidth = s.eraser ? s.width * 6 : s.width * (0.45 + (b.p ?? 0.5));
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    }
    if (s.pts.length === 1 && !s.eraser) {
      ctx.fillStyle = s.color;
      ctx.beginPath();
      ctx.arc(s.pts[0].x, s.pts[0].y, s.width / 1.6, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
  function redraw() {
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    strokes.forEach(paintStroke);
  }
  const point = (e) => {
    const r = canvas.getBoundingClientRect();
    const p = e.pointerType === "pen" && e.pressure > 0 ? e.pressure : 0.5;
    return { x: e.clientX - r.left, y: e.clientY - r.top, p };
  };
  canvas.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    canvas.setPointerCapture(e.pointerId);
    current = { ...tool, pts: [point(e)] };
    strokes.push(current);
    paintStroke(current);
    e.preventDefault();
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!current) return;
    const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : [e];
    const start = current.pts.length - 1;
    for (const ev of evs) current.pts.push(point(ev));
    paintStroke({ ...current, pts: current.pts.slice(Math.max(0, start)) });
    e.preventDefault();
  });
  const end = () => { current = null; };
  canvas.addEventListener("pointerup", end);
  canvas.addEventListener("pointercancel", end);
  size();
  return {
    setTool(t) { tool = { ...tool, ...t }; },
    undo() { strokes.pop(); redraw(); },
    clear() { strokes.length = 0; redraw(); },
    isEmpty: () => strokes.length === 0,
    resize: size,
    toBlob: () => canvasBlob(canvas, "image/png"),
  };
}
