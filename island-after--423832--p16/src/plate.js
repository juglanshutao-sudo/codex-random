// A signed shoreline field gives both land and water a common set of depth contours.
const SIZE = 700,
  GRID = 175,
  STEP = SIZE / GRID;
const palette = {
  deep: [19, 50, 57],
  shelf: [28, 65, 70],
  sound: [55, 87, 89],
  sand: [224, 211, 168],
  contour: [164, 150, 112],
  shore: [235, 222, 180],
};
function mix(a, b, t) {
  return a.map((v, i) => v + (b[i] - v) * t);
}
function clamp(x) {
  return Math.max(0, Math.min(1, x));
}
function coastalEdges(terrain) {
  const edges = [];
  for (let i = 0; i < 49; i++) {
    if (terrain[i] !== ".") continue;
    const x = i % 7,
      y = Math.floor(i / 7);
    for (const [dx, dy, ax, ay, bx, by] of [
      [-1, 0, 0, 0, 0, 1],
      [1, 0, 1, 0, 1, 1],
      [0, -1, 0, 0, 1, 0],
      [0, 1, 0, 1, 1, 1],
    ]) {
      const nx = x + dx,
        ny = y + dy;
      if (nx < 0 || nx > 6 || ny < 0 || ny > 6 || terrain[ny * 7 + nx] !== ".")
        edges.push([
          (x + ax) * 100,
          (y + ay) * 100,
          (x + bx) * 100,
          (y + by) * 100,
        ]);
    }
  }
  return edges;
}
let lastTerrain = "";
export function drawPlate(canvas, terrain) {
  if (lastTerrain === terrain) return;
  lastTerrain = terrain;
  canvas.width = canvas.height = SIZE;
  const ctx = canvas.getContext("2d"),
    img = ctx.createImageData(SIZE, SIZE),
    edges = coastalEdges(terrain);
  const field = new Float32Array((GRID + 1) ** 2),
    origin = GRID + 1;
  for (let j = 0; j <= GRID; j++)
    for (let i = 0; i <= GRID; i++) {
      const x = i * STEP,
        y = j * STEP;
      let min = Infinity;
      for (const [x1, y1, x2, y2] of edges) {
        const dx = x - Math.max(x1, Math.min(x2, x)),
          dy = y - Math.max(y1, Math.min(y2, y));
        min = Math.min(min, dx * dx + dy * dy);
      }
      const inside =
        x < SIZE &&
        y < SIZE &&
        terrain[Math.floor(y / 100) * 7 + Math.floor(x / 100)] === ".";
      const coast = (inside ? 1 : -1) * Math.sqrt(min);
      const ripple =
        2.3 * Math.sin(x * 0.076 + y * 0.027) +
        2 * Math.cos(y * 0.09 - x * 0.048) +
        4 * Math.sin(y * 0.025 + x * 0.033);
      field[j * origin + i] = coast + ripple - 2;
    }
  let seed = 323;
  const { deep, shelf, sound, sand, contour, shore } = palette;
  for (let y = 0; y < SIZE; y++) {
    const gy = y / STEP,
      ty = gy % 1,
      base = Math.floor(gy) * origin;
    for (let x = 0; x < SIZE; x++) {
      const gx = x / STEP,
        tx = gx % 1,
        k = base + Math.floor(gx);
      const d =
        (field[k] * (1 - tx) + field[k + 1] * tx) * (1 - ty) +
        (field[k + origin] * (1 - tx) + field[k + origin + 1] * tx) * ty;
      const wave =
        4 * Math.sin(x * 0.026 + y * 0.018) +
        2 * Math.sin(x * 0.065 - y * 0.039);
      let color;
      if (d < 0) {
        const edge = clamp(1 + d / 85);
        color = mix(deep, shelf, edge);
        const h = -d + (1 - edge) * wave;
        const ring = Math.min(h % 13, 13 - (h % 13));
        color = mix(
          color,
          sound,
          clamp((1.25 - ring) * 0.65) * (0.48 + edge * 0.52),
        );
        if (d > -3) color = mix(color, shore, clamp((d + 3) / 2) * 0.8);
      } else {
        const h = d + wave * clamp(d / 24);
        color = mix(sand, shore, clamp(1 - d / 40) * 0.6);
        const interval = 13 + Math.sin(x * 0.009 + y * 0.004) * 1.6,
          rem = (h + 4) % interval;
        color = mix(
          color,
          contour,
          clamp((1.23 - Math.min(rem, interval - rem)) * 0.64),
        );
        if (d < 2) color = mix(color, contour, (1 - d / 2) * 0.7);
      }
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      const grain = (seed / 4294967296 - 0.5) * 6;
      const p = (y * SIZE + x) * 4;
      for (let c = 0; c < 3; c++) img.data[p + c] = color[c] + grain;
      img.data[p + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  // Small engraved wave strokes identify a flooded square even when it once held land.
  ctx.lineWidth = 1.5;
  ctx.strokeStyle = "rgba(209,218,194,.55)";
  for (let i = 0; i < 49; i++) {
    if (terrain[i] !== "x") continue;
    const x = ((i % 7) + 0.5) * 100,
      y = (Math.floor(i / 7) + 0.5) * 100;
    for (let j = -1; j <= 1; j++) {
      ctx.beginPath();
      ctx.moveTo(x - 14, y + j * 6);
      ctx.bezierCurveTo(
        x - 5,
        y - 5 + j * 6,
        x + 4,
        y + 5 + j * 6,
        x + 14,
        y + j * 6,
      );
      ctx.stroke();
    }
  }
}
