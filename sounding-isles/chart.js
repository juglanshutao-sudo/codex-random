/* Offline hydrographic chart. The terrain is independent of station positions. */
(() => {
  'use strict';

  const W = 1000, H = 700, STEP = 4, SHORE = 0.88;
  const TAU = Math.PI * 2, RAD = Math.PI / 180;
  const MONO = '"Courier New", monospace';
  const SERIF = 'Georgia, "Noto Serif CJK SC", "Songti SC", SimSun, serif';
  const SANS = '"Noto Sans CJK SC", "PingFang SC", "Microsoft Yahei", sans-serif';
  const INK = '#e7dac0', BRASS = '#c0a878', SIGNAL = '#ff805c';
  const terrainCache = new Map();
  const surfaces = new WeakMap();

  function randomSource(seed) {
    let value = (Number(seed) >>> 0) ^ 0xab15d9f3;
    return () => {
      value = (value + 0x6d2b79f5) >>> 0;
      let z = Math.imul(value ^ (value >>> 15), 1 | value);
      z ^= z + Math.imul(z ^ (z >>> 7), 61 | z);
      return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
    };
  }

  function line(c, x1, y1, x2, y2) {
    c.beginPath();
    c.moveTo(x1, y1);
    c.lineTo(x2, y2);
    c.stroke();
  }

  function circle(c, x, y, r, fill = false) {
    c.beginPath();
    c.arc(x, y, r, 0, TAU);
    if (fill) c.fill();
    else c.stroke();
  }

  function polygon(c, points, fill, stroke) {
    c.beginPath();
    c.moveTo(points[0][0], points[0][1]);
    for (let i = 1; i < points.length; i++) c.lineTo(points[i][0], points[i][1]);
    c.closePath();
    if (fill) { c.fillStyle = fill; c.fill(); }
    if (stroke) { c.strokeStyle = stroke; c.stroke(); }
  }

  // Elliptical shelf and ridge systems. Only the fixed marginal land and shoals
  // influence the topography. Coastlines and navigation targets are unrelated.
  const banks = [
    [-50, 56, 198, 149, -0.37, 1.32], [83, 62, 130, 56, -0.57, 0.46],
    [-36, 208, 86, 126, 0.47, 0.50], [108, 135, 57, 28, -0.47, 0.43],
    [1046, -88, 189, 165, 0.35, 1.17], [858, -38, 126, 52, 0.24, 0.48],
    [1031, 650, 178, 156, -0.55, 1.2], [928, 620, 112, 52, -0.76, 0.41],
    [-37, 696, 142, 132, -0.57, 1.02], [35, 674, 83, 47, -0.54, 0.35],
    [230, 422, 115, 43, -0.92, 0.47], [235, 408, 22, 11, -0.72, 0.52],
    [256, 381, 13, 6, -0.72, 0.43], [207, 450, 16, 8, -0.64, 0.37],
    [704, 191, 126, 43, -0.52, 0.49], [714, 185, 33, 15, -0.5, 0.54],
    [748, 166, 19, 10, -0.63, 0.43], [662, 213, 19, 8, -0.56, 0.38],
    [563, 512, 225, 42, -0.44, 0.36], [418, -35, 90, 95, 0.21, 0.29],
    [1052, 333, 132, 48, 0.5, 0.37], [370, 733, 147, 88, -0.6, 0.32]
  ].map(([x, y, a, b, theta, strength]) =>
    ({x, y, a, b, cs: Math.cos(theta), sn: Math.sin(theta), strength}));

  function createTerrain(seed) {
    const rand = randomSource(seed);
    const p = Array.from({length: 5}, () => rand() * TAU);
    const nx = W / STEP + 1, ny = H / STEP + 1;
    const heights = new Float32Array(nx * ny);
    function elevation(x, y) {
      const xx = x + 13 * Math.sin(y / 49 + p[0]) + 8 * Math.sin((x + y) / 33 + p[1])
                   + 3 * Math.sin(y / 11.7 + x / 39);
      const yy = y + 12 * Math.sin(x / 61 + p[2]) + 5 * Math.sin((y - x) / 26 + p[3])
                   + 2.5 * Math.cos(x / 8.9 - y / 17);
      let z = 0.08 + 0.103 * Math.sin(xx / 129 + yy / 188 + p[4])
                   + 0.069 * Math.cos(yy / 69 - xx / 156)
                   + 0.028 * Math.sin(xx / 41 + yy / 52);
      for (const bank of banks) {
        const dx = xx - bank.x, dy = yy - bank.y;
        const u = (dx * bank.cs + dy * bank.sn) / bank.a;
        const v = (-dx * bank.sn + dy * bank.cs) / bank.b;
        const d2 = u * u + v * v;
        if (d2 < 5) z += bank.strength * Math.exp(-d2);
      }
      return z;
    }
    const tint = document.createElement('canvas');
    tint.width = nx; tint.height = ny;
    const tc = tint.getContext('2d');
    const pixels = tc.createImageData(nx, ny);
    const palette = [
      [-0.2, 12, 30, 37], [0.06, 15, 36, 42], [0.33, 22, 50, 53],
      [0.65, 32, 62, 62], [SHORE - 0.001, 53, 75, 70],
      [SHORE, 73, 85, 74], [1.18, 83, 92, 77], [2.5, 89, 94, 79]
    ];
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const k = j * nx + i, z = elevation(i * STEP, j * STEP);
        heights[k] = z;
        let hi = 1;
        while (hi < palette.length - 1 && z > palette[hi][0]) hi++;
        const a = palette[hi - 1], b = palette[hi];
        const mix = Math.max(0, Math.min(1, (z - a[0]) / (b[0] - a[0])));
        const grain = (rand() - 0.5) * 2.4;
        for (let ch = 0; ch < 3; ch++) {
          pixels.data[k * 4 + ch] = a[ch + 1] + mix * (b[ch + 1] - a[ch + 1]) + grain;
        }
        pixels.data[k * 4 + 3] = 255;
      }
    }
    tc.putImageData(pixels, 0, 0);

    // March each grid cell once, appending interpolated segments to the
    // corresponding isobaths. Each segment is a subpath (no false joins).
    const stepZ = 0.044, loZ = -0.19;
    const levels = Array.from({length: 37}, (_, k) => loZ + k * stepZ);
    levels.push(SHORE);
    const paths = levels.map(() => new Path2D());
    const pairs = [[], [3, 0], [0, 1], [3, 1], [1, 2], [3, 2, 0, 1], [0, 2], [3, 2],
      [2, 3], [0, 2], [0, 3, 1, 2], [1, 2], [1, 3], [0, 1], [0, 3], []];
    for (let j = 0; j < ny - 1; j++) {
      for (let i = 0; i < nx - 1; i++) {
        const at = j * nx + i;
        const verts = [heights[at], heights[at + 1], heights[at + nx + 1], heights[at + nx]];
        const min = Math.min(...verts), max = Math.max(...verts);
        const x = i * STEP, y = j * STEP;
        function segment(k) {
          const z = levels[k];
          const mask = (verts[0] >= z ? 1 : 0) | (verts[1] >= z ? 2 : 0) |
                       (verts[2] >= z ? 4 : 0) | (verts[3] >= z ? 8 : 0);
          const edges = pairs[mask];
          for (let a = 0; a < edges.length; a++) {
            const e = edges[a];
            const t = STEP * (z - verts[e]) / (verts[(e + 1) % 4] - verts[e]);
            const px = x + (e === 0 ? t : e === 1 ? STEP : e === 2 ? STEP - t : 0);
            const py = y + (e === 0 ? 0 : e === 1 ? t : e === 2 ? STEP : STEP - t);
            if (a % 2) paths[k].lineTo(px, py);
            else paths[k].moveTo(px, py);
          }
        }
        for (let k = Math.max(0, Math.ceil((min - loZ) / stepZ));
          k <= Math.min(levels.length - 2, Math.floor((max - loZ) / stepZ)); k++) {
          segment(k);
        }
        if (min <= SHORE && max >= SHORE) segment(levels.length - 1);
      }
    }
    const terrain = {heights, nx, tint, levels, paths};
    if (terrainCache.size >= 3) terrainCache.delete(terrainCache.keys().next().value);
    terrainCache.set(seed, terrain);
    return terrain;
  }

  function heightAt(t, x, y) {
    const ix = Math.round(Math.max(0, Math.min(W, x)) / STEP);
    const iy = Math.round(Math.max(0, Math.min(H, y)) / STEP);
    return t.heights[iy * t.nx + ix];
  }

  function paintRelief(c, t, seed) {
    c.drawImage(t.tint, -STEP / 2, -STEP / 2, W + STEP, H + STEP);
    c.lineCap = 'round';
    for (let k = 0; k < t.levels.length; k++) {
      const z = t.levels[k];
      const coast = k === t.levels.length - 1;
      const major = k % 4 === 0;
      c.strokeStyle = coast ? '#bcbaa0' : z > SHORE ? 'rgba(188,184,151,.52)'
        : major ? 'rgba(137,177,160,.64)' : 'rgba(119,162,150,.43)';
      c.lineWidth = coast ? 1.5 : major ? 1.00 : 0.62;
      c.stroke(t.paths[k]);
    }

    const rand = randomSource(seed + 181);
    // Fine single-direction strokes engraved into land, with a few small
    // concentric ink scratches, leave the navigable water calm.
    c.lineWidth = 0.62;
    c.strokeStyle = 'rgba(196,190,153,.61)';
    c.beginPath();
    for (let i = 0; i < 17000; i++) {
      const x = rand() * W, y = rand() * H, z = heightAt(t, x, y);
      if (z < SHORE + 0.032) continue;
      const len = 1.8 + rand() * 6;
      c.moveTo(x, y);
      c.lineTo(x + len, y - len * 0.61);
    }
    c.stroke();
    c.fillStyle = 'rgba(202,212,181,.22)';
    for (let i = 0; i < 1600; i++) {
      const x = rand() * W, y = rand() * H;
      const s = 0.45 + rand() * 0.65;
      c.fillRect(x, y, s, s);
    }
    // Charted lead-line soundings have a small, lowered fractional digit.
    c.textAlign = 'left';
    for (let row = 0; row < 5; row++) {
      for (let col = 0; col < 7; col++) {
        const x = 63 + col * 146 + rand() * 66, y = 72 + row * 139 + rand() * 56;
        const z = heightAt(t, x, y);
        if (z > 0.70 || x > 815 && y < 193) continue;
        const value = Math.max(2, Math.round(46 - z * 48));
        c.fillStyle = 'rgba(160,189,174,.52)';
        c.font = 'italic 11px Georgia, serif';
        c.fillText(String(value), x, y);
        const length = c.measureText(String(value)).width;
        c.font = 'italic 7px Georgia, serif';
        c.fillText(String(Math.floor(rand() * 10)), x + length + 1, y + 1.5);
      }
    }
  }

  function paintGrid(c) {
    c.lineWidth = 0.65;
    c.strokeStyle = 'rgba(157,192,173,.25)';
    c.setLineDash([1, 4]);
    c.beginPath();
    for (let x = 100; x < W; x += 100) { c.moveTo(x, 0); c.lineTo(x, H); }
    for (let y = 100; y < H; y += 100) { c.moveTo(0, y); c.lineTo(W, y); }
    c.stroke();
    c.setLineDash([]);
    c.strokeStyle = 'rgba(172,191,165,.42)';
    c.lineWidth = 0.7;
    c.beginPath();
    for (let x = 100; x < W; x += 100) for (let y = 100; y < H; y += 100) {
      c.moveTo(x - 2.5, y); c.lineTo(x + 2.5, y);
      c.moveTo(x, y - 2.5); c.lineTo(x, y + 2.5);
    }
    c.stroke();
  }

  function typeSpaced(c, word, x, y, gap) {
    const chars = Array.from(word);
    const widths = chars.map(ch => c.measureText(ch).width);
    let at = x - (widths.reduce((a, b) => a + b, 0) + (chars.length - 1) * gap) / 2;
    c.textAlign = 'left';
    for (let i = 0; i < chars.length; i++) {
      c.fillText(chars[i], at, y);
      at += widths[i] + gap;
    }
  }

  function areaName(c, name, x, y, angle, color) {
    c.save();
    c.translate(x, y); c.rotate(angle * RAD);
    c.font = 'italic 13px ' + SERIF;
    c.fillStyle = color;
    typeSpaced(c, name, 0, 0, 2);
    c.restore();
  }

  function reef(c, x, y) {
    c.save(); c.translate(x, y);
    c.strokeStyle = '#aab7a0'; c.lineWidth = 0.9;
    for (const [dx, dy, r] of [[0, 0, 3.4], [11, -8, 2.7], [-9, 5, 1.8]]) {
      line(c, dx - r, dy, dx + r, dy);
      line(c, dx, dy - r, dx, dy + r);
      line(c, dx - r * 0.66, dy - r * 0.66, dx + r * 0.66, dy + r * 0.66);
      line(c, dx - r * 0.66, dy + r * 0.66, dx + r * 0.66, dy - r * 0.66);
    }
    c.restore();
  }

  function compass(c, x, y) {
    c.save(); c.translate(x, y);
    c.fillStyle = 'rgba(12,33,39,.72)'; circle(c, 0, 0, 29, true);
    c.strokeStyle = 'rgba(183,180,145,.73)'; c.lineWidth = 0.8;
    circle(c, 0, 0, 26.5); circle(c, 0, 0, 23.5);
    for (let i = 0; i < 32; i++) {
      const a = i * TAU / 32, r = i % 4 === 0 ? 19.5 : 22.2;
      line(c, Math.sin(a) * r, -Math.cos(a) * r, Math.sin(a) * 26, -Math.cos(a) * 26);
    }
    for (let i = 0; i < 8; i++) {
      c.save(); c.rotate(i * TAU / 8);
      const r = i % 2 ? 16 : i === 0 ? 35 : 30;
      const d = i % 2 ? 2.3 : 3.8;
      polygon(c, [[0,-r], [d,0], [0,0]], '#b6ae8d', null);
      polygon(c, [[0,-r], [-d,0], [0,0]], '#233e40', '#a3aa91');
      c.restore();
    }
    c.fillStyle = '#dabd8b'; circle(c,0,0,2.3,true);
    c.textAlign = 'center'; c.font = '13px ' + SERIF; c.fillText('N', 0, -40);
    c.restore();
  }

  function chartEdge(c) {
    c.strokeStyle = 'rgba(188,192,160,.53)';
    c.lineWidth = 0.85; c.strokeRect(0.5, 0.5, W - 1, H - 1);
    c.fillStyle = 'rgba(185,193,165,.83)';
    c.font = '9px ' + MONO;
    c.textAlign = 'center';
    c.beginPath();
    for (let x = 10; x < W; x += 10) {
      const n = x % 100 === 0 ? 7 : x % 50 === 0 ? 5 : 2.5;
      c.moveTo(x, 0); c.lineTo(x, n); c.moveTo(x, H); c.lineTo(x, H - n);
      if (x % 200 === 0) c.fillText(String(x).padStart(3, '0'), x, 17);
    }
    for (let y = 10; y < H; y += 10) {
      const n = y % 100 === 0 ? 7 : y % 50 === 0 ? 5 : 2.5;
      c.moveTo(0, y); c.lineTo(n, y); c.moveTo(W, y); c.lineTo(W - n, y);
    }
    c.stroke();
    for (let y = 100; y < H; y += 200) {
      c.save(); c.translate(13, y); c.rotate(-Math.PI / 2);
      c.fillText(String(y).padStart(3, '0'), 0, 0); c.restore();
    }
  }

  function staticChart(c, seed) {
    const t = terrainCache.get(seed) || createTerrain(seed);
    c.save();
    c.beginPath(); c.rect(0, 0, W, H); c.clip();
    paintRelief(c, t, seed); paintGrid(c);
    areaName(c, 'NORTH CAPE', 90, 55, -17, 'rgba(211,206,171,.76)');
    areaName(c, 'Pelagic Sound', 410, 266, -12, 'rgba(175,198,182,.48)');
    areaName(c, 'Greywake Bank', 645, 539, -17, 'rgba(175,198,182,.57)');
    areaName(c, 'SOUTH SPIT', 915, 654, -13, 'rgba(211,206,171,.74)');
    reef(c, 270, 369); reef(c, 652, 223);
    compass(c, 925, 92);
    // Instruments on the lower border double as an actual 100-unit scale.
    c.fillStyle = 'rgba(12,31,37,.80)'; c.fillRect(24, 626, 139, 55);
    c.strokeStyle = 'rgba(174,181,153,.42)'; c.lineWidth = 0.65; c.strokeRect(24, 626, 139, 55);
    c.textAlign = 'left'; c.fillStyle = '#bec4aa'; c.font = '10px ' + MONO;
    c.fillText('0', 36, 649); c.fillText('50', 79, 649); c.fillText('100', 124, 649);
    c.strokeStyle = '#b4b99e'; c.lineWidth = 0.8;
    c.strokeRect(38, 656, 100, 4);
    c.fillStyle = '#b4b99e'; c.fillRect(38, 656, 25, 4); c.fillRect(88, 656, 25, 4);
    c.fillStyle = '#a8b4a0'; c.font = '7px ' + MONO; c.fillText('CHART UNITS', 38, 673);
    chartEdge(c); c.restore();
  }

  // A panoramic frame has room for two measured bottom profiles. Their
  // ordinates match the northings on the map. Bearings retain equal X/Y scale.
  function edgeProfiles(c, seed, extra) {
    if (extra < 60) return;
    const t = terrainCache.get(seed), width = Math.min(185, extra - 7);
    for (const east of [false, true]) {
      const start = east ? W + 4 : -width - 4, end = start + width;
      c.save();
      c.fillStyle = '#132b30'; c.fillRect(start, 0, width, H);
      c.strokeStyle = 'rgba(161,178,149,.42)'; c.lineWidth = 0.8;
      c.strokeRect(start + 0.5, 0.5, width - 1, H - 1);
      const near = east ? start + 7 : end - 7;
      const far = east ? end - 8 : start + 8;
      const top = 46, bottom = H - 41;
      function curve(y) {
        const z = heightAt(t, east ? W : 0, y);
        const depth = Math.max(0,Math.min(1,(SHORE-z)/1.14));
        return near + depth * (far - near);
      }
      c.save();
      c.beginPath(); c.rect(start + 1,top,width - 2,bottom - top); c.clip();
      c.strokeStyle = 'rgba(148,175,153,.19)'; c.lineWidth = 0.7;
      c.setLineDash([2,3]);
      for (let n = 1; n < 4; n++) {
        const x = near + (far - near)*n/4;
        line(c,x,top,x,bottom);
      }
      c.setLineDash([]);
      for (let y = 100; y < H; y += 100) line(c,start + 2,y,end - 2,y);
      c.beginPath(); c.moveTo(near,top);
      for (let y=top; y<=bottom; y+=3) c.lineTo(curve(y),y);
      c.lineTo(near,bottom); c.closePath();
      c.fillStyle = 'rgba(111,154,133,.24)'; c.fill();
      c.strokeStyle = 'rgba(189,194,158,.70)'; c.lineWidth=0.9;
      c.beginPath();
      for (let y=top; y<=bottom; y+=3) {
        if (y===top) c.moveTo(curve(y),y);
        else c.lineTo(curve(y),y);
      }
      c.stroke();
      c.strokeStyle = 'rgba(159,177,144,.33)'; c.lineWidth=0.6; c.beginPath();
      for (let y=top+3; y<bottom-2; y+=5) {
        c.moveTo(near,y);
        c.lineTo(curve(y),y);
      }
      c.stroke(); c.restore();
      c.textAlign='center'; c.fillStyle='#b7b699'; c.font='11px '+SANS;
      c.fillText(east ? '东界剖面' : '西界剖面', (start+end)/2,24,width - 8);
      c.fillStyle='#91a58f'; c.font='9px '+MONO;
      c.fillText(east ? 'X 1000' : 'X 0000',(start+end)/2,H-18,width - 8);
      c.strokeStyle='rgba(170,184,151,.41)';
      line(c,start+5,34,end-5,34); line(c,start+5,H-34,end-5,H-34);
      c.restore();
    }
  }

  function ray(c, ob, activeIndex, boost) {
    if (!Number.isFinite(ob.bearing)) return;
    const selected = ob.stationIndex === undefined || ob.stationIndex === activeIndex;
    const a = ob.bearing * RAD, dx = Math.sin(a), dy = -Math.cos(a);
    const endX = dx > 0.00001 ? (W - ob.x) / dx : dx < -0.00001 ? -ob.x / dx : Infinity;
    const endY = dy > 0.00001 ? (H - ob.y) / dy : dy < -0.00001 ? -ob.y / dy : Infinity;
    const dist = Math.max(0, Math.min(endX, endY));
    c.save();
    c.strokeStyle = selected ? 'rgba(249,184,118,.82)' : 'rgba(211,177,132,.40)';
    c.lineWidth = (selected ? 1.65 : 1.05) * Math.sqrt(boost);
    c.setLineDash([2, 6]); line(c, ob.x, ob.y, ob.x + dx * dist, ob.y + dy * dist);
    c.setLineDash([]); circle(c, ob.x, ob.y, 4.3);
    c.restore();
  }

  function lighthouse(c, station, boost) {
    const {x, y} = station;
    c.save(); c.translate(x, y); c.scale(boost,boost);
    c.lineWidth = 1; c.strokeStyle = 'rgba(225,192,132,.67)';
    circle(c, 0, 0, 16);
    c.fillStyle = '#1a3032'; circle(c, 0, 0, 12.5, true);
    c.lineWidth = 1;
    polygon(c, [[-5,7],[-3,-3],[3,-3],[5,7]], '#e1c692', null);
    c.fillStyle = '#e1c692'; c.fillRect(-3,-7,6,3);
    polygon(c, [[-4,-8],[0,-12],[4,-8]], '#e1c692', null);
    c.strokeStyle = '#d3bb87'; line(c,-7,8,7,8);
    line(c,-6,-5,-10,-6); line(c,6,-5,10,-6);
    const label = [station.code, station.name].filter(Boolean).join(' · ');
    c.font = '12px ' + SANS; c.textAlign = 'left';
    const tw = c.measureText(label).width, tx = x > W - (tw + 44) * boost ? -tw - 22 : 22;
    const ty = y < 35 ? 24 : -9;
    c.fillStyle = 'rgba(14,32,36,.88)'; c.fillRect(tx - 4, ty - 12, tw + 8, 18);
    c.fillStyle = '#dfca9f'; c.fillText(label, tx, ty + 1);
    c.restore();
  }

  function vessel(c, ship, now, pingAt, boost) {
    if (!ship) return;
    const elapsed = now - pingAt;
    c.save(); c.translate(ship.x, ship.y);
    if (pingAt > 0 && elapsed >= 0 && elapsed < 3400) {
      for (let i = 0; i < 3; i++) {
        const t = (elapsed - i * 280) / 2550;
        if (t < 0 || t > 1) continue;
        c.strokeStyle = 'rgba(246,155,103,' + (0.60 * (1 - t)).toFixed(3) + ')';
        c.lineWidth = 1.3 - t * 0.7; circle(c, 0, 0, 12 + t * 161);
      }
    }
    c.scale(boost,boost);
    c.strokeStyle = 'rgba(255,141,97,.44)'; c.lineWidth = 0.9;
    c.setLineDash([2,4]); circle(c,0,0,17); c.setLineDash([]);
    c.fillStyle = 'rgba(10,25,30,.82)'; circle(c,0,0,11.8,true);
    c.rotate((ship.heading || 0) * RAD);
    c.lineWidth = 1.1;
    polygon(c, [[0,-12.5],[6.6,8.5],[0,5.1],[-6.6,8.5]], SIGNAL, '#ffb18a');
    polygon(c, [[0,-9.2],[0,4],[4.7,6.9]], '#b95842', null);
    c.restore();
  }

  function overlay(c, state, now, boost = 1) {
    c.save(); c.beginPath(); c.rect(0, 0, W, H); c.clip();
    for (const ob of state.observations || []) ray(c, ob, state.activeIndex, boost);
    const trail = state.trail || [];
    if (trail.length > 1) {
      c.save(); c.lineCap = 'round'; c.lineJoin = 'round';
      c.lineWidth = 2; c.strokeStyle = 'rgba(248,212,153,.85)';
      c.setLineDash([1,4]); c.beginPath();
      c.moveTo(trail[0].x, trail[0].y);
      for (let i = 1; i < trail.length; i++) c.lineTo(trail[i].x, trail[i].y);
      if (state.ship) c.lineTo(state.ship.x, state.ship.y);
      c.stroke(); c.restore();
    }
    for (const point of state.stations || []) if (point.found) lighthouse(c, point, boost);
    if (state.pin) {
      c.save(); c.translate(state.pin.x,state.pin.y); c.scale(boost,boost);
      c.lineWidth = 1.6;
      polygon(c, [[0,-10],[10,0],[0,10],[-10,0]], 'rgba(56,32,27,.64)', '#ffab85');
      c.strokeStyle = '#ffab85'; line(c,-4,0,4,0); line(c,0,-4,0,4);
      c.restore();
    }
    vessel(c, state.ship, now, state.pingAt || 0, boost);
    c.restore();
  }

  function layout(width, height) {
    // A narrow rim keeps a marker at either end of the world inside the frame.
    const rim = Math.min(8, Math.max(3, Math.min(width, height) * 0.012));
    const scale = Math.max(0.0001, Math.min((width - 2 * rim) / W, (height - 2 * rim) / H));
    return {scale, x: (width - W * scale) / 2, y: (height - H * scale) / 2};
  }

  function draw(canvas, state, now = performance.now()) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const dpr = Math.min(3, window.devicePixelRatio || 1);
    const width = Math.max(1, Math.round(rect.width * dpr));
    const height = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    const seed = Number(state.seed) >>> 0;
    let surface = surfaces.get(canvas);
    const l = layout(rect.width, rect.height);
    if (!surface || surface.width !== width || surface.height !== height || surface.seed !== seed) {
      const base = document.createElement('canvas');
      base.width = width; base.height = height;
      const b = base.getContext('2d');
      b.fillStyle = '#102328'; b.fillRect(0, 0, width, height);
      b.scale(width / rect.width, height / rect.height);
      b.translate(l.x, l.y); b.scale(l.scale,l.scale);
      staticChart(b, seed);
      edgeProfiles(b, seed, l.x / l.scale);
      surface = {base, seed, width, height}; surfaces.set(canvas, surface);
    }
    const c = canvas.getContext('2d');
    c.save(); c.setTransform(1,0,0,1,0,0); c.drawImage(surface.base,0,0);
    c.scale(width / rect.width, height / rect.height);
    c.translate(l.x,l.y); c.scale(l.scale,l.scale);
    overlay(c,state,now,Math.max(1,Math.min(2.2,0.67/l.scale))); c.restore();
  }

  function toWorld(canvas, clientX, clientY) {
    const r = canvas.getBoundingClientRect(), l = layout(r.width,r.height);
    const x = (clientX - r.left - l.x) / l.scale, y = (clientY - r.top - l.y) / l.scale;
    return {x: Math.max(0, Math.min(W,x)), y: Math.max(0, Math.min(H,y)),
      inside: x >= 0 && x <= W && y >= 0 && y <= H};
  }

  function seal(c, x, y, s, index) {
    c.save(); c.translate(x, y); c.rotate(((index % 3) - 1) * 0.028);
    c.strokeStyle = '#c88164'; c.fillStyle = '#c88164'; c.lineWidth = 1.55;
    c.strokeRect(-47,-23,94,46); c.lineWidth = 0.63; c.strokeRect(-43.7,-19.7,87.4,39.4);
    c.textAlign = 'center'; c.font = 'bold 16px ' + SERIF;
    c.fillText(s.name || '灯塔', 0, 0, 80);
    c.font = '8px ' + MONO; c.fillText(s.code || String(index + 1).padStart(2,'0'),0,13,78);
    c.restore();
  }

  function exportChart(state) {
    const paper = document.createElement('canvas');
    const found = (state.stations || []).filter(s => s.found);
    const rows = Math.max(1, Math.ceil(found.length / 6));
    const pageWidth = 1100, pageHeight = 982 + (rows - 1) * 60;
    paper.width = pageWidth * 2; paper.height = pageHeight * 2;
    const c = paper.getContext('2d'); c.scale(2,2);
    c.fillStyle = '#11282d'; c.fillRect(0,0,pageWidth,pageHeight);
    c.strokeStyle = '#94866a'; c.lineWidth = 0.9; c.strokeRect(17.5,17.5,pageWidth - 35,pageHeight - 35);
    c.strokeStyle = '#485a50'; c.strokeRect(21.5,21.5,pageWidth - 43,pageHeight - 43);
    c.fillStyle = BRASS; c.font = '10px ' + MONO;
    c.fillText('HYDROGRAPHIC RECORD   /   PELAGIC SIGNAL SURVEY',50,54);
    c.textAlign = 'right'; c.fillText('CHART  ' + (Number(state.seed) >>> 0).toString(16).padStart(8,'0').toUpperCase(),1050,54);
    c.textAlign = 'left'; c.font = 'bold 32px ' + SERIF; c.fillStyle = INK;
    c.fillText('盲听群岛 · 航海图志',49,104);
    c.textAlign = 'right'; c.font = '14px ' + SANS; c.fillStyle = '#c9bc9c';
    c.fillText(state.logTitle || '群岛声测航海日志',1050,104,470);
    c.save(); c.translate(50,127); staticChart(c,Number(state.seed) >>> 0);
    overlay(c,Object.assign({},state,{pingAt:0}),0); c.restore();
    c.strokeStyle = '#736f59'; line(c,50,848,1050,848);
    c.textAlign = 'left'; c.fillStyle = INK; c.font = '18px ' + SERIF;
    c.fillText('灯塔印鉴',50,888); c.font = '10px ' + MONO; c.fillStyle = BRASS;
    c.fillText('STATION SEALS',51,907);
    for (let i = 0; i < found.length; i++) {
      seal(c,279 + i % 6 * 143,889 + Math.floor(i / 6) * 60,found[i],i);
    }
    if (!found.length) {
      c.fillStyle = '#a6ac97'; c.font = '14px ' + SERIF; c.fillText('航行中，静候回音',232,890);
    }
    const stations = state.stations || [];
    const total = (state.trail || []).reduce((d,p,i,a) =>
      i ? d + Math.hypot(p.x - a[i-1].x,p.y - a[i-1].y) : d,0);
    c.textAlign = 'left'; c.font = '11px ' + MONO; c.fillStyle = BRASS;
    c.fillText('航迹  ' + Math.round(total) + '     /     已定位灯塔  ' + found.length + ' / ' + stations.length,50,pageHeight-39);
    c.textAlign = 'right'; c.fillText('盲听群岛   ·   航海档案',1050,pageHeight-39);
    return paper.toDataURL('image/png');
  }

  window.SoundChart = Object.freeze({draw, toWorld, exportChart});
})();
