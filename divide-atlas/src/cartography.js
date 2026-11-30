(function () {
  'use strict';

  // Valley floors, wooded slopes, open uplands, and pale summit rock.
  const tints = [
    [0.00, 243, 233, 201], [0.12, 235, 226, 194],
    [0.28, 215, 214, 177], [0.45, 190, 201, 163],
    [0.61, 179, 187, 149], [0.75, 201, 192, 151],
    [0.89, 215, 193, 154], [1.00, 235, 214, 180],
  ];

  const clamp = (n, a, b) => Math.max(a, Math.min(b, n));

  function limits(heights) {
    let low = Infinity;
    let high = -Infinity;
    for (const z of heights) {
      low = Math.min(low, z);
      high = Math.max(high, z);
    }
    return [low, high];
  }

  function stepForRange(range) {
    const target = Math.max(range, 1) / 32;
    const magnitude = 10 ** Math.floor(Math.log10(target));
    const choices = [1, 2, 2.5, 4, 5, 10];
    const best = choices.reduce((a, b) =>
      Math.abs(Math.log(target / (a * magnitude))) < Math.abs(Math.log(target / (b * magnitude))) ? a : b);
    return best * magnitude;
  }

  function contourInterval(terrain) {
    const [low, high] = limits(terrain.heights);
    return stepForRange(high - low);
  }

  // A separable cubic resampler interpolates the cell-centred field at print
  // resolution. Clamped edge samples also fill the outside half-cells.
  function kernel(length, cells) {
    const indices = new Int32Array(length * 4);
    const weights = new Float32Array(length * 4);
    for (let i = 0; i < length; i++) {
      const coordinate = (i + 0.5) * cells / length - 0.5;
      const base = Math.floor(coordinate);
      const u = coordinate - base;
      const u2 = u * u;
      const u3 = u2 * u;
      const j = i * 4;
      for (let k = 0; k < 4; k++) indices[j + k] = clamp(base + k - 1, 0, cells - 1);
      weights[j] = -0.5 * u + u2 - 0.5 * u3;
      weights[j + 1] = 1 - 2.5 * u2 + 1.5 * u3;
      weights[j + 2] = 0.5 * u + 2 * u2 - 1.5 * u3;
      weights[j + 3] = -0.5 * u2 + 0.5 * u3;
    }
    return { indices, weights };
  }

  function relief(terrain, flow, basins, low, high) {
    const { w, h, heights } = terrain;
    const size = w * h;
    const colors = new Float32Array(size * 3);
    const east = new Float32Array(size);
    const south = new Float32Array(size);
    const shade = new Float32Array(size);
    const sample = (x, y) => heights[clamp(y, 0, h - 1) * w + clamp(x, 0, w - 1)];
    const range = Math.max(high - low, 1);
    const localScale = Math.min(w, h) / (0.86 * range);
    const warm = flow?.basin[terrain.outlets[1]];
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        const z = heights[i];
        const dx = (sample(x + 1, y) - sample(x - 1, y)) /
          Math.max(1, Math.min(w - 1, x + 1) - Math.max(0, x - 1));
        const dy = (sample(x, y + 1) - sample(x, y - 1)) /
          Math.max(1, Math.min(h - 1, y + 1) - Math.max(0, y - 1));
        const dxWide = (sample(x + 4, y) - sample(x - 4, y)) /
          Math.max(1, Math.min(w - 1, x + 4) - Math.max(0, x - 4));
        const dyWide = (sample(x, y + 4) - sample(x, y - 4)) /
          Math.max(1, Math.min(h - 1, y + 4) - Math.max(0, y - 4));
        east[i] = dx * localScale;
        south[i] = dy * localScale;
        const nx = (0.74 * dx + 0.26 * dxWide) * localScale;
        const ny = (0.74 * dy + 0.26 * dyWide) * localScale;
        const directional = (0.82 * nx + 0.57 * ny) / Math.sqrt(1 + nx * nx + ny * ny);
        // A small convexity term brightens actual spurs and darkens ravines.
        const curvature = clamp((z - (sample(x - 3, y) + sample(x + 3, y) +
          sample(x, y - 3) + sample(x, y + 3)) / 4) * localScale * 0.22, -1, 1);
        shade[i] = directional;
        const light = directional * (directional < 0 ? 41 : 28) + curvature * 6;
        const elevation = clamp((z - low) / range, 0, 1);
        let k = 1;
        while (k < tints.length - 1 && elevation > tints[k][0]) k++;
        const a = tints[k - 1];
        const b = tints[k];
        const f = (elevation - a[0]) / (b[0] - a[0]);
        let r = a[1] + (b[1] - a[1]) * f + light * 1.11;
        let g = a[2] + (b[2] - a[2]) * f + light * 0.95;
        let blue = a[3] + (b[3] - a[3]) * f + light * 0.74;
        if (basins) {
          if (flow.basin[i] === warm) {
            r = r * 0.74 + 210 * 0.26 + 13;
            g = g * 0.78 + 166 * 0.22;
            blue = blue * 0.76 + 117 * 0.24 - 4;
          } else {
            r = r * 0.74 + 135 * 0.26 - 3;
            g = g * 0.78 + 191 * 0.22;
            blue = blue * 0.76 + 167 * 0.24 + 4;
          }
        }
        colors[i * 3] = r;
        colors[i * 3 + 1] = g;
        colors[i * 3 + 2] = blue;
      }
    }
    return { colors, east, south, shade };
  }

  function paintRelief(ctx, width, height, w, h, colors) {
    const img = ctx.createImageData(width, height);
    const bytes = img.data;
    const hor = kernel(width, w);
    const vert = kernel(height, h);
    const scanline = new Float32Array(w * 3);
    // Seeded grain is printed in the same place on each redraw.
    let grainState = 12761291;
    let dest = 0;
    for (let y = 0; y < height; y++) {
      const v = y * 4;
      const a = vert.indices[v] * w * 3;
      const b = vert.indices[v + 1] * w * 3;
      const c = vert.indices[v + 2] * w * 3;
      const d = vert.indices[v + 3] * w * 3;
      for (let i = 0; i < scanline.length; i++) {
        scanline[i] = colors[a + i] * vert.weights[v] + colors[b + i] * vert.weights[v + 1] +
          colors[c + i] * vert.weights[v + 2] + colors[d + i] * vert.weights[v + 3];
      }
      for (let x = 0; x < width; x++) {
        const k = x * 4;
        const p = hor.indices[k] * 3;
        const q = hor.indices[k + 1] * 3;
        const r = hor.indices[k + 2] * 3;
        const s = hor.indices[k + 3] * 3;
        const u = hor.weights[k], v1 = hor.weights[k + 1], u2 = hor.weights[k + 2], v2 = hor.weights[k + 3];
        grainState = (Math.imul(1664525, grainState) + 1013904223) | 0;
        const grain = ((grainState >>> 24) - 127.5) * 0.040;
        bytes[dest++] = scanline[p] * u + scanline[q] * v1 + scanline[r] * u2 + scanline[s] * v2 + grain;
        bytes[dest++] = scanline[p + 1] * u + scanline[q + 1] * v1 + scanline[r + 1] * u2 + scanline[s + 1] * v2 + grain;
        bytes[dest++] = scanline[p + 2] * u + scanline[q + 2] * v1 + scanline[r + 2] * u2 + scanline[s + 2] * v2 + grain;
        bytes[dest++] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
  }

  // The short slope strokes follow measured aspect. Flat land receives none.
  function slopeStrokes(ctx, w, h, field) {
    const { east, south, shade } = field;
    let seed = 396703;
    const rand = () => {
      seed = (Math.imul(1664525, seed) + 1013904223) | 0;
      return (seed >>> 0) / 4294967296;
    };
    ctx.lineCap = 'round';
    for (const lit of [false, true]) {
      ctx.beginPath();
      for (let gy = 0; gy < h; gy += 0.65) {
        for (let gx = 0; gx < w; gx += 0.65) {
          const x = gx + rand() * 0.65;
          const y = gy + rand() * 0.65;
          const i = Math.min(h - 1, Math.floor(y)) * w + Math.min(w - 1, Math.floor(x));
          const dx = east[i], dy = south[i];
          const slope = Math.hypot(dx, dy);
          if ((shade[i] > 0) !== lit || slope < 0.55 || rand() > Math.min(0.42, slope * 0.11)) continue;
          const length = (0.28 + rand() * 0.56) * Math.min(1.4, slope) / slope;
          ctx.moveTo(x, y);
          ctx.lineTo(x + dx * length, y + dy * length);
        }
      }
      ctx.lineWidth = 0.075;
      ctx.strokeStyle = lit ? 'rgba(255,246,214,0.27)' : 'rgba(69,65,44,0.17)';
      ctx.stroke();
    }
  }

  function pad(field, w, h) {
    const stride = w + 2;
    const result = new Float64Array(stride * (h + 2));
    for (let y = 0; y < h + 2; y++) {
      const row = clamp(y - 1, 0, h - 1) * w;
      for (let x = 0; x < stride; x++) result[y * stride + x] = field[row + clamp(x - 1, 0, w - 1)];
    }
    return result;
  }

  function softPath(ctx, points, closed) {
    if (points.length < 2) return;
    const n = points.length;
    const start = points[0], last = points[n - 1];
    if (closed) ctx.moveTo((last.x + start.x) / 2, (last.y + start.y) / 2);
    else ctx.moveTo(start.x, start.y);
    for (let i = closed ? 0 : 1; i < (closed ? n : n - 1); i++) {
      const p = points[i], q = points[(i + 1) % n];
      ctx.quadraticCurveTo(p.x, p.y, (p.x + q.x) / 2, (p.y + q.y) / 2);
    }
    if (closed) ctx.closePath();
    else ctx.lineTo(last.x, last.y);
  }

  // Marching squares, stitching on shared edge IDs; the bilinear saddle
  // determinant chooses connectivity when all four edges intersect.
  function isoline(ctx, grid, w, h, level, labelPaths) {
    const stride = w + 2;
    const nodes = new Map();
    function node(origin, vertical) {
      const key = 2 * origin + Number(vertical);
      let point = nodes.get(key);
      if (point) return point;
      const start = grid[origin];
      const t = (level - start) / (grid[origin + (vertical ? stride : 1)] - start);
      point = {
        x: origin % stride - 0.5 + (vertical ? 0 : t),
        y: Math.floor(origin / stride) - 0.5 + (vertical ? t : 0),
        links: [], visited: false,
      };
      nodes.set(key, point);
      return point;
    }
    const join = (p, q) => { p.links.push(q); q.links.push(p); };
    for (let y = 0; y <= h; y++) {
      for (let x = 0; x <= w; x++) {
        const a = y * stride + x, b = a + 1, d = a + stride, c = d + 1;
        const aa = grid[a] >= level, bb = grid[b] >= level, cc = grid[c] >= level, dd = grid[d] >= level;
        if (aa === bb && aa === cc && aa === dd) continue;
        const edges = [];
        if (aa !== bb) edges.push(node(a, false));
        if (bb !== cc) edges.push(node(b, true));
        if (cc !== dd) edges.push(node(d, false));
        if (dd !== aa) edges.push(node(a, true));
        if (edges.length === 2) join(edges[0], edges[1]);
        else if ((grid[a] - level) * (grid[c] - level) >= (grid[b] - level) * (grid[d] - level)) {
          join(edges[0], edges[1]); join(edges[2], edges[3]);
        } else {
          join(edges[0], edges[3]); join(edges[1], edges[2]);
        }
      }
    }
    function trace(start) {
      const points = [];
      let p = start, previous = null;
      while (p && !p.visited) {
        p.visited = true;
        points.push(p);
        const next = p.links[0] === previous ? p.links[1] : p.links[0];
        previous = p;
        p = next;
      }
      softPath(ctx, points, p === start);
      if (labelPaths && points.length > 4) labelPaths.push({ points, level });
    }
    ctx.beginPath();
    for (const p of nodes.values()) if (p.links.length === 1 && !p.visited) trace(p);
    for (const p of nodes.values()) if (!p.visited) trace(p);
    ctx.stroke();
  }

  function contours(ctx, terrain, low, high, labelPaths) {
    const { w, h, heights } = terrain;
    const grid = pad(heights, w, h);
    const step = stepForRange(high - low);
    for (let i = Math.ceil(low / step); i * step <= high; i++) {
      const index = i % 5 === 0;
      ctx.lineWidth = index ? 0.156 : 0.083;
      ctx.strokeStyle = index ? 'rgba(91,76,53,0.66)' : 'rgba(108,94,63,0.41)';
      isoline(ctx, grid, w, h, i * step, index ? labelPaths : null);
    }
  }

  function contourLabels(ctx, paths, terrain, width, height, ratio) {
    const sx = width / terrain.w, sy = height / terrain.h;
    const fontSize = clamp(width / 65, 11, 13);
    const project = cell => ({
      x: (cell % terrain.w + 0.5) * sx,
      y: (Math.floor(cell / terrain.w) + 0.5) * sy
    });
    const pass = project(terrain.pass);
    const clearances = [34, 49, 72, 72];
    const marks = [terrain.pass, terrain.source, ...terrain.outlets].map(project);
    const candidates = [];
    ctx.save();
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.font = 'italic ' + fontSize + 'px Georgia, "Times New Roman", serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (const { points, level } of paths) {
      const label = Number(level.toPrecision(10)) + ' m';
      const half = ctx.measureText(label).width / 2 + 2;
      const reach = Math.max(2, Math.ceil(half / Math.min(sx, sy)));
      for (let i = reach; i < points.length - reach; i += 2) {
        const a = points[i - 1], b = points[i], c = points[i + 1];
        // Midpoint and tangent of the same quadratic segment used by softPath.
        const x = (a.x + 6 * b.x + c.x) * sx / 8;
        const y = (a.y + 6 * b.y + c.y) * sy / 8;
        const dx = (c.x - a.x) * sx, dy = (c.y - a.y) * sy;
        if (Math.abs(dx) < Math.abs(dy) * 0.5 || (!dx && !dy)) continue;
        const angle = Math.atan(dy / dx);
        const ux = Math.cos(angle), uy = Math.sin(angle);
        // Test the supporting line on both sides across the width of the type.
        const ends = [points[i - reach], points[i + reach]];
        if (ends.some(p => {
          const ex = p.x * sx - x, ey = p.y * sy - y;
          return Math.abs(ex * uy - ey * ux) > fontSize * 0.28 ||
            Math.abs(ex * ux + ey * uy) < half * 0.55;
        })) continue;
        const rx = half * ux + fontSize * Math.abs(uy) / 2;
        const ry = half * Math.abs(uy) + fontSize * ux / 2;
        if (x - rx < 16 || x + rx > width - 16 || y - ry < 25 || y + ry > height - 30) continue;
        if (marks.some((mark, j) => Math.abs(x - mark.x) < rx + clearances[j] &&
          Math.abs(y - mark.y) < ry + 26)) continue;
        candidates.push({ x, y, angle, label });
      }
    }
    const anchors = [[pass.x, pass.y], [width * 0.28, height * 0.25],
      [width * 0.78, height * 0.48], [width * 0.31, height * 0.75]];
    const count = width < 480 ? 2 : width < 700 ? 3 : 4;
    const placed = [];
    ctx.strokeStyle = 'rgba(250,242,217,0.94)';
    ctx.lineWidth = 2.4;
    ctx.fillStyle = '#594a33';
    for (const [ax, ay] of anchors.slice(0, count)) {
      let best, bestScore = Infinity;
      for (const p of candidates) {
        if (placed.some(q => q.label === p.label || Math.hypot(q.x - p.x, q.y - p.y) < width * 0.16)) continue;
        const score = Math.hypot(ax - p.x, ay - p.y) + Math.abs(p.angle) * fontSize;
        if (score < bestScore) { best = p; bestScore = score; }
      }
      if (!best) continue;
      placed.push(best);
      ctx.save();
      ctx.translate(best.x, best.y);
      ctx.rotate(best.angle);
      ctx.strokeText(best.label, 0, 0);
      ctx.fillText(best.label, 0, 0);
      ctx.restore();
    }
    ctx.restore();
  }

  function streams(ctx, terrain, flow) {
    const { w, h } = terrain;
    const { accumulation, next } = flow;
    const threshold = Math.max(2, Math.round(w * h * 0.0032));
    const upstream = new Uint8Array(next.length);
    for (let i = 0; i < next.length; i++) {
      if (accumulation[i] >= threshold && next[i] >= 0) upstream[next[i]]++;
    }
    const reaches = [];
    for (let i = 0; i < next.length; i++) {
      if (accumulation[i] < threshold || upstream[i] === 1 || next[i] < 0) continue;
      const points = [];
      let cell = i;
      do {
        points.push({ x: cell % w + 0.5, y: Math.floor(cell / w) + 0.5 });
        cell = next[cell];
      } while (cell >= 0 && next[cell] >= 0 && upstream[cell] === 1);
      if (cell < 0) continue;
      const end = { x: cell % w + 0.5, y: Math.floor(cell / w) + 0.5 };
      points.push(end);
      if (next[cell] < 0) {
        if (end.x === 0.5 || end.x === w - 0.5) {
          points.push({ x: end.x === 0.5 ? 0 : w, y: end.y });
        } else if (end.y === 0.5 || end.y === h - 0.5) {
          points.push({ x: end.x, y: end.y === 0.5 ? 0 : h });
        }
      }
      const width = Math.min(0.80, 0.10 + 0.084 * Math.log2(accumulation[i] / threshold + 1));
      reaches.push({ points, width });
    }
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    for (const lining of [true, false]) {
      for (const { points, width } of reaches) {
        ctx.beginPath();
        softPath(ctx, points, false);
        ctx.lineWidth = lining ? width + 0.14 : width;
        ctx.strokeStyle = lining ? 'rgba(248,238,206,0.72)' :
          (width > 0.4 ? 'rgba(48,113,118,0.91)' : 'rgba(64,124,126,0.78)');
        ctx.stroke();
      }
    }
  }

  function draw(canvas, terrain, flow, options = {}) {
    const ctx = canvas.getContext('2d');
    const { width, height } = canvas;
    if (!ctx || !width || !height) return;
    const { w, h, heights } = terrain;
    const logicalWidth = options.logicalWidth || canvas.clientWidth || width;
    const labelPaths = options.contours !== false && logicalWidth >= 260 ? [] : null;
    const [low, high] = limits(heights);
    const basins = Boolean(options.basins && flow?.basin);
    const field = relief(terrain, flow, basins, low, high);
    ctx.save();
    try {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      paintRelief(ctx, width, height, w, h, field.colors);
      ctx.scale(width / w, height / h);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      slopeStrokes(ctx, w, h, field);
      if (options.contours !== false) contours(ctx, terrain, low, high, labelPaths);
      if (basins) {
        ctx.strokeStyle = 'rgba(76,80,62,0.68)';
        ctx.lineWidth = 0.21;
        ctx.setLineDash([0.64, 0.50]);
        const mid = (flow.basin[terrain.outlets[0]] + flow.basin[terrain.outlets[1]]) / 2;
        isoline(ctx, pad(flow.basin, w, h), w, h, mid);
        ctx.setLineDash([]);
      }
      if (flow) streams(ctx, terrain, flow);
      if (labelPaths) {
        const ratio = width / logicalWidth;
        contourLabels(ctx, labelPaths, terrain, logicalWidth, height / ratio, ratio);
      }
    } finally {
      ctx.restore();
    }
  }

  const api = { draw, contourInterval };
  globalThis.Cartography = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
