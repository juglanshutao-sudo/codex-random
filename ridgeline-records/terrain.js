/* Ridgeline Records • deterministic terrain and cartographic rendering */
(function (root) {
  'use strict';

  const seaLevel = 0.30;
  const cols = 301;
  const rows = 211;
  const cache = new WeakMap();
  const clamp = (n, low, high) => Math.max(low, Math.min(high, n));
  const mix = (a, b, t) => a + (b - a) * t;
  const ease = t => t * t * (3 - 2 * t);

  function randomSource(seed) {
    let state = (seed ^ 0x5ebcd821) >>> 0;
    return function () {
      state = (state + 0x6d2b79f5) >>> 0;
      let n = Math.imul(state ^ (state >>> 15), state | 1);
      n ^= n + Math.imul(n ^ (n >>> 7), n | 61);
      return ((n ^ (n >>> 14)) >>> 0) / 4294967296;
    };
  }

  function noiseSource(random) {
    const size = 128;
    const values = new Float32Array(size * size);
    for (let i = 0; i < values.length; i++) values[i] = random() * 2 - 1;
    return function (x, y) {
      const ix = Math.floor(x), iy = Math.floor(y);
      const dx = ease(x - ix), dy = ease(y - iy);
      const x1 = ix & 127, x2 = (ix + 1) & 127;
      const y1 = (iy & 127) * size, y2 = ((iy + 1) & 127) * size;
      return mix(mix(values[y1 + x1], values[y1 + x2], dx),
                 mix(values[y2 + x1], values[y2 + x2], dx), dy);
    };
  }

  // Each elliptical shoulder or summit is warped by the same continuous
  // displacement field, so the high ridges follow the geometry of the coast.
  function hill(x, y, rx, ry, angle, amplitude) {
    const c = Math.cos(angle), s = Math.sin(angle);
    return { x, y, a: c / rx, b: s / rx, c: -s / ry, d: c / ry, amplitude };
  }

  function hillsAt(hills, x, y) {
    let highest = 0;
    for (const h of hills) {
      const dx = x - h.x, dy = y - h.y;
      const u = dx * h.a + dy * h.b, v = dx * h.c + dy * h.d;
      const value = h.amplitude * Math.exp(-(u * u + v * v));
      const overlap = Math.max(0, .055 - Math.abs(highest - value));
      highest = Math.max(highest, value) + (value > .025 ? overlap * overlap / .22 : 0);
    }
    return highest;
  }

  function landscape(preset, random) {
    let shelves, summits;
    if (preset === 'ridge') {
      shelves = [
        [.44,.51,.45,.19,-.59,.48], [.29,.59,.18,.19,-.28,.49],
        [.60,.38,.22,.18,-.35,.47], [.82,.66,.077,.079,-.3,.32],
        [.18,.28,.068,.064,.4,.35]
      ];
      summits = [
        [.32,.58,.18,.062,-.53,.39], [.48,.48,.14,.054,-.68,.47],
        [.61,.33,.19,.061,-.47,.39], [.36,.43,.09,.052,.48,.21],
        [.54,.56,.10,.054,.51,.24], [.68,.41,.082,.049,.68,.28]
      ];
    } else if (preset === 'caldera') {
      shelves = [
        [.49,.49,.35,.32,-.24,.62], [.29,.58,.17,.20,-.41,.53],
        [.69,.40,.14,.20,-.28,.5], [.78,.72,.069,.055,-.15,.35]
      ];
      summits = [
        [.32,.38,.14,.065,-.62,.32], [.46,.28,.15,.065,-.17,.28],
        [.64,.38,.13,.066,.82,.33], [.62,.63,.14,.068,-.72,.28],
        [.42,.69,.14,.07,.22,.29], [.31,.58,.13,.06,1.24,.28]
      ];
    } else {
      shelves = [
        [.323,.558,.231,.258,-.40,.51], [.242,.682,.156,.131,-.48,.42],
        [.380,.425,.151,.184,.36,.44], [.664,.386,.167,.226,.54,.49],
        [.735,.505,.109,.106,.53,.38], [.736,.736,.085,.055,-.50,.37],
        [.15,.292,.065,.052,-.41,.36]
      ];
      summits = [
        [.327,.563,.145,.095,-.69,.425], [.391,.453,.11,.078,-.52,.33],
        [.275,.673,.116,.070,-.64,.24], [.233,.487,.091,.05,.67,.21],
        [.645,.361,.114,.086,.61,.36], [.710,.467,.11,.064,.67,.24],
        [.71,.301,.069,.045,-.52,.20], [.731,.733,.05,.03,-.49,.13]
      ];
    }
    const vary = values => values.map(([x,y,rx,ry,rotation,amplitude]) =>
      hill(x + (random() - .5) * .021, y + (random() - .5) * .025,
           rx * (.96 + random() * .08), ry * (.96 + random() * .08),
           rotation + (random() - .5) * .20, amplitude));
    return { shelves: vary(shelves), summits: vary(summits) };
  }

  function generate(seed, preset) {
    seed = Math.trunc(Number(seed));
    if (!Number.isFinite(seed)) seed = 4817;
    preset = ['archipelago', 'caldera', 'ridge'].includes(preset) ? preset : 'archipelago';
    const random = randomSource(seed);
    const noise = noiseSource(random);
    const { shelves, summits } = landscape(preset, random);
    const phase = (seed - 4817) * 2.399963;
    const orientation = Math.sin(phase) * .62;
    const sin = Math.sin(orientation), cos = Math.cos(orientation);
    const offsetX = .036 * Math.sin(phase * .73);
    const offsetY = .045 * Math.sin(phase * .61);
    const grid = new Float32Array(cols * rows);

    for (let j = 0; j < rows; j++) {
      const y = j / (rows - 1);
      for (let i = 0; i < cols; i++) {
        const x = i / (cols - 1);
        // Broad displacement sets up headlands. Progressively narrower scales
        // give the same shore its inlets and shaping all the way to the summit.
        const centeredX = x - .5, centeredY = y - .5;
        const tx = .5 + centeredX * cos - centeredY * sin + offsetX;
        const ty = .5 + centeredX * sin + centeredY * cos + offsetY;
        const wx = tx + .067 * noise(4.5*x, 3.5*y) + .024 * noise(10*x+27, 9*y)
                     + .016 * noise(24*x, 18*y+32) + .006 * noise(41*x+17*y, 39*y-12*x);
        const wy = ty + .086 * noise(3.8*x+16, 3.6*y+9) + .034 * noise(9*x, 8*y+41)
                     + .022 * noise(20*x+17, 19*y) + .010 * noise(42*y-13*x, 38*x+9*y);
        const shelf = hillsAt(shelves, wx, wy);
        const peaks = hillsAt(summits, wx, wy);
        const rock = .047 * noise(8.5*wx, 7.1*wy+31)
                   + .024 * noise(17*wx+8, 14*wy)
                   + .017 * noise(32*wx+12*wy, 26*wy-8*wx+6)
                   + .007 * noise(61*wx-15*wy+12, 46*wy+12*wx);
        let height = .104 + .027 * noise(3.3*x+3, 3.5*y+19)
                   + shelf + peaks + rock * Math.min(1, shelf * 5);
        if (preset === 'archipelago') {
          const channelX = .513 + .16 * (wy - .45) + .013 * Math.sin(wy * 16);
          const across = (wx - channelX) / .040;
          const along = (wy - .44) / .20;
          height -= .20 * Math.exp(-across * across - along * along * along * along);
        } else if (preset === 'caldera') {
          const u = (wx - .485) / .154, v = (wy - .477) / .143;
          const radius = u*u + v*v;
          height -= .59 * Math.exp(-1.35 * radius * radius);
        }
        // The outer shelf falls away to deep water at the sheet edges.
        const margin = Math.min(x * 1.5, (1-x) * 1.5, y, 1-y);
        height = mix(.102 + .014 * noise(x*4+39, y*4), height,
                     ease(clamp(margin / .12, 0, 1)));
        grid[j * cols + i] = clamp(height, 0, .995);
      }
    }

    function sample(x, y) {
      const fx = clamp(x, 0, 1) * (cols - 1);
      const fy = clamp(y, 0, 1) * (rows - 1);
      const i = Math.min(cols - 2, Math.floor(fx));
      const j = Math.min(rows - 2, Math.floor(fy));
      const a = j * cols + i;
      return mix(mix(grid[a], grid[a+1], fx-i),
                 mix(grid[a+cols], grid[a+cols+1], fx-i), fy-j);
    }
    return { seed, preset, cols, rows, grid, sample };
  }

  // Marching squares. Shared edge identifiers connect adjacent cells into a
  // continuous contour with a single join, including at ambiguous saddle cells.
  const cases = [
    [], [3,0], [0,1], [3,1], [1,2], null, [0,2], [3,2],
    [2,3], [0,2], null, [1,2], [1,3], [0,1], [3,0], []
  ];

  function contours(model, level) {
    const { grid, cols: w, rows: h } = model;
    const nodes = new Map();
    function crossing(edge, i, j, a) {
      const horizontal = edge === 0 || edge === 2;
      if (edge === 1) { i++; a++; }
      if (edge === 2) { j++; a += w; }
      const id = a * 2 + (horizontal ? 0 : 1);
      let point = nodes.get(id);
      if (!point) {
        const next = a + (horizontal ? 1 : w);
        const t = (level - grid[a]) / (grid[next] - grid[a]);
        point = {
          x: (i + (horizontal ? t : 0)) / (w-1),
          y: (j + (horizontal ? 0 : t)) / (h-1),
          links: [], visited: false
        };
        nodes.set(id, point);
      }
      return point;
    }

    for (let j = 0; j < h-1; j++) {
      for (let i = 0; i < w-1; i++) {
        const a = j*w+i;
        const nw = grid[a], ne = grid[a+1], sw = grid[a+w], se = grid[a+w+1];
        const mask = (nw >= level ? 1 : 0) | (ne >= level ? 2 : 0)
                   | (se >= level ? 4 : 0) | (sw >= level ? 8 : 0);
        if (mask === 0 || mask === 15) continue;
        let edges = cases[mask];
        if (!edges) {
          const centerHigh = ((nw + ne + se + sw) * .25) >= level;
          edges = ((mask === 5) === centerHigh) ? [0,1,2,3] : [0,3,1,2];
        }
        for (let n = 0; n < edges.length; n += 2) {
          const first = crossing(edges[n], i, j, a);
          const second = crossing(edges[n+1], i, j, a);
          first.links.push(second);
          second.links.push(first);
        }
      }
    }
    const lines = [];
    function trace(start) {
      if (start.visited) return;
      const points = [];
      let current = start, previous = null;
      do {
        current.visited = true;
        points.push(current.x, current.y);
        const next = current.links[0] !== previous ? current.links[0] : current.links[1];
        previous = current;
        current = next;
      } while (current && !current.visited);
      if (current === start) points.push(start.x, start.y);
      if (points.length >= 6) lines.push(new Float32Array(points));
    }
    nodes.forEach(node => { if (node.links.length === 1) trace(node); });
    nodes.forEach(trace);
    return lines;
  }

  function renderData(model, canvas) {
    if (cache.has(model)) return cache.get(model);
    const bands = [];
    for (let index = 0; index <= 34; index++) {
      const level = (index + 5) / 40;
      const coast = index === 7;
      const major = (index - 7) % 4 === 0;
      bands.push({ level, coast, major, lines: contours(model, level) });
    }
    const surface = canvas.ownerDocument ? canvas.ownerDocument.createElement('canvas')
                                         : new canvas.constructor(model.cols, model.rows);
    surface.width = model.cols;
    surface.height = model.rows;
    const ctx = surface.getContext('2d');
    const pixels = ctx.createImageData(surface.width, surface.height);
    const { grid, cols: w, rows: h } = model;
    const colors = [
      [0, 11,42,42], [.13, 12,46,44], [.22, 15,52,48], [.2999, 24,60,51],
      [.30, 34,67,53], [.48, 47,80,59], [.68, 66,92,66],
      [.84, 86,105,74], [1, 109,119,84]
    ];
    const palette = new Float32Array(1024 * 3);
    for (let n = 0; n < 1024; n++) {
      const z = n / 1023;
      let k = 1;
      while (k < colors.length-1 && z > colors[k][0]) k++;
      const a = colors[k-1], b = colors[k];
      const t = (z - a[0]) / (b[0] - a[0]);
      for (let c = 0; c < 3; c++) palette[n*3+c] = mix(a[c+1], b[c+1], t);
    }
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const a = y*w+x;
        const z = grid[a];
        const dx = (grid[a+(x+1<w ? 1:0)] - grid[a-(x ? 1:0)]) * w;
        const dy = (grid[a+(y+1<h ? w:0)] - grid[a-(y ? w:0)]) * h;
        const shadow = clamp(.60 * dx + .76 * dy, -5, 5) * (z < seaLevel ? .8 : 3.2);
        const grain = ((((Math.imul(a+17,0x9e3779b1) >>> 15) & 255)/255)-.5) * 2.3;
        const p = Math.round(z*1023)*3;
        pixels.data[a*4] = palette[p] + shadow + grain;
        pixels.data[a*4+1] = palette[p+1] + shadow * .90 + grain;
        pixels.data[a*4+2] = palette[p+2] + shadow * .66 + grain;
        pixels.data[a*4+3] = 255;
      }
    }
    ctx.putImageData(pixels, 0, 0);
    const data = { surface, bands };
    cache.set(model, data);
    return data;
  }

  function graticule(ctx, width, height) {
    const dx = width / 10, dy = height / 7;
    ctx.beginPath();
    for (let i = 0; i < 10; i++) {
      const x = (i + .5) * dx;
      ctx.moveTo(x, 0); ctx.lineTo(x, height);
    }
    for (let j = 0; j < 7; j++) {
      const y = (j + .5) * dy;
      ctx.moveTo(0, y); ctx.lineTo(width, y);
    }
    ctx.strokeStyle = 'rgba(167,191,149,.115)';
    ctx.lineWidth = .6;
    ctx.stroke();

    ctx.beginPath();
    for (let i = 0; i < 10; i++) {
      for (let j = 0; j < 7; j++) {
        const x = (i + .5) * dx, y = (j + .5) * dy;
        ctx.moveTo(x - 2.1, y); ctx.lineTo(x + 2.1, y);
        ctx.moveTo(x, y - 2.1); ctx.lineTo(x, y + 2.1);
      }
    }
    ctx.strokeStyle = 'rgba(177,195,157,.28)';
    ctx.lineWidth = .65;
    ctx.stroke();
  }

  function draw(canvas, model) {
    if (!canvas || !model || !canvas.width || !canvas.height) return;
    const ctx = canvas.getContext('2d');
    const width = canvas.clientWidth || canvas.width;
    const height = canvas.clientHeight || canvas.height;
    const { surface, bands } = renderData(model, canvas);
    ctx.save();
    ctx.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(surface, 0, 0, width, height);
    graticule(ctx, width, height);
    const scale = clamp(Math.min(width / 660, height / 460), .64, 1.6);
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    for (const band of bands) {
      const deep = band.level < seaLevel;
      ctx.beginPath();
      for (const line of band.lines) {
        ctx.moveTo(line[0]*width, line[1]*height);
        for (let i = 2; i < line.length; i += 2) {
          ctx.lineTo(line[i]*width, line[i+1]*height);
        }
      }
      if (band.coast) {
        ctx.strokeStyle = 'rgba(190,204,158,.88)';
        ctx.lineWidth = 1.13 * scale;
      } else if (deep) {
        ctx.strokeStyle = band.major ? 'rgba(119,159,133,.48)' : 'rgba(107,149,128,.37)';
        ctx.lineWidth = (band.major ? .86 : .64) * scale;
      } else {
        ctx.strokeStyle = band.major ? 'rgba(196,202,152,.78)' : 'rgba(172,190,143,.68)';
        ctx.lineWidth = (band.major ? 1 : .69) * scale;
      }
      ctx.stroke();
    }

    // Place a few values directly on long, gentle sections of their own lines.
    const used = [];
    if (width >= 250 && height >= 165) {
      const compact = width < 500;
      const labels = compact ? [[.2,.25,.22], [.6,.67,.52]]
                             : [[.2,.21,.24], [.4,.30,.77], [.6,.67,.31], [.8,.36,.52]];
      const fontSize = clamp(Math.round(12 * scale), 12, 15);
      const separation = Math.max(compact ? 96 : 80, 82 * scale);
      for (const [value, u, v] of labels) {
        const band = bands.find(b => Math.abs(b.level - value) < .001);
        let best, bestScore = Infinity;
        for (const line of band.lines) {
          if (line.length < 84) continue;
          for (let i = 12; i < line.length-12; i += 8) {
            const x = line[i] * width, y = line[i+1] * height;
            const dx = (line[i+10] - line[i-10]) * width;
            const dy = (line[i+11] - line[i-9]) * height;
            const angle = Math.atan2(dy, dx);
            const tilt = Math.min(Math.abs(angle), Math.PI - Math.abs(angle));
            if (tilt > .64 || x < 26 || x > width-26 || y < 22 || y > height-22) continue;
            if (used.some(p => Math.hypot(p.x-x, p.y-y) < separation)) continue;
            const score = Math.hypot(line[i]-u, line[i+1]-v) + tilt * .045;
            if (score < bestScore) {
              bestScore = score;
              best = { x, y, angle: Math.atan2(dy * Math.sign(dx), Math.abs(dx)) };
            }
          }
        }
        if (best) {
          used.push(best);
          ctx.save();
          ctx.translate(best.x, best.y);
          ctx.rotate(best.angle);
          ctx.font = '600 ' + fontSize + 'px monospace';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          const label = String(Math.round((value - seaLevel) * 2000)).replace('-', '−');
          ctx.lineWidth = fontSize * .36;
          ctx.strokeStyle = '#193a32';
          ctx.strokeText(label, 0, 0);
          ctx.fillStyle = '#e1eacb';
          ctx.fillText(label, 0, 0);
          ctx.restore();
        }
      }
    }
    ctx.restore();
  }

  const api = { seaLevel, generate, draw };
  if (root) root.RidgeTerrain = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : null);
