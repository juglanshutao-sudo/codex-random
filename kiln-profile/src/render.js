/* The clay profile is an orthographic side elevation. The shallow lip and foot
   ellipses convey the viewing angle without moving the measured side coordinates. */
(() => {
  'use strict';

  const W = 760, H = 480, CX = 370, FLOOR = 385, SCALE = 2.05;
  const TAU = Math.PI * 2;
  const UV_W = 704, UV_H = 400, NORMAL_STEPS = 1024;
  const materialCache = new Map();
  const wheelCache = new Map();
  const bodyCache = new WeakMap();
  const clamp = (x, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
  const fade = x => x * x * (3 - 2 * x);
  const mix = (a, b, amount) => a + (b - a) * amount;
  const zToY = z => FLOOR - z * SCALE;

  function buffer(w, h) {
    const layer = document.createElement('canvas');
    layer.width = w;
    layer.height = h;
    return layer;
  }

  function random(seed) {
    return () => {
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }

  const randomValue = random(197362);
  const lattice = Float32Array.from({length: 256 * 256}, () => randomValue());
  function noise(x, y) {
    const ix = Math.floor(x), iy = Math.floor(y);
    const a = (ix & 255) + ((iy & 255) << 8);
    const b = ((ix + 1) & 255) + ((iy & 255) << 8);
    const u = fade(x - ix), v = fade(y - iy);
    return mix(mix(lattice[a], lattice[b], u), mix(lattice[(a + 256) & 65535], lattice[(b + 256) & 65535], u), v);
  }

  const palettes = {
    lapis: {
      dark: [22, 43, 93], light: [63, 102, 151], slip: [126, 162, 183],
      band: [179, 126, 62], foot: [122, 82, 55], rim: '#92a7b0', rimDark: '#414454',
      interior: ['#11172b', '#293950', '#475b72'], seed: 217
    },
    celadon: {
      dark: [63, 98, 84], light: [135, 165, 140], slip: [183, 196, 159],
      band: [103, 124, 92], foot: [150, 111, 76], rim: '#b7c2a6', rimDark: '#727d67',
      interior: ['#283d35', '#4a6658', '#90a18c'], seed: 571
    },
    ember: {
      dark: [82, 39, 28], light: [162, 77, 44], slip: [213, 139, 83],
      band: [90, 54, 45], foot: [132, 85, 56], rim: '#c18c63', rimDark: '#755246',
      interior: ['#302124', '#5b342e', '#8f5942'], seed: 877
    }
  };

  // This is a cylindrical material map. A fixed seed anchors the mineral deposits
  // to the vessel as the user changes its shape or raises the water level.
  function materialFor(glaze) {
    if (materialCache.has(glaze)) return materialCache.get(glaze);
    const p = palettes[glaze], rand = random(p.seed);
    const texture = new Uint8ClampedArray(UV_W * UV_H * 4);
    for (let y = 0; y < UV_H; y++) {
      const t = y / (UV_H - 1);
      for (let x = 0; x < UV_W; x++) {
        const u = x / (UV_W - 1);
        const pool = noise(u * 7 + 19, t * 4 + 22);
        const cloud = noise(u * 16 + pool * 3, t * 13 + pool * 3);
        const mineral = noise(u * 77 + cloud * 3, t * 91 + pool * 2);
        const grain = rand();
        const pigment = clamp(.1 + .48 * pool + .37 * cloud + .16 * mineral);
        // Poured slip folds into asymmetric, individually tapering trails. The
        // finer strata follow the same flow as the broader glaze deposits.
        const flow = u * 10.6 + .74 * Math.sin(t * 6.3 + u * 11) + .32 * Math.sin(t * 9.1 - u * 23) + .4 * t + .27 * pool + cloud * .1;
        const ridge = Math.cos(TAU * flow);
        const envelope = fade(clamp((t - .25) * 4.5)) * fade(clamp((1.01 - t) * 7));
        const folds = fade(clamp((ridge + .41) * 1.15));
        const hairline = Math.cos(TAU * (flow * 6 + .14 * cloud));
        let slip;
        if (glaze === 'lapis') {
          slip = envelope * folds * (.16 + .37 * cloud + .19 * mineral + .12 * hairline);
        } else if (glaze === 'celadon') {
          slip = .11 * pool + envelope * folds * (.13 + .10 * mineral);
        } else {
          slip = envelope * folds * (.04 + .34 * cloud) + .22 * Math.pow(mineral, 3);
        }
        // The iron-rich break in the blue glaze winds around the lower body.
        const waviness = .008 * Math.sin(u * 16 + .3) + .006 * Math.sin(u * 29) + .009 * (cloud - .5) + .004 * mineral;
        const bandTop = (glaze === 'ember' ? .159 : .241) + waviness;
        const bandBottom = (glaze === 'ember' ? .065 : .166) + .75 * waviness;
        const band = fade(clamp((bandTop - t) * 260)) * fade(clamp((t - bandBottom) * 340));
        const edge = Math.max(0, 1 - Math.abs(t - bandTop - .003) / .008);
        const base = fade(clamp((.032 + .006 * cloud - t) * 270));
        const ring = Math.sin((t * 98 + .18 * Math.sin(t * 72) + .021 * Math.sin(u * 22)) * TAU);
        const pinhole = grain > .988 ? -14 - 10 * cloud : grain < .009 ? 12 : 0;
        const variation = (grain - .5) * 10 + (mineral - .5) * 10 + (1.7 + 1.8 * cloud) * ring + pinhole;
        const idx = 4 * (x + UV_W * y);
        for (let c = 0; c < 3; c++) {
          let value = mix(mix(p.dark[c], p.light[c], pigment), p.slip[c], clamp(slip));
          value = mix(value, p.band[c] * (.76 + .35 * mineral + .18 * pool), band);
          value = mix(value, p.band[c] * .59, edge * .62);
          value = mix(value, p.foot[c] * (.81 + .31 * mineral), base);
          texture[idx + c] = value + variation;
        }
        texture[idx + 3] = clamp(.18 + .36 * mineral + .34 * grain + .13 * ring) * 255;
      }
    }
    materialCache.set(glaze, texture);
    return texture;
  }

  const flank = new Float32Array(NORMAL_STEPS + 1);
  const textureX = new Uint16Array(NORMAL_STEPS + 1);
  for (let n = 0; n <= NORMAL_STEPS; n++) {
    const nx = n * 2 / NORMAL_STEPS - 1;
    flank[n] = Math.sqrt(Math.max(0, 1 - nx * nx));
    textureX[n] = Math.round((.5 + Math.asin(nx) / Math.PI) * (UV_W - 1));
  }

  function radialShadow(ctx, x, y, rx, ry, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(rx, ry);
    const ink = ctx.createRadialGradient(0, 0, .05, 0, 0, 1);
    ink.addColorStop(0, color);
    ink.addColorStop(1, 'rgba(58,43,30,0)');
    ctx.fillStyle = ink;
    ctx.fillRect(-1, -1, 2, 2);
    ctx.restore();
  }

  function drawWheel(ctx, dpr) {
    // The same bat stays in place on the wheel throughout ordinary edits.
    const rx = 179;
    let wheel = wheelCache.get(dpr);
    if (!wheel) {
      const ry = 25, thickness = 12;
      const px = Math.ceil((rx * 2 + 4) * dpr), py = Math.ceil((ry * 2 + thickness + 4) * dpr);
      wheel = buffer(px, py);
      const wc = wheel.getContext('2d'), image = wc.createImageData(px, py), data = image.data;
      const rand = random(73);
      for (let row = 0; row < py; row++) {
        const y = (row + .5) / dpr - ry - 2;
        for (let col = 0; col < px; col++) {
          const x = (col + .5) / dpr - rx - 2;
          const dx = x / rx;
          if (Math.abs(dx) >= 1) continue;
          const arc = ry * Math.sqrt(1 - dx * dx);
          const alpha = clamp(Math.min(y + arc, arc + thickness - y) * dpr + .5);
          if (alpha === 0) continue;
          let r, g, b;
          const fleck = (rand() - .5) * 7;
          if (y <= arc) {
            const depth = y / ry, knot = noise(x * .019 + 30, y * .05);
            const grain = noise(x * .031, y * 1.75 + 2.7 * knot);
            const growth = Math.sin(y * 9 + knot * 5 + x * .005);
            const tone = (grain - .5) * 21 + 2 * growth + fleck + 11 * knot - 13 * dx + 8 * depth;
            r = 132 + tone; g = 103 + .86 * tone; b = 76 + .69 * tone;
          } else {
            const depth = y - arc;
            const lines = Math.sin(depth * 3.15 + .24 * noise(x * .028, 7));
            const edgeLight = 24 * Math.exp(-depth * 1.6) - 20 * depth / thickness;
            const tone = 4 * lines + fleck - 10 * dx + edgeLight + 10 * noise(x * .025, depth * .3);
            r = 98 + tone; g = 73 + .86 * tone; b = 51 + .65 * tone;
          }
          const i = 4 * (col + row * px);
          data[i] = r; data[i + 1] = g; data[i + 2] = b; data[i + 3] = 255 * alpha;
        }
      }
      wc.putImageData(image, 0, 0);
      if (wheelCache.size > 6) wheelCache.clear();
      wheelCache.set(dpr, wheel);
    }
    radialShadow(ctx, CX + 13, FLOOR + 35, rx + 31, 14, 'rgba(57,45,33,.32)');
    ctx.drawImage(wheel, CX - rx - 2, FLOOR + 3 - 25 - 2, wheel.width / dpr, wheel.height / dpr);
  }

  function ellipse(ctx, rx, ry, y, fill) {
    if (rx <= 0 || ry <= 0) return;
    ctx.beginPath();
    ctx.ellipse(CX, y, rx, ry, 0, 0, TAU);
    ctx.fillStyle = fill;
    ctx.fill();
  }

  function drawLip(ctx, model, glaze) {
    const p = palettes[glaze], outer = model.outer.at(-1).r * SCALE, inner = model.inner.at(-1).r * SCALE;
    if (outer <= 0) return;
    const y = zToY(model.height), ry = outer * .135, iy = inner * .132;
    const lip = ctx.createLinearGradient(CX - outer, y - ry, CX + outer, y + ry);
    lip.addColorStop(0, p.rimDark);
    lip.addColorStop(.23, p.rim);
    lip.addColorStop(.51, p.rim);
    lip.addColorStop(.77, p.rimDark);
    lip.addColorStop(1, p.interior[1]);
    ellipse(ctx, outer, ry, y, lip);
    if (inner > 0) {
      const bowl = ctx.createLinearGradient(0, y - iy, 0, y + iy);
      bowl.addColorStop(0, p.interior[2]);
      bowl.addColorStop(.14, p.interior[1]);
      bowl.addColorStop(.61, p.interior[0]);
      bowl.addColorStop(1, p.interior[1]);
      ellipse(ctx, inner, iy, y, bowl);
    }
    // Broken highlights and iron specks sit only on the rounded lip itself.
    const rand = random(431);
    for (let i = 0; i < outer * 9; i++) {
      const angle = rand() * TAU, depth = rand();
      const x = Math.cos(angle) * mix(inner, outer - .2, depth);
      const yy = Math.sin(angle) * mix(iy, ry - .2, depth);
      ctx.fillStyle = rand() > .59 ? 'rgba(229,215,179,.40)' : 'rgba(34,30,37,.26)';
      ctx.fillRect(CX + x, y + yy, .45 + 1.25 * rand(), .45);
    }
    ctx.beginPath();
    ctx.ellipse(CX, y, Math.max(.1, outer - .55), Math.max(.1, ry - .35), 0, 1.67, 3.67);
    ctx.strokeStyle = 'rgba(230,224,191,.58)'; ctx.lineWidth = .8; ctx.stroke();
  }

  function renderBody(model, glaze, dpr) {
    const tex = materialFor(glaze), profile = model.outer;
    const topY = zToY(model.height), base = profile[0].r * SCALE;
    const maxR = model.maxRadius * SCALE, margin = Math.ceil(maxR) + 2;
    const top = Math.floor(topY - 1), px = Math.ceil(2 * margin * dpr);
    const py = Math.ceil((FLOOR + .112 * base - top + 2) * dpr);
    const layer = buffer(px, py), c = layer.getContext('2d'), img = c.createImageData(px, py), data = img.data;
    const normalScale = new Float32Array(UV_H), normalUp = new Float32Array(UV_H);
    let normalSegment = 0;
    for (let i = 0; i < UV_H; i++) {
      const z = i * model.height / (UV_H - 1);
      while (normalSegment < profile.length - 2 && profile[normalSegment + 1].z < z) normalSegment++;
      const lo = profile[normalSegment], hi = profile[normalSegment + 1];
      const rise = (hi.r - lo.r) / (hi.z - lo.z);
      normalScale[i] = 1 / Math.hypot(1, rise);
      normalUp[i] = -rise * normalScale[i];
    }
    let segment = profile.length - 2;
    for (let row = 0; row < py; row++) {
      const y = top + (row + .5) / dpr, z = clamp((FLOOR - y) / SCALE, 0, model.height);
      while (segment > 0 && profile[segment].z > z) segment--;
      const a = profile[segment], b = profile[segment + 1];
      const slope = (b.r - a.r) / (b.z - a.z);
      const r = (a.r + slope * (z - a.z)) * SCALE;
      if (r <= 0 || y < topY) continue;
      const start = Math.max(0, Math.floor((margin - r - 1) * dpr));
      const end = Math.min(px, Math.ceil((margin + r + 1) * dpr));
      for (let col = start; col < end; col++) {
        const x = (col + .5) / dpr - margin, nx = clamp(x / r, -1, 1);
        const n = Math.round((nx + 1) * .5 * NORMAL_STEPS), front = flank[n];
        const edge = Math.min(r - Math.abs(x), FLOOR + .112 * base * front - y);
        const alpha = clamp(edge * dpr + .5);
        if (!alpha) continue;
        const t = clamp((FLOOR - y + .112 * r * front) / (SCALE * model.height));
        const materialY = Math.round(t * (UV_H - 1));
        const norm = normalScale[materialY], up = normalUp[materialY];
        const materialIdx = 4 * (textureX[n] + UV_W * materialY);
        const glazeGrain = tex[materialIdx + 3] / 255;
        const key = Math.max(0, (-.64 * nx + .56 * front) * norm + .51 * up);
        const softbox = Math.max(0, (-.48 * nx + .846 * front) * norm + .23 * up);
        const square = softbox * softbox, fourth = square * square, eighth = fourth * fourth;
        const shine = eighth * eighth;
        const spec = shine * (.55 + .64 * glazeGrain) + shine * shine * shine * (glazeGrain * .52);
        // A vertical studio window leaves an elongated, feathered reflection.
        const panelX = clamp(1 - Math.abs(nx + .37 - .05 * up) / .13);
        const panelTilt = clamp(1 - Math.abs(up - .15) / .72);
        const windowLight = fade(panelX) * fade(panelTilt) * (6 + 11 * glazeGrain);
        const rimLight = nx > .62 ? Math.pow((nx - .62) / .38, 2) * .13 : 0;
        const illumination = .46 + .7 * key + .12 * Math.max(0, up) + .06 * front + rimLight;
        const idx = 4 * (col + row * px);
        data[idx] = tex[materialIdx] * illumination + 34 * spec + windowLight + 4 * rimLight;
        data[idx + 1] = tex[materialIdx + 1] * illumination + 38 * spec + windowLight + 8 * rimLight;
        data[idx + 2] = tex[materialIdx + 2] * illumination + 40 * spec + windowLight + 19 * rimLight;
        data[idx + 3] = alpha * 255;
      }
    }
    c.putImageData(img, 0, 0);
    return {layer, x: CX - margin, y: top};
  }

  function halfProfile(ctx, points) {
    ctx.beginPath();
    ctx.moveTo(CX, zToY(points[0].z));
    for (const p of points) ctx.lineTo(CX + p.r * SCALE, zToY(p.z));
    ctx.lineTo(CX, zToY(points.at(-1).z));
    ctx.closePath();
  }

  function crossSection(ctx, model, water) {
    const top = zToY(model.height), inner = model.inner;
    ctx.save();
    halfProfile(ctx, model.outer);
    ctx.fillStyle = '#cc9c74'; ctx.fill(); ctx.clip();
    // Grog in the exposed clay wall. Its position is constant across water edits.
    const rand = random(131);
    const max = model.maxRadius * SCALE, height = FLOOR - top;
    for (let i = 0; i < max * height * .055; i++) {
      const x = CX + rand() * max, y = top + rand() * height;
      ctx.fillStyle = rand() < .6 ? 'rgba(89,48,32,.32)' : 'rgba(254,229,186,.68)';
      ctx.fillRect(x, y, rand() * 1.3 + .3, .65);
    }
    halfProfile(ctx, inner);
    const cavity = ctx.createLinearGradient(CX, 0, CX + max, 0);
    cavity.addColorStop(0, '#857266'); cavity.addColorStop(.44, '#9b8777'); cavity.addColorStop(.81, '#ad9680'); cavity.addColorStop(1, '#a08975');
    ctx.fillStyle = cavity; ctx.fill();
    ctx.strokeStyle = 'rgba(65,49,42,.48)'; ctx.lineWidth = .8; ctx.stroke();
    ctx.clip();
    const innerShade = ctx.createLinearGradient(0, top, 0, FLOOR);
    innerShade.addColorStop(0, 'rgba(48,39,37,.28)'); innerShade.addColorStop(.34, 'rgba(51,42,38,.02)');
    innerShade.addColorStop(1, 'rgba(50,42,37,.23)');
    ctx.fillStyle = innerShade; ctx.fillRect(CX, top, max + 1, height);
    for (let i = 0; i < height * .36; i++) {
      const y = top + rand() * height;
      ctx.beginPath(); ctx.moveTo(CX - 1, y);
      ctx.quadraticCurveTo(CX + max * .68, y + max * .035, CX + max * 1.12, y - max * .058);
      ctx.strokeStyle = 'rgba(226,206,175,.055)'; ctx.lineWidth = .55 + rand(); ctx.stroke();
    }
    if (water > 0 && model.capacity > 0) {
      const level = zToY(model.levelFor(water));
      const liquid = ctx.createLinearGradient(CX, level, CX + max * .32, FLOOR + 2);
      liquid.addColorStop(0, '#67aab9'); liquid.addColorStop(.43, '#5294a9'); liquid.addColorStop(1, '#33768f');
      ctx.fillStyle = liquid; ctx.fillRect(CX, level, max + 1, FLOOR + 1 - level);
      ctx.fillStyle = '#d3eef0'; ctx.fillRect(CX, level, max + 1, 1.4);
    }
    ctx.restore();
  }

  function draw(canvas, model, options = {}) {
    const glaze = Object.hasOwn(palettes, options.glaze) ? options.glaze : 'lapis';
    const dpr = Math.min(2, Math.max(1, globalThis.devicePixelRatio || 1));
    if (canvas.width !== Math.round(W * dpr)) canvas.width = Math.round(W * dpr);
    if (canvas.height !== Math.round(H * dpr)) canvas.height = Math.round(H * dpr);
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    drawWheel(ctx, dpr);
    const base = model.outer[0].r * SCALE;
    radialShadow(ctx, CX + 5, FLOOR + 5, base + 37, Math.max(5, base * .19), 'rgba(39,27,23,.76)');
    const previous = bodyCache.get(model);
    const body = previous && previous.glaze === glaze && previous.dpr === dpr ? previous.body : renderBody(model, glaze, dpr);
    bodyCache.set(model, {glaze, dpr, body});
    ctx.save();
    if (options.section) {
      ctx.beginPath(); ctx.rect(0, 0, CX, H); ctx.clip();
    }
    ctx.drawImage(body.layer, body.x, body.y, body.layer.width / dpr, body.layer.height / dpr);
    drawLip(ctx, model, glaze);
    ctx.restore();
    if (options.section) crossSection(ctx, model, options.water || 0);
  }

  globalThis.KilnRender = {draw};
})();
