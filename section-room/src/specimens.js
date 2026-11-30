(() => {
  "use strict";

  const TAU = 2 * Math.PI;
  const items = [
    { id: "nautilus", name: "鹦鹉螺", en: "Nautilus", note: "弯曲的隔壁沿螺旋排列，外圈留下宽大的住室。" },
    { id: "agate", name: "条带玛瑙", en: "Banded agate", note: "深浅矿物带层层包围偏心的晶洞，纹路随岩壁起伏。" },
    { id: "lotus", name: "莲蓬", en: "Lotus pod", note: "椭圆籽室散布在海绵组织里，部分籽室仍藏着莲子。" }
  ];

  const clamp = value => Math.max(0, Math.min(1, value));
  function smooth(a, b, x) {
    const t = clamp((x - a) / (b - a));
    return t * t * (3 - 2 * t);
  }
  function ridge(distance, width) {
    return Math.exp(-((distance / width) ** 2));
  }
  function hash(x, y) {
    let h = Math.imul(x, 0x1f1f1f1f) ^ Math.imul(y, 0x5a3c8969);
    h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }
  function noise(x, y) {
    const i = Math.floor(x), j = Math.floor(y);
    const u = smooth(0, 1, x - i), v = smooth(0, 1, y - j);
    const top = hash(i, j) * (1 - u) + hash(i + 1, j) * u;
    const bottom = hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u;
    return top + (bottom - top) * v;
  }

  function nautilus(x, y) {
    const dx = (x + 0.18) / 1.01, dy = y + 0.052;
    const r = Math.hypot(dx, dy);
    if (r < 0.012) return 0.66;
    if (r > 1.13) return 0;

    // Unwrap a logarithmic spiral. Every radius belongs to exactly one whorl.
    const growth = 0.165, end = 0.91, outermost = 1.105;
    const radialAngle = Math.log(r / outermost) / growth;
    const angle = Math.atan2(dy, dx) - end;
    const outerAngle = angle + TAU * Math.ceil((radialAngle - angle) / TAU);
    const outer = outermost * Math.exp(growth * outerAngle);
    const inner = outer * Math.exp(-TAU * growth);
    const span = outer - inner;
    const v = clamp((r - inner) / span);
    const lip = -0.085 * Math.sin(Math.PI * v) + 0.044 * Math.sin(TAU * v);
    const fromLip = (lip - outerAngle) * r;
    if (fromLip < -0.008) return 0;

    // The septa meet the spiral walls obliquely. Their spacing grows with the shell.
    const arch = 0.42 * Math.sin(Math.PI * v) - 0.16 * (1 - v);
    const chamber = (outerAngle + 1.13 - arch + 0.055 * Math.sin(outerAngle * 1.7)) / 0.34;
    const lastWall = Math.min(0, Math.round(chamber));
    const fromSeptum = (chamber - lastWall) * 0.34 * r;
    const outerThickness = 0.009 + outer * 0.011;
    const innerThickness = 0.007 + inner * 0.014;
    const grain = noise(dx * 37, dy * 37);
    const nacre = 0.5 + 0.5 * Math.cos(outerAngle * 43 + v * 10 + grain * 0.75);
    let val = 0.115 + 0.095 * grain + 0.04 * nacre + 0.06 * (1 - v);
    val += 0.10 * ridge(r - inner, span * 0.21 + 0.002);
    val += 0.05 * ridge(r - outer, span * 0.16 + 0.002);
    val += 0.15 * ridge(fromSeptum + 0.009, 0.013 + r * 0.021);
    val += 0.58 * ridge(fromSeptum, 0.0045 + r * 0.012);
    val += 0.53 * ridge(r - outer, outerThickness);
    val += 0.52 * ridge(r - inner, innerThickness);
    val += 0.16 * ridge(r - outer + outerThickness * 1.7, outerThickness * 0.46);
    val += 0.58 * ridge(fromLip, 0.014);
    const core = smooth(0.030, 0.073, r);
    return clamp((val * core + 0.64 * (1 - core)) * smooth(-0.008, 0.002, fromLip));
  }

  function agate(x, y) {
    const dx = (x + 0.012 + (y - 0.06) * 0.105) / 0.774, dy = (y - 0.052) / 0.669;
    const a = Math.atan2(dy, dx), r = Math.hypot(dx, dy);
    const edge = 1 + 0.065 * Math.sin(3 * a + 0.26) + 0.043 * Math.cos(5 * a + 0.7)
      + 0.025 * Math.sin(7 * a - 0.8);
    const d = r / edge;
    if (d > 1) return 0;

    // Trace the inner lacing around an off-centre, angular quartz pocket.
    const cx = dx + 0.22, cy = dy + 0.10, ca = Math.atan2(cy, cx);
    const crystalRadius = Math.hypot(cx, cy) / (1 + 0.16 * Math.sin(3 * ca + 0.7)
      + 0.11 * Math.cos(5 * ca) + 0.055 * Math.sin(8 * ca - 0.2));
    const blend = smooth(0.32, 0.98, d);
    const fine = noise(42 * x, 42 * y);
    const waviness = (noise(10 * x + 4, 10 * y) - 0.5) * 0.025;
    const level = crystalRadius * (1 - blend) + d * blend + waviness * (1 - blend * 0.7);
    const phase = level * 11.1 + 0.17 * Math.sin(level * 28) + 0.17 * Math.sin(level * 16 + 1);
    const band = Math.cos(TAU * phase);
    const thin = ridge(Math.sin(Math.PI * (phase + 0.16)), 0.29);
    const veil = Math.cos(phase * 2.63 + 0.4);
    let val = 0.36 + 0.16 * band + 0.10 * veil + 0.26 * thin
      + 0.065 * Math.cos(phase * 3.1 * TAU) + 0.10 * fine;
    // Small planar quartz faces end along straight Voronoi boundaries.
    if (level < 0.43) {
      const qx = (cx + cy * 0.35) * 14, qy = cy * 11;
      let near = 5, next = 5, facet = 0;
      for (let j = -1; j <= 1; j++) {
        for (let i = -1; i <= 1; i++) {
          const u = Math.floor(qx) + i, v = Math.floor(qy) + j;
          const fx = qx - u - 0.18 - 0.64 * hash(u, v);
          const fy = qy - v - 0.18 - 0.64 * hash(v, u + 36);
          const dist = fx * fx + fy * fy;
          if (dist < near) {
            next = near;
            near = dist;
            facet = 0.18 + 0.37 * hash(u + 42, v) + 0.18 * fx - 0.22 * fy;
          } else if (dist < next) next = dist;
        }
      }
      const crystals = facet + 0.24 * ridge(next - near, 0.075)
        + 0.12 * fine + 0.32 * ridge(level - 0.34, 0.085);
      const transition = smooth(0.31, 0.43, level);
      val = crystals * (1 - transition) + val * transition;
    }
    const rind = smooth(0.915, 0.955, d);
    val = val * (1 - rind) + rind * (0.20 + 0.31 * fine + 0.15 * noise(x * 84, y * 84));
    val += 0.34 * ridge(d - 0.934, 0.012) + 0.18 * ridge(d - 0.98, 0.010);
    return clamp(val * smooth(1, 0.988, d));
  }

  // Position, semiaxes, rotation, and seed occupancy of the individual receptacles.
  const sockets = [
    [-0.37,-0.35,0.115,0.095,-0.65,0], [-0.07,-0.45,0.115,0.092,0.21,1],
    [0.24,-0.40,0.108,0.095,0.72,1], [0.48,-0.22,0.087,0.123,-0.64,0],
    [-0.54,-0.12,0.108,0.128,0.22,1], [-0.22,-0.15,0.103,0.122,0.88,1],
    [0.065,-0.18,0.099,0.114,-0.68,0], [0.30,-0.075,0.089,0.116,-0.40,1],
    [0.58,0.06,0.094,0.113,0.23,1], [-0.53,0.17,0.096,0.113,-0.62,0],
    [-0.27,0.13,0.100,0.117,0.24,0], [0.015,0.09,0.112,0.112,-0.58,1],
    [0.32,0.22,0.099,0.126,0.62,0], [-0.34,0.41,0.108,0.094,0.51,1],
    [-0.06,0.36,0.102,0.120,0.15,1], [0.18,0.48,0.093,0.083,-0.42,1]
  ].map(([x, y, rx, ry, angle, seed]) => ({ x, y, rx, ry, c: Math.cos(angle), s: Math.sin(angle), seed }));

  function lotus(x, y) {
    const dx = (x + 0.018 - y * 0.08) / 0.76, dy = (y - 0.012) / 0.68;
    const a = Math.atan2(dy, dx), r = Math.hypot(dx, dy);
    const edge = 1 + 0.050 * Math.sin(3 * a + 0.35) + 0.035 * Math.cos(5 * a + 0.6)
      + 0.022 * Math.sin(7 * a - 0.5);
    const d = r / edge;
    if (d > 1) return 0;
    const fine = noise(80 * x, 80 * y), spongy = noise(34 * x, 34 * y);
    const veins = ridge(Math.sin(a * 16 + r * 1.2 + 2 * noise(x * 5, y * 5)), 0.18);
    let val = 0.42 + 0.12 * fine + 0.18 * spongy + 0.095 * veins * r;
    val -= 0.15 * smooth(0.58, 0.8, spongy);
    val += 0.21 * ridge(d - 0.955, 0.02) - 0.15 * ridge(d - 0.99, 0.02);
    for (const p of sockets) {
      const sx = x - p.x, sy = y - p.y;
      if (Math.abs(sx) > 0.17 || Math.abs(sy) > 0.17) continue;
      const u = (sx * p.c + sy * p.s) / p.rx, v = (sy * p.c - sx * p.s) / p.ry;
      const z = Math.hypot(u * (1 + 0.09 * v), v);
      if (z > 1.3) continue;
      val += 0.22 * ridge(z - 1.03, 0.115) - 0.12 * ridge(z - 1.19, 0.085);
      const interior = smooth(1.01, 0.87, z);
      let cavity = 0.065 + 0.085 * spongy + 0.15 * smooth(0.5, 0.98, z);
      if (p.seed) {
        const seed = Math.hypot((u + 0.08 + 0.08 * v * v) / 0.63, (v - 0.115) / 0.72);
        cavity += 0.34 * smooth(1.06, 0.90, seed) + 0.17 * ridge(seed - 0.88, 0.12);
        cavity -= 0.13 * ridge(u + 0.14 + 0.20 * v * v, 0.105) * smooth(0.83, 0.5, seed);
      }
      val = val * (1 - interior) + cavity * interior;
    }
    return clamp(val * smooth(1, 0.985, d));
  }

  const fields = { nautilus, agate, lotus };
  function make(id, n) {
    if (!Object.prototype.hasOwnProperty.call(fields, id)) throw new RangeError("Unknown specimen: " + id);
    if (!Number.isInteger(n) || n < 1) throw new RangeError("Resolution must be a positive integer.");
    const field = fields[id], pixels = new Float32Array(n * n);
    // Average over the pixel footprint so thin walls survive acquisition at low resolution.
    const offset = 0.5 / n;
    for (let row = 0; row < n; row++) {
      const y = 2 * (row + 0.5) / n - 1;
      for (let col = 0; col < n; col++) {
        const x = 2 * (col + 0.5) / n - 1;
        pixels[row * n + col] = 0.25 * (field(x - offset, y - offset) + field(x + offset, y - offset)
          + field(x - offset, y + offset) + field(x + offset, y + offset));
      }
    }
    return pixels;
  }

  globalThis.Specimens = { items, make };
  if (typeof module !== "undefined" && module.exports) module.exports = globalThis.Specimens;
})();
