// Geometry is expressed on an 800 × 480 specimen slide. A pixel stores one
// optical stack and one material sample, so moving the analyzer needs no rasterization.
(function () {
  'use strict';

  const optics = typeof module === 'object' && module.exports
    ? require('./optics.js') : globalThis.PolarOptics;
  const widthUnits = 800, heightUnits = 480;
  const shadeCount = 16, thicknessCount = 5, stride = shadeCount * thicknessCount;
  const tileSize = 512, mask = tileSize - 1;
  let grainTiles;
  const surfaces = new WeakMap();

  // Always interpolate from the lower y. Reversing the same edge in two
  // adjoining polygons can otherwise round it to opposite sides of a center.
  function crossingX(a, b, y) {
    if (a[1] > b[1]) [a, b] = [b, a];
    return a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]);
  }

  function inside(p, x, y) {
    let hit = false;
    for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
      const a = p[j], b = p[i];
      if ((a[1] > y) !== (b[1] > y) && x < crossingX(a, b, y)) hit = !hit;
    }
    return hit;
  }

  function hitTest(groups, x, y) {
    for (let i = groups.length - 1; i >= 0; i--) {
      const group = groups[i];
      const localX = x - (group.dx ?? 0), localY = y - (group.dy ?? 0);
      if (group.shapes.some(s => inside(s.p, localX, localY))) return group.id;
    }
    return null;
  }

  function limit(value, max) {
    return Math.max(0, Math.min(max, value));
  }

  // Longitudinal cleavage lamellae break up and rejoin along a face. Long
  // features affect local optical thickness; short grooves affect brightness.
  // Both fields tile, so a translated lamella carries its surface with it.
  function makeGrain() {
    const fiber = new Uint8Array(tileSize * tileSize);
    const smooth = new Uint8Array(fiber.length);
    let seed = 7324701;
    function random() {
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      return seed / 4294967296;
    }
    const noise = Float32Array.from({length: 512}, () => random() - .5);
    function band(t, period, offset) {
      const f = t / period, i = Math.floor(f), a = f - i;
      const lo = noise[(i + offset) & mask], hi = noise[(i + 1 + offset) & mask];
      return lo + (hi - lo) * a * a * (3 - 2 * a);
    }
    const tau = 2 * Math.PI / tileSize;
    const sine = Float32Array.from({length: tileSize}, (_, i) => Math.sin(tau * i));
    for (let v = 0; v < tileSize; v++) {
      for (let u = 0; u < tileSize; u++) {
        const t = v + .85 * sine[(u + (v >> 2)) & mask] + .45 * sine[(3 * u - v) & mask];
        const drift = band(t, 16, 31) + .60 * band(t, 32, 99);
        const ridges = band(t, 2, 139);
        const breakage = .78 + .40 * sine[(2 * u + 11 * v) & mask];
        const groove = Math.max(0, -ridges - .13) * breakage;
        const fleck = random() - .5;
        const thickness = limit(Math.round(2 + 2.8 * drift + 1.2 * ridges), 4);
        const light = limit(Math.round(9.5 + 6 * ridges - 12 * groove + 4 * fleck + 2.5 * drift), 15);
        const i = v * tileSize + u;
        fiber[i] = thickness * shadeCount + light;
        smooth[i] = limit(Math.round(2 + 1.5 * drift), 4) * shadeCount +
          limit(Math.round(10 + 3 * ridges - 5 * groove + 3 * fleck), 15);
      }
    }
    return { fiber, smooth };
  }

  function longestEdgeAngle(points) {
    let longest = -1, angle = 0;
    for (let i = 0; i < points.length; i++) {
      const a = points[i], b = points[(i + 1) % points.length];
      const dx = b[0] - a[0], dy = b[1] - a[1], d = dx * dx + dy * dy;
      if (d > longest) {
        longest = d;
        angle = Math.atan2(dy, dx);
      }
    }
    return angle;
  }

  function material(shape, dx, dy) {
    const angle = Number.isFinite(shape.grainAxis) ? shape.grainAxis * Math.PI / 180 : longestEdgeAngle(shape.p);
    const c = Math.cos(angle) * 1.5, s = Math.sin(angle) * 1.5;
    const [px, py] = shape.p[0];
    return {
      c, s, tile: shape.texture === 'smooth' ? grainTiles.smooth : grainTiles.fiber,
      offsetU: 8192 + px * 4.3 + py * 1.7 - dx * c - dy * s,
      offsetV: 8192 + px * 1.2 - py * 3.2 + dx * s - dy * c
    };
  }

  // Horizontal spans follow the same half-open rule as point picking. A pixel
  // centered exactly on a shared facet edge belongs to a single retarder.
  function rasterize(points, dx, dy, width, height, span) {
    const p = points.map(([x, y]) => [(x + dx) * width / widthUnits, (y + dy) * height / heightUnits]);
    let low = height, high = 0;
    for (const point of p) {
      low = Math.min(low, point[1]);
      high = Math.max(high, point[1]);
    }
    const xs = [];
    const bottom = Math.min(height, Math.ceil(high - .5));
    for (let y = Math.max(0, Math.ceil(low - .5)); y < bottom; y++) {
      xs.length = 0;
      const scan = y + .5;
      for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
        const a = p[j], b = p[i];
        if ((a[1] > scan) !== (b[1] > scan)) {
          xs.push(crossingX(a, b, scan));
        }
      }
      xs.sort((a,b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) {
        const x0 = Math.max(0, Math.ceil(xs[k] - .5)), x1 = Math.min(width, Math.ceil(xs[k + 1] - .5));
        if (x0 < x1) span(y * width + x0, y * width + x1);
      }
    }
  }

  function prepare(groups, width, height) {
    if (!Number.isInteger(width) || !Number.isInteger(height) || width <= 0 || height <= 0) {
      throw new RangeError('Expected positive integer slide dimensions');
    }
    grainTiles ??= makeGrain();
    const ids = new Uint32Array(width * height);
    const faces = new Uint32Array(ids.length);
    const materials = [null], stacks = [[]];
    const layers = new Map();
    for (const group of groups) {
      const dx = group.dx ?? 0, dy = group.dy ?? 0;
      for (const shape of group.shapes) {
        if (shape.p.length < 3) continue;
        const axis = (shape.axis ?? 0) + (group.axis ?? 0);
        const opd = (shape.opd ?? 0) * (group.gain ?? 1);
        const key = axis + '/' + opd;
        if (!layers.has(key)) layers.set(key, new Map());
        const priorToStack = layers.get(key);
        const face = materials.length;
        materials.push(material(shape, dx, dy));
        rasterize(shape.p, dx, dy, width, height, (from, to) => {
          faces.fill(face, from, to);
          while (from < to) {
            const prior = ids[from];
            let end = from + 1;
            while (end < to && ids[end] === prior) end++;
            let next = priorToStack.get(prior);
            if (next === undefined) {
              next = stacks.length;
              priorToStack.set(prior, next);
              stacks.push(stacks[prior].concat({axis, opd}));
            }
            ids.fill(next, from, end);
            from = end;
          }
        });
      }
    }

    // Drop hidden intermediate stacks before spectral sampling. The remaining
    // indices directly address a packed color-and-shade lookup table.
    const visible = [], remap = new Int32Array(stacks.length).fill(-1);
    const stepX = widthUnits / width, stepY = heightUnits / height;
    for (let y = 0, i = 0; y < height; y++) {
      const worldY = (y + .5) * stepY;
      for (let x = 0; x < width; x++, i++) {
        const id = ids[i];
        if (remap[id] < 0) {
          remap[id] = visible.length;
          visible.push(stacks[id]);
        }
        let tone = 0;
        const m = materials[faces[i]];
        if (m) {
          const worldX = (x + .5) * stepX;
          const u = (worldX * m.c + worldY * m.s + m.offsetU) & mask;
          const v = (-worldX * m.s + worldY * m.c + m.offsetV) & mask;
          tone = m.tile[v * tileSize + u];
        }
        ids[i] = remap[id] * stride + tone;
      }
    }
    return { width, height, pixels: ids, stacks: visible };
  }

  function rgba(r, g, b) {
    return 0xff000000 | (b << 16) | (g << 8) | r;
  }

  function fieldColor(angle) {
    const [r, g, b] = optics.color([], angle);
    return [Math.round(10 + .924 * r), Math.round(12 + .92 * g), Math.round(15 + .90 * b)];
  }

  function palette(stacks, angle) {
    const table = new Uint32Array(stacks.length * stride);
    for (let i = 0; i < stacks.length; i++) {
      const stack = stacks[i], base = optics.color(stack, angle);
      const first = i * stride;
      if (!stack.length) {
        table[first] = rgba(...fieldColor(angle));
        continue;
      }
      // Lamellar bands sample up to 1.8% change in the exposed layer's OPD.
      // The two endpoint spectra bracket the nominal spectrum for interpolation.
      const top = stack[stack.length - 1];
      const varied = stack.slice();
      const delta = Math.min(19, Math.abs(top.opd) * .018);
      varied[varied.length - 1] = {axis: top.axis, opd: top.opd - delta};
      const low = optics.color(varied, angle);
      varied[varied.length - 1] = {axis: top.axis, opd: top.opd + delta};
      const high = optics.color(varied, angle);
      for (let t = 0; t < thicknessCount; t++) {
        const w = Math.abs(t - 2) * .5, end = t < 2 ? low : high;
        const r = base[0] + w * (end[0] - base[0]);
        const g = base[1] + w * (end[1] - base[1]);
        const b = base[2] + w * (end[2] - base[2]);
        for (let s = 0; s < shadeCount; s++) {
          const gain = .72 + s * .018;
          table[first + t * shadeCount + s] = rgba(
            Math.round(8 + .96 * r * gain),
            Math.round(10 + .953 * g * gain),
            Math.round(12 + .94 * b * gain)
          );
        }
      }
    }
    return table;
  }

  function paint(canvas, prepared, angle) {
    const {width, height, pixels, stacks} = prepared;
    let surface = surfaces.get(canvas);
    if (!surface || canvas.width !== width || canvas.height !== height ||
        surface.frame.width !== width || surface.frame.height !== height) {
      if (canvas.width !== width) canvas.width = width;
      if (canvas.height !== height) canvas.height = height;
      const context = canvas.getContext('2d');
      const frame = context.createImageData(width, height);
      surface = {context, frame, words: new Uint32Array(frame.data.buffer, frame.data.byteOffset, pixels.length)};
      surfaces.set(canvas, surface);
    }
    const table = palette(stacks, angle), words = surface.words;
    for (let i = 0; i < words.length; i++) words[i] = table[pixels[i]];
    surface.context.putImageData(surface.frame, 0, 0);
  }

  const api = { prepare, paint, hitTest, fieldColor };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else globalThis.PolarRender = api;
})();
