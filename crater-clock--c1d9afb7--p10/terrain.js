/* Original synthetic plate model. Coordinates are fractions of a disc diameter. */
(function (root) {
  "use strict";
  const TAU = 2 * Math.PI;
  const clamp = (n, a, b) => Math.min(b, Math.max(a, n));
  function hash(x, y, seed) {
    let k = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 144269);
    k = Math.imul(k ^ (k >>> 13), 1274126177);
    return ((k ^ (k >>> 16)) >>> 0) / 4294967296;
  }
  function noise(x, y, seed) {
    const i = Math.floor(x), j = Math.floor(y);
    let u = x - i, v = y - j;
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    const a = hash(i, j, seed), b = hash(i + 1, j, seed);
    const c = hash(i, j + 1, seed), d = hash(i + 1, j + 1, seed);
    return a + u * (b - a) + v * (c - a) + u * v * (a - b - c + d);
  }
  function rng(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), a | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const editions = [
    { name: "Ferric Nocturne", seed: 7319, ground: [203, 95, 58], dark: [24, 26, 27], mid: [93, 84, 73], light: [230, 222, 193], azimuth: 306 },
    { name: "Blue Recess", seed: 3821, ground: [104, 146, 163], dark: [19, 34, 46], mid: [63, 83, 94], light: [217, 222, 214], azimuth: 62 },
    { name: "Verdigris Drift", seed: 9053, ground: [149, 164, 125], dark: [20, 35, 30], mid: [75, 90, 70], light: [237, 227, 181], azimuth: 258 }
  ];
  function makeComposition(edition = 0, seed = editions[edition].seed) {
    const random = rng(seed);
    const impacts = [];
    function add(x, y, r, age) {
      impacts.push({x, y, r, age, key: Math.floor(random() * 100000000)});
    }
    const offset = random() * TAU;
    for (let i = 0; i < 8; i++) {
      const angle = offset + i * 2.39;
      const distance = 0.09 + 0.31 * Math.sqrt(i / 7);
      add(0.5 + Math.cos(angle) * distance, 0.5 + Math.sin(angle) * distance,
        0.055 + random() * 0.068, 0.12 + random() * 0.6);
    }
    for (let i = 0; i < 159; i++) {
      const angle = random() * TAU, distance = Math.sqrt(random()) * 0.5;
      add(0.5 + Math.cos(angle) * distance, 0.5 + Math.sin(angle) * distance,
        0.006 + Math.pow(random(), 3.4) * 0.043, random() * 0.73);
    }
    return {format: "crater-clock", version: 1, edition, seed, age: 21,
      azimuth: editions[edition].azimuth, size: 2, impacts};
  }
  function makeGround(n, seed) {
    const base = new Float32Array(n * n), fleck = new Float32Array(n * n);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const k = j * n + i, x = i / (n - 1), y = j / (n - 1);
      const broad = noise(x * 5, y * 5, seed);
      const rock = noise(x * 15 + broad, y * 15 - broad, seed + 2);
      const grit = noise(x * 49 + rock, y * 49 - rock, seed + 5);
      base[k] = (broad - 0.5) * 0.020 + (rock - 0.5) * 0.009 + (grit - 0.5) * 0.002
        + (noise(x * 120, y * 120, seed + 7) - 0.5) * 0.0008;
      fleck[k] = (hash(i, j, seed) - 0.5) * 0.14 + (broad - 0.5) * 0.13 + (grit - 0.5) * 0.06;
    }
    return {n, base, fleck};
  }
  function stamp(h, dust, n, event, weather) {
    const {x, y, r, key} = event;
    const old = clamp(event.age + weather * (1 - event.age), 0, 1);
    const reach = (2.05 - old * 0.28) * r, steps = 256;
    const random = rng(key);
    const phase = Array.from({length: 6}, () => random() * TAU);
    const outline = new Float32Array(steps + 1), rays = new Float32Array(steps + 1);
    for (let a = 0; a <= steps; a++) {
      const t = a / steps * TAU;
      outline[a] = 1 + 0.057 * Math.sin(3 * t + phase[0]) + 0.030 * Math.sin(7 * t + phase[1])
        + 0.023 * Math.cos(13 * t + phase[2]) + 0.011 * Math.sin(23 * t + phase[5]);
      rays[a] = Math.pow(Math.max(0, Math.sin(11 * t + phase[3]) * 0.52
        + Math.cos(7 * t + phase[4]) * 0.48), 2);
    }
    const minX = Math.max(0, Math.floor((x - reach) * (n - 1))), maxX = Math.min(n - 1, Math.ceil((x + reach) * (n - 1)));
    const minY = Math.max(0, Math.floor((y - reach) * (n - 1))), maxY = Math.min(n - 1, Math.ceil((y + reach) * (n - 1)));
    const cx = Math.round(x * (n - 1)), cy = Math.round(y * (n - 1));
    const floor = h[cy * n + cx], amplitude = r * (1 - old * 0.74);
    const width = 0.12 + old * 0.18;
    for (let j = minY; j <= maxY; j++) for (let i = minX; i <= maxX; i++) {
      const dx = i / (n - 1) - x, dy = j / (n - 1) - y;
      const radius = Math.hypot(dx, dy);
      if (radius > reach) continue;
      const a = (Math.atan2(dy, dx) / TAU + 0.5) * steps;
      const ai = Math.min(steps - 1, Math.floor(a)), t = a - ai;
      const d = radius / (r * (outline[ai] + t * (outline[ai + 1] - outline[ai])));
      const ray = rays[ai] + t * (rays[ai + 1] - rays[ai]);
      const basin = Math.max(0, 1 - d * d);
      const rim = Math.exp(-Math.pow((d - 0.92) / width, 2));
      const ejecta = d > 0.93 ? Math.exp(-(d - 0.93) * 4.0) * (0.25 + ray * 0.75) : 0;
      const k = j * n + i, overprint = basin * 0.85 * (1 - old * 0.33);
      h[k] += (floor - h[k]) * overprint + amplitude * (-0.31 * basin + 0.155 * rim + 0.070 * ejecta);
      dust[k] = dust[k] * (1 - overprint) + (0.040 * rim + 0.56 * ejecta) * (1 - old);
    }
  }
  function build(ground, state) {
    const {n, base, fleck} = ground;
    const h = base.slice(), dust = new Float32Array(n * n);
    for (const event of state.impacts) stamp(h, dust, n, event, state.age / 100);
    return {n, h, dust, fleck};
  }
  function raster(field, state, heightOnly = false) {
    const {n, h, dust, fleck} = field, out = new Uint8ClampedArray(n * n * 4);
    const palette = editions[state.edition], light = state.azimuth * Math.PI / 180;
    const lx = Math.sin(light), ly = -Math.cos(light);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const k = j * n + i, offset = k * 4;
      const x = i / (n - 1) * 2 - 1, y = j / (n - 1) * 2 - 1, rho = x * x + y * y;
      if (rho > 1) continue;
      out[offset + 3] = heightOnly ? 255 : Math.min(255, (1 - Math.sqrt(rho)) * n * 170);
      if (heightOnly) {
        const v = clamp(128 + h[k] * 1800, 0, 255);
        out[offset] = out[offset + 1] = out[offset + 2] = v;
        continue;
      }
      const gx = (h[j * n + Math.min(n - 1, i + 1)] - h[j * n + Math.max(0, i - 1)]) * n * 1.9;
      const gy = (h[Math.min(n - 1, j + 1) * n + i] - h[Math.max(0, j - 1) * n + i]) * n * 1.9;
      const z = Math.sqrt(1 - rho);
      const local = (0.36 - gx * lx - gy * ly) / Math.sqrt(1 + gx * gx + gy * gy);
      const sphere = (x * lx + y * ly) * 0.58 + z * 0.55;
      const ink = clamp(0.18 + sphere * 0.39 + local * 0.47 + fleck[k] * 0.9 + dust[k], 0, 1);
      const a = ink < 0.46 ? palette.dark : palette.mid;
      const b = ink < 0.46 ? palette.mid : palette.light;
      const t = ink < 0.46 ? ink / 0.46 : (ink - 0.46) / 0.54;
      for (let ch = 0; ch < 3; ch++) out[offset + ch] = a[ch] + (b[ch] - a[ch]) * t;
    }
    return out;
  }
  const api = {rng, hash, editions, makeComposition, makeGround, stamp, build, raster};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Terrain = api;
})(globalThis);
