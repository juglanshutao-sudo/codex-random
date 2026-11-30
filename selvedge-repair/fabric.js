/* The drawdown selects the upper yarn. The surface models its curved profile,
   its twist and the shadow where a float dives under the next yarn. */
(function (root) {
  'use strict';

  const TILE_THREADS = 24; // three complete eight-thread draft repeats
  const TAU = Math.PI * 2;
  const waves = Float32Array.from({ length: 1024 }, (_, i) => Math.sin(i * TAU / 1024));
  const surfaces = new Map();
  let paperGrain;

  function random(index, salt) {
    let value = Math.imul(index + 1, 0x85ebca6b) ^ Math.imul(salt + 31, 0xc2b2ae35);
    value ^= value >>> 16;
    value = Math.imul(value, 0x27d4eb2d);
    return ((value ^ (value >>> 15)) >>> 0) / 4294967296;
  }

  function wave(turns) {
    return waves[Math.floor(turns * 1024) & 1023];
  }

  function rgb(hex) {
    const color = parseInt(hex.slice(1), 16);
    return [color >> 16, (color >> 8) & 255, color & 255];
  }

  function tinted(color, light, ambient = 0) {
    return 'rgb(' + color.map(c => Math.round(Math.min(255, c * light * (1 - ambient) + 235 * ambient))).join(',') + ')';
  }

  function yarns(colors, order, salt) {
    return Array.from({ length: TILE_THREADS }, (_, i) => ({
      color: rgb(colors[order[i % order.length]]),
      dye: 0.95 + random(i, salt) * 0.074,
      radius: 0.468 + random(i, salt + 1) * 0.049,
      center: (random(i, salt + 2) - 0.5) * 0.051,
      spin: random(i, salt + 3),
    }));
  }

  function surfaceFor(draft, resolution) {
    const key = JSON.stringify([resolution, draft.threading, draft.treadling, draft.tieup,
      draft.warpColors, draft.weftColors, draft.warpOrder, draft.weftOrder]);
    if (surfaces.has(key)) {
      const cached = surfaces.get(key);
      surfaces.delete(key);
      surfaces.set(key, cached);
      return cached;
    }

    const result = makeSurface(draft, resolution);
    surfaces.set(key, result);
    if (surfaces.size > 10) surfaces.delete(surfaces.keys().next().value);
    return result;
  }

  function makeSurface(draft, resolution) {
    const canvas = document.createElement('canvas');
    const size = TILE_THREADS * resolution;
    canvas.width = canvas.height = size;
    const ctx = canvas.getContext('2d');
    const pixels = ctx.createImageData(size, size);
    const data = pixels.data;
    const warpYarns = yarns(draft.warpColors, draft.warpOrder, 17);
    const weftYarns = yarns(draft.weftColors, draft.weftOrder, 43);
    const crossings = Array.from({ length: TILE_THREADS }, (_, pick) =>
      Array.from({ length: TILE_THREADS }, (_, end) => root.Weave.warpOnTop(draft, end, pick)));
    const axes = Array.from({ length: size }, (_, i) => {
      const p = (i + 0.5) / resolution;
      const part = p % 1;
      return {
        thread: Math.floor(p),
        part,
        offset: part - 0.5,
        drift: 0.024 * wave(p / 8) + 0.013 * wave(p / 3),
        spin: p * 0.375,
        // A yarn bends down at the two ends of its float.
        nearStart: Math.max(0, 1 - part * 2.4) ** 2,
        nearEnd: Math.max(0, 1 - (1 - part) * 2.4) ** 2,
      };
    });
    let noise = 9121;
    let offset = 0;

    for (let y = 0; y < size; y++) {
      const v = axes[y];
      const pick = v.thread;
      const weft = weftYarns[pick];
      const crossing = crossings[pick];
      const previous = crossings[(pick + TILE_THREADS - 1) % TILE_THREADS];
      const next = crossings[(pick + 1) % TILE_THREADS];
      for (let x = 0; x < size; x++) {
        const u = axes[x];
        const end = u.thread;
        const warp = warpYarns[end];
        const warpDip = (previous[end] ? 0 : v.nearStart) + (next[end] ? 0 : v.nearEnd);
        const weftDip = (crossing[(end + TILE_THREADS - 1) % TILE_THREADS] ? u.nearStart : 0)
                      + (crossing[(end + 1) % TILE_THREADS] ? u.nearEnd : 0);
        // Tapering the tips of the exposed floats lets the other yarn show around them.
        const acrossWarp = (u.offset - warp.center - v.drift - 0.035 * wave(v.spin / 3 + warp.spin))
                         / (warp.radius * (1 - warpDip * 0.24));
        const acrossWeft = (v.offset - weft.center - u.drift - 0.035 * wave(u.spin / 3 + weft.spin))
                         / (weft.radius * (1 - weftDip * 0.24));
        const warpFront = crossing[end];
        const warpNormal = Math.sqrt(Math.max(0, 1 - acrossWarp * acrossWarp));
        const weftNormal = Math.sqrt(Math.max(0, 1 - acrossWeft * acrossWeft));
        const warpHeight = warpNormal === 0 ? -1 : 0.43 * warpNormal + (warpFront ? 0.28 : 0) - warpDip * 0.14;
        const weftHeight = weftNormal === 0 ? -1 : 0.43 * weftNormal + (warpFront ? 0 : 0.28) - weftDip * 0.14;
        const showWarp = warpHeight > weftHeight;
        const yarn = showWarp ? warp : weft;
        const across = showWarp ? acrossWarp : acrossWeft;
        const top = showWarp === warpFront;
        const normal = showWarp ? warpNormal : weftNormal;
        const dip = showWarp ? warpDip : weftDip;

        const along = showWarp ? v.spin : u.spin;
        const twist = along + across * 1.18 + yarn.spin;
        noise = (Math.imul(noise, 1664525) + 1013904223) | 0;
        const fuzz = ((noise >>> 24) / 255 - 0.5) * 0.070;
        const fiber = 0.032 * wave(twist) + 0.022 * wave(twist * 3 + across * 1.8)
                    + 0.016 * wave(twist * 5 - across * 2.3);
        let light = (0.755 + normal * 0.245 - across * 0.043 + fiber + fuzz) * yarn.dye;
        light *= top ? (1 - dip * 0.105) : 0.88;
        if (Math.abs(across) > 1) light *= 0.88;
        // A halo of short staple fibers softens the meeting point of the two dyes.
        const edgeMix = Math.max(0, 1 - Math.abs(warpHeight - weftHeight) / 0.23);
        const scatter = 0.028 + (1 - normal) * 0.055 + edgeMix * 0.36;
        const below = showWarp ? weft.color : warp.color;
        for (let channel = 0; channel < 3; channel++) {
          data[offset++] = yarn.color[channel] * light * (1 - scatter) + below[channel] * scatter;
        }
        data[offset++] = 255;
      }
    }
    ctx.putImageData(pixels, 0, 0);
    return canvas;
  }

  function prepare(canvas, opts) {
    const box = canvas.getBoundingClientRect();
    const width = opts.width || box.width || canvas.clientWidth || 300;
    const height = opts.height || box.height || canvas.clientHeight || 150;
    const ratio = Math.min(2, Math.max(0.5, opts.pixelRatio || root.devicePixelRatio || 1));
    const w = Math.max(1, Math.round(width * ratio));
    const h = Math.max(1, Math.round(height * ratio));
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    const ctx = canvas.getContext('2d');
    ctx.setTransform(w / width, 0, 0, h / height, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    return { ctx, width, height, ratio };
  }

  function fillWeave(ctx, draft, width, height, pitch, pixelsPerThread, bleed = 0) {
    const resolution = Math.max(16, Math.min(46, Math.ceil(pixelsPerThread * 0.75) * 2));
    const pattern = ctx.createPattern(surfaceFor(draft, resolution), 'repeat');
    const scale = pitch / resolution;
    ctx.save();
    ctx.scale(scale, scale);
    ctx.fillStyle = pattern;
    ctx.fillRect(-bleed / scale, -bleed / scale, (width + bleed * 2) / scale, (height + bleed * 2) / scale);
    ctx.restore();
  }

  function drawPaper(ctx, width, height, color) {
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, width, height);
    const wash = ctx.createLinearGradient(0, 0, width, height);
    wash.addColorStop(0, 'rgba(255,254,247,.23)');
    wash.addColorStop(0.57, 'rgba(255,255,255,0)');
    wash.addColorStop(1, 'rgba(89,77,61,.07)');
    ctx.fillStyle = wash;
    ctx.fillRect(0, 0, width, height);
    if (!paperGrain) {
      paperGrain = document.createElement('canvas');
      paperGrain.width = paperGrain.height = 128;
      const p = paperGrain.getContext('2d');
      const grain = p.createImageData(128, 128);
      for (let i = 0; i < grain.data.length; i += 4) {
        const tone = random(i, 94) > 0.48 ? 255 : 53;
        grain.data[i] = grain.data[i + 1] = grain.data[i + 2] = tone;
        grain.data[i + 3] = Math.round(2 + 9 * random(i, 97));
      }
      p.putImageData(grain, 0, 0);
    }
    ctx.fillStyle = ctx.createPattern(paperGrain, 'repeat');
    ctx.fillRect(0, 0, width, height);
  }

  function clothOutline(width, height, pitch) {
    const outline = new Path2D();
    const nx = Math.round(width / pitch);
    const ny = Math.round(height / pitch);
    outline.moveTo(0, 0);
    for (let x = 1; x <= nx; x++) outline.lineTo(width * x / nx, (random(x, 3) - 0.5) * pitch * 0.23);
    for (let y = 1; y <= ny; y++) outline.lineTo(width + (random(y, 5) - 0.5) * pitch * 0.18, height * y / ny);
    for (let x = nx - 1; x >= 0; x--) outline.lineTo(width * x / nx, height + (random(x, 7) - 0.5) * pitch * 0.26);
    for (let y = ny - 1; y >= 1; y--) outline.lineTo((random(y, 9) - 0.5) * pitch * 0.22, height * y / ny);
    outline.closePath();
    return outline;
  }

  function drawFringe(ctx, length, pitch, colors, order, salt, longEdge) {
    const count = Math.round(length / pitch);
    ctx.save();
    ctx.lineCap = 'round';
    for (let i = 0; i < count; i++) {
      const color = rgb(colors[order[i % order.length]]);
      const x = (i + 0.5) * pitch;
      const group = Math.floor(i / 4);
      const wear = 0.24 + random(group, salt) * 0.60 + random(i, salt + 1) ** 2 * 0.94;
      const reach = pitch * wear * (longEdge ? 1.75 : 0.38);
      const lean = ((random(group, salt + 3) - 0.5) * 1.05 + (random(i, salt + 5) - 0.5) * 0.97) * reach;
      const strands = longEdge ? 5 : 3;
      for (let j = 0; j < strands; j++) {
        const seed = i * 11 + j;
        const part = (j + 0.5) / strands - 0.5;
        const start = x + part * pitch * 0.84;
        const tip = reach * (0.51 + 0.85 * random(seed, salt + 8));
        const end = x + lean + part * pitch * 1.50 + (random(seed, salt + 13) - 0.5) * pitch * 1.18;
        const curl = (random(seed, salt + 17) - 0.5) * pitch * 1.26;
        const mid = (start + end) * 0.5 + curl * 0.44;
        // Distinct cut plies taper into loose hairs instead of converging into a sharp point.
        ctx.beginPath();
        ctx.moveTo(start, pitch * 0.22);
        ctx.quadraticCurveTo(start + lean * 0.10 + curl, -tip * 0.33, mid, -tip * 0.63);
        ctx.lineWidth = pitch * (0.075 + 0.060 * random(seed, salt + 16));
        ctx.strokeStyle = tinted(color, 0.88 + 0.14 * random(seed, salt + 21), 0.11);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(mid, -tip * 0.63);
        ctx.quadraticCurveTo(end - lean * 0.12 - curl * 0.4, -tip * 0.92, end, -tip);
        ctx.lineWidth = pitch * (0.040 + 0.035 * random(seed, salt + 20));
        ctx.strokeStyle = tinted(color, 0.94, 0.29);
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  function finishEdges(ctx, width, height, pitch, draft) {
    const colors = [...draft.warpColors, ...draft.weftColors].map(rgb);
    const luminance = c => 0.21 * c[0] + 0.72 * c[1] + 0.07 * c[2];
    const pale = colors.reduce((a, b) => luminance(a) > luminance(b) ? a : b);
    const picks = Math.round(height / pitch);
    ctx.save();
    // Two fine binder ends at each side of the specimen turn the weft back into the cloth.
    for (const side of [0, 1]) {
      ctx.save();
      if (side) { ctx.translate(width, 0); ctx.scale(-1, 1); }
      const shade = ctx.createLinearGradient(0, 0, 2.5 * pitch, 0);
      shade.addColorStop(0, 'rgba(34,28,19,.24)');
      shade.addColorStop(0.48, 'rgba(255,249,223,.10)');
      shade.addColorStop(1, 'rgba(255,249,223,0)');
      ctx.fillStyle = shade;
      ctx.fillRect(0, 0, 2.5 * pitch, height);
      ctx.lineCap = 'round';
      for (let j = 0; j < 2; j++) {
        const x = (0.32 + j * 0.61) * pitch;
        for (let row = j; row < picks; row += 2) {
          const y = row * pitch;
          ctx.beginPath();
          ctx.moveTo(x, y + pitch * 0.12);
          ctx.quadraticCurveTo(x + pitch * 0.073, y + pitch * 0.79, x, y + pitch * 1.26);
          ctx.lineWidth = pitch * 0.48;
          ctx.strokeStyle = tinted(pale, 0.70);
          ctx.stroke();
          ctx.lineWidth = pitch * 0.27;
          ctx.strokeStyle = tinted(pale, 0.97);
          ctx.stroke();
        }
      }
      ctx.restore();
    }
    // A few loose projecting fibers break the mechanical regularity of the surface.
    const count = Math.ceil(width * height / (pitch * pitch * 6));
    for (let i = 0; i < count; i++) {
      const x = random(i, 151) * width;
      const y = random(i, 152) * height;
      const end = Math.floor(x / pitch);
      const pick = Math.floor(y / pitch);
      const warp = root.Weave.warpOnTop(draft, end, pick);
      const yarn = warp ? draft.warpColors[draft.warpOrder[end % draft.warpOrder.length]]
                       : draft.weftColors[draft.weftOrder[pick % draft.weftOrder.length]];
      const reach = pitch * (0.28 + random(i, 154) * 1.5);
      const across = pitch * (random(i, 155) - 0.5) * 0.9;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.quadraticCurveTo(x + (warp ? across : reach * 0.76), y + (warp ? reach * 0.76 : across),
        x + (warp ? across * 0.4 : reach), y + (warp ? reach : across * 0.4));
      ctx.lineWidth = pitch * (0.026 + 0.027 * random(i, 156));
      ctx.globalAlpha = 0.16 + 0.22 * random(i, 157);
      ctx.strokeStyle = tinted(rgb(yarn), 1.14, 0.28);
      ctx.stroke();
    }
    ctx.restore();
  }

  function clothLight(ctx, width, height) {
    const light = ctx.createLinearGradient(0, 0, width, height * 0.45);
    light.addColorStop(0, 'rgba(255,245,224,.035)');
    light.addColorStop(0.34, 'rgba(250,244,226,.018)');
    light.addColorStop(0.57, 'rgba(28,23,19,.035)');
    light.addColorStop(0.67, 'rgba(255,250,233,.020)');
    light.addColorStop(1, 'rgba(34,28,24,.060)');
    ctx.fillStyle = light;
    ctx.fillRect(0, 0, width, height);
  }

  function drawScene(canvas, draft, opts = {}) {
    const { ctx, width, height, ratio } = prepare(canvas, opts);
    const zoom = Math.min(4, Math.max(0.6, opts.zoom || 1));
    drawPaper(ctx, width, height, opts.paper || '#dedbd2');
    const clothWidth = width * 0.825;
    const ends = width < 460 ? 72 : width < 680 ? 104 : 120;
    const pitch = clothWidth / ends;
    const picks = Math.max(5, Math.round((height * 0.73 - clothWidth * 0.026) / pitch));
    const clothHeight = picks * pitch;
    const outline = clothOutline(clothWidth, clothHeight, pitch);
    ctx.save();
    ctx.translate(width * 0.5, height * 0.50);
    ctx.scale(zoom, zoom);
    ctx.rotate(-0.053);
    ctx.translate(-clothWidth * 0.5, -clothHeight * 0.5);

    ctx.save();
    ctx.fillStyle = '#5d5547';
    ctx.shadowColor = 'rgba(48,41,30,.21)';
    ctx.shadowBlur = 7 * ratio * zoom;
    ctx.shadowOffsetX = pitch * 0.48 * ratio * zoom;
    ctx.shadowOffsetY = pitch * 0.82 * ratio * zoom;
    ctx.fill(outline);
    ctx.shadowColor = 'rgba(47,40,30,.17)';
    ctx.shadowBlur = 2.5 * ratio * zoom;
    ctx.shadowOffsetX = pitch * 0.12 * ratio * zoom;
    ctx.shadowOffsetY = pitch * 0.34 * ratio * zoom;
    ctx.fill(outline);
    ctx.restore();

    drawFringe(ctx, clothWidth, pitch, draft.warpColors, draft.warpOrder, 35, true);
    ctx.save();
    ctx.translate(0, clothHeight);
    ctx.scale(1, -1);
    drawFringe(ctx, clothWidth, pitch, draft.warpColors, draft.warpOrder, 64, true);
    ctx.restore();
    ctx.save();
    ctx.transform(0, 1, 1, 0, 0, 0);
    drawFringe(ctx, clothHeight, pitch, draft.weftColors, draft.weftOrder, 93, false);
    ctx.restore();
    ctx.save();
    ctx.transform(0, 1, -1, 0, clothWidth, 0);
    drawFringe(ctx, clothHeight, pitch, draft.weftColors, draft.weftOrder, 107, false);
    ctx.restore();

    ctx.clip(outline);
    // Bleed a fraction of a pick beyond the raggedly cut outline.
    const bleed = pitch * 0.16;
    fillWeave(ctx, draft, clothWidth, clothHeight, pitch, pitch * ratio * zoom, bleed);
    finishEdges(ctx, clothWidth, clothHeight, pitch, draft);
    clothLight(ctx, clothWidth, clothHeight);
    ctx.restore();
  }

  function drawTile(canvas, draft, opts = {}) {
    const { ctx, width, height, ratio } = prepare(canvas, opts);
    const pitch = Math.max(width / 40, height / 36) * (opts.zoom || 1);
    fillWeave(ctx, draft, width, height, pitch, pitch * ratio);
  }

  function drawRepeat(canvas, draft, opts = {}) {
    const {ctx, width, height, ratio} = prepare(canvas, opts);
    const pitch = width / 8;
    ctx.save();
    ctx.scale(1, height / width);
    fillWeave(ctx, draft, width, width, pitch, pitch * ratio);
    ctx.restore();
  }

  function exportPng(draft) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 2048;
    const ctx = canvas.getContext('2d');
    // An integral number of repeats keeps downloaded samples tileable.
    const pitch = 2048 / (TILE_THREADS * 3);
    fillWeave(ctx, draft, 2048, 2048, pitch, pitch);
    return new Promise((resolve, reject) => {
      canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG 编码失败')), 'image/png');
    });
  }

  root.Fabric = { drawScene, drawTile, drawRepeat, exportPng };
})(window);
