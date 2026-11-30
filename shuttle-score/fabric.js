/* Deterministic, seamless jacquard drafts and a yarn-scale fabric surface. */
(function () {
  "use strict";

  const fallbackColors = ["#293d58", "#e8dfcd", "#ac6249", "#a7b6bb"];
  const renderKeys = new WeakMap();
  const tau = Math.PI * 2;

  function hash(a, b) {
    let h = Math.imul(a + 2137, 374761393) + Math.imul(b + 917, 668265263);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }

  function rgb(str) {
    let hex = str.replace(/^#/, "");
    if (hex.length === 3) hex = hex.replace(/./g, c => c + c);
    const value = parseInt(hex, 16);
    return [value >> 16 & 255, value >> 8 & 255, value & 255];
  }

  function mod(value, divisor) {
    return ((value % divisor) + divisor) % divisor;
  }

  function mix(a, b, ratio) {
    return a.map((v, i) => Math.round(v + (b[i] - v) * ratio));
  }

  function diamond(x, y, bit) {
    const period = 36;
    const half = period / 2;
    const u = Math.abs(mod(x + 3, period) - half);
    const v = Math.abs(mod(y + 7, period) - half);
    const outer = u + v >= half;
    const a = outer ? half - u : u;
    const b = outer ? half - v : v;
    const d = a + b;
    const stitch = bit(a, b);

    if (outer) {
      if (d < 2) return stitch ? 2 : 1;
      if (d < 5) return stitch ? 2 : 0;
      if (d < 8) return 2;
      if (d < 10) return stitch ? 3 : 0;
      if (d < 13) return 1;
      if (d === 13) return stitch ? 1 : 0;
      if (d < 16) return stitch ? 2 : 0;
      return d === 16 && stitch ? 3 : 0;
    }
    if (d < 3) return stitch ? 0 : 2;
    if (d < 5) return 0;
    if (d === 5) return 1;
    if (d < 8) return stitch ? 0 : 2;
    if (d < 10) return 0;
    if (d < 14) return stitch && (a === 3 || b === 3) ? 2 : 1;
    if (d === 14) return stitch ? 1 : 0;
    if (d < 16) return stitch ? 3 : 0;
    return 0;
  }

  function twill(x, y, bit) {
    const field = mod(x + 2 * y, 40);
    const line = mod(x - y, 11);
    const stitch = bit(x, y);
    if (field < 4) return stitch ? 2 : 1;
    if (field < 8) return 0;
    if (field < 16) return line < 2 ? 0 : 2;
    if (field < 19) return line < 4 || stitch ? 3 : 1;
    if (field < 29) return line < 2 && stitch ? 3 : 0;
    if (field < 34) return line < 3 ? 0 : 1;
    return stitch && line < 6 ? 1 : 0;
  }

  function block(x, y, bit) {
    const col = Math.floor(x / 15);
    const row = Math.floor(y / 12);
    const u = mod(x, 15);
    const v = mod(y, 12);
    const field = mod(col + row * 3, 5);
    const stitch = bit(x, y);
    if (u === 0 || v === 0) return 0;
    if (field === 0) return u < 4 || v > 8 ? 1 : stitch ? 3 : 0;
    if (field === 1) return v < 4 ? 2 : (u + v) % 5 === 0 ? 0 : 1;
    if (field === 2) return u < 5 ? 0 : v < 6 ? 3 : stitch ? 0 : 3;
    if (field === 3) return u + v < 15 ? 2 : 0;
    return stitch && v % 3 === 0 ? 1 : 0;
  }

  function wave(x, y, bit) {
    const phase = x / 8 + Math.sin(y / 17) * 0.5;
    const band = mod(y + Math.round(7 * Math.sin(phase)), 23);
    const stitch = bit(x, y);
    if (band < 3) return stitch ? 3 : 1;
    if (band < 7) return 0;
    if (band < 12) return band === 9 && stitch ? 0 : 2;
    if (band < 15) return 1;
    if (band < 19) return stitch ? 3 : 0;
    return 0;
  }

  const drafts = {diamond, twill, block, wave};

  function fabricImage(pattern, width, height, templateAspect, cols) {
    const surface = document.createElement("canvas");
    surface.width = width;
    surface.height = height;
    const ctx = surface.getContext("2d");
    const image = ctx.createImageData(width, height);
    const data = image.data;
    const rows = Math.max(24, Math.round(cols / templateAspect * 1.02));
    const design = new Uint8Array(cols * rows);
    const grid = pattern.grid || [];
    const bit = (x, y) => Number(grid[mod(y, 8)]?.[mod(x, 8)]) === 1;
    const draft = drafts[pattern.structure] || diamond;
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        // The lift plan also controls the foundation at every crossing.
        design[y * cols + x] = draft(x, y, bit) + (bit(x, y) ? 4 : 0);
      }
    }

    const palette = fallbackColors.map((color, i) => rgb(pattern.colors?.[i] || color));
    // The foundation is undyed yarn and darker warp. Its colour peeks out where a pick dives.
    const foundation = mix(mix(palette[0], palette[1], 0.39), [144, 132, 106], 0.26);
    const crossingYarns = palette.map((yarn, i) => mix(yarn, palette[[3, 2, 1, 1][i]], 0.13));
    const yarns = palette.concat(crossingYarns).map(yarn => [
      yarn,
      mix(yarn, foundation, 0.22),
      mix(yarn, foundation, 0.46),
      mix(yarn, foundation, 0.70),
    ]);
    const warpCount = Math.round(cols * 2.5);
    const pickCount = Math.max(40, Math.round(warpCount / templateAspect * 0.79));
    const longitudinal = new Float32Array(width);
    const lateral = new Float32Array(width);
    const warp = new Float32Array(width);
    const end = new Int16Array(width);
    const designX = new Uint8Array(width);
    for (let x = 0; x < width; x++) {
      const t = x / width;
      const u = t * warpCount + 0.22 * Math.sin(t * 27) + 0.095 * Math.sin(t * 171);
      const thread = Math.floor(u);
      end[x] = thread;
      warp[x] = (1 - Math.cos((u - thread) * tau)) * 0.5;
      longitudinal[x] = (hash(thread, 23) - 0.5) * 0.12
        + 0.030 * Math.sin(t * 13.6 + 0.5) + 0.028 * Math.cos(t * 30.4 + 0.8);
      lateral[x] = 0.17 * Math.sin(t * 17) + 0.15 * Math.sin(t * 9.4);
      designX[x] = Math.min(cols - 1, Math.floor(t * cols));
    }

    // Precomputed periodic curves keep the per-pixel shading cheap, including on touch devices.
    const cycle = new Float32Array(256);
    const grain = new Float32Array(4096);
    for (let i = 0; i < cycle.length; i++) cycle[i] = (1 - Math.cos(tau * i / 256)) * 0.5;
    for (let i = 0; i < grain.length; i++) grain[i] = hash(i, 61) - 0.5;
    const coarse = width < 390 ? 0.56 : 1;
    for (let y = 0, offset = 0; y < height; y++) {
      const t = y / height;
      const v = t * pickCount + Math.sin(t * 29) * 0.19 + Math.sin(t * 98) * 0.07;
      const ry = Math.floor(v);
      const row = Math.min(rows - 1, Math.floor(t * rows)) * cols;
      const rowShade = (hash(ry, 4) - 0.5) * 0.12 + 0.016 * Math.cos(t * 16.2);
      const loose = hash(ry, 75) > 0.92;
      const grainOffset = (Math.imul(y + 3, 9757) ^ Math.imul(y, 13)) & 4095;
      for (let x = 0; x < width; x++, offset += 4) {
        const index = design[row + designX[x]];
        const yarn = yarns[index];
        const vPhase = (v + lateral[x]) * 256;
        const weft = cycle[vPhase & 255];
        const warpLifted = ((end[x] + (vPhase >> 8) * 2 + (index >= 4 ? 2 : 0)) % 5) < 2;
        const cover = warpLifted ? warp[x] * (1 - weft * 0.57) : warp[x] * (1 - weft) * 0.35;
        const tone = yarn[Math.min(3, Math.floor(cover * 4.3))];
        const twist = cycle[(x * 47 + y * 67 + ry * 29) & 255] - 0.5;
        const grit = grain[(grainOffset + x * 23) & 4095];
        const relief = 0.26 * (weft - 0.50) + 0.21 * (warp[x] - 0.5) * (warpLifted ? 1 : 0.46);
        const shade = 1 + coarse * (relief + rowShade + longitudinal[x] + 0.10 * grit + 0.075 * twist);
        const fleck = loose && end[x] % 31 < 12 ? 11 * warp[x] : 0;
        const lift = coarse * (8 * (warp[x] - 0.50) + 7 * grit + fleck);
        data[offset] = tone[0] * shade + lift;
        data[offset + 1] = tone[1] * shade + lift;
        data[offset + 2] = tone[2] * shade + lift;
        data[offset + 3] = 255;
      }
    }
    ctx.putImageData(image, 0, 0);
    return surface;
  }

  let paperGrain;
  function paper(ctx, w, h) {
    const light = ctx.createLinearGradient(0, 0, w * 0.72, h * 1.4);
    light.addColorStop(0, "#e6e1d7");
    light.addColorStop(0.53, "#e1dbd1");
    light.addColorStop(1, "#d5cec2");
    ctx.fillStyle = light;
    ctx.fillRect(0, 0, w, h);
    if (!paperGrain) {
      paperGrain = document.createElement("canvas");
      paperGrain.width = paperGrain.height = 147;
      const tile = paperGrain.getContext("2d");
      const pixels = tile.createImageData(147, 147);
      for (let i = 0; i < pixels.data.length; i += 4) {
        const n = hash(i, 106);
        const color = n < 0.5 ? 35 : 255;
        pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = color;
        pixels.data[i + 3] = Math.abs(n - 0.5) * 21;
      }
      tile.putImageData(pixels, 0, 0);
    }
    ctx.fillStyle = ctx.createPattern(paperGrain, "repeat");
    ctx.fillRect(0, 0, w, h);
  }

  function edgePosition(position, edge, max, scale) {
    const shape = Math.sin(position / max * tau * 1.4 + edge * 2) * 0.50;
    const wave = Math.sin(position / max * tau * 4.6 + edge) * 0.30;
    return scale * (shape + wave + (hash(Math.round(position / (scale * 2.5)), edge + 70) - 0.5) * 0.85);
  }

  function outline(w, h, scale) {
    const path = new Path2D();
    const step = 2.5 * scale;
    path.moveTo(0, 0);
    for (let x = 0; x <= w; x += step) path.lineTo(x, edgePosition(x, 0, w, scale));
    path.lineTo(w, 0);
    for (let y = 0; y <= h; y += step) path.lineTo(w + edgePosition(y, 1, h, scale), y);
    path.lineTo(w, h);
    for (let x = w; x >= 0; x -= step) path.lineTo(x, h + edgePosition(x, 2, w, scale));
    path.lineTo(0, h);
    for (let y = h; y >= 0; y -= step) path.lineTo(edgePosition(y, 3, h, scale), y);
    path.closePath();
    return path;
  }

  function fringe(ctx, w, h, scale, colors) {
    ctx.lineCap = "round";
    const palette = [colors[0], colors[1], colors[3], "#988c79", "#bfb4a0", "#777360"];
    for (let edge = 0; edge < 4; edge++) {
      const vertical = edge % 2;
      const max = vertical ? h : w;
      const pitch = scale * (vertical ? 1.67 : 1.38);
      for (let i = 0; i < max / pitch; i++) {
        const t = i * pitch;
        const seed = edge + 147;
        const offset = edgePosition(t, edge, max, scale);
        const x = vertical ? (edge === 1 ? w : 0) + offset : t;
        const y = vertical ? t : (edge === 2 ? h : 0) + offset;
        const length = scale * (0.8 + hash(i, seed) * (vertical ? 3.8 : 4.1) + hash(i >> 3, seed) * 1.7);
        const bend = (hash(i, seed + 11) - 0.52) * 2.8 * scale;
        const sign = edge === 1 || edge === 2 ? 1 : -1;
        const dx = vertical ? length * sign : bend;
        const dy = vertical ? bend : length * sign;
        ctx.globalAlpha = 0.47 + 0.35 * hash(i + 11, seed);
        ctx.strokeStyle = palette[Math.floor(hash(i, seed + 2) * palette.length)];
        ctx.lineWidth = scale * (0.37 + hash(i, seed + 3) * 0.56);
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.quadraticCurveTo(x + dx * 0.48 - bend * 0.3, y + dy * 0.70, x + dx, y + dy);
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }

  function draw(canvas, pattern, options = {}) {
    if (!canvas || !pattern) return;
    const w = Math.max(1, Number(options.width) || canvas.clientWidth || canvas.width || 300);
    const h = Math.max(1, Number(options.height) || canvas.clientHeight || canvas.height || 150);
    const dpr = Math.max(0.25, Number(options.dpr) || Math.min(window.devicePixelRatio || 1, 2));
    const bw = Math.max(1, Math.round(w * dpr));
    const bh = Math.max(1, Math.round(h * dpr));
    const kind = options.kind || "stage";
    const colors = fallbackColors.map((v, i) => pattern.colors?.[i] || v);
    const key = [w, h, dpr, kind, pattern.structure, colors.join(""), pattern.grid?.flat().join("")].join("|");
    if (renderKeys.get(canvas) === key && canvas.width === bw && canvas.height === bh) return;
    canvas.width = bw;
    canvas.height = bh;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const isStage = kind === "stage";
    const clothW = isStage ? w * 0.850 : w;
    const compactStage = isStage && w < 480;
    const clothH = isStage ? h * (compactStage ? 0.72 : 0.785) : h;
    const scale = Math.max(0.52, clothW / 625);
    const resolution = Math.min(1, 2050 / Math.max(clothW * dpr, clothH * dpr));
    const iw = Math.max(1, Math.round(clothW * dpr * resolution));
    const ih = Math.max(1, Math.round(clothH * dpr * resolution));
    const cloth = fabricImage(pattern, iw, ih, clothW / clothH, kind === "thumb" ? 64 : 132);
    ctx.setTransform(bw / w, 0, 0, bh / h, 0, 0);
    if (isStage) {
      paper(ctx, w, h);
      ctx.save();
      ctx.translate(w * 0.50, h * (compactStage ? 0.51 : 0.487));
      ctx.rotate(-0.021);
      ctx.translate(-clothW / 2, -clothH / 2);
      const edge = outline(clothW, clothH, scale);
      ctx.save();
      ctx.shadowColor = "rgba(49, 39, 25, 0.36)";
      ctx.shadowBlur = scale * dpr * 8;
      ctx.shadowOffsetX = scale * dpr * 2;
      ctx.shadowOffsetY = scale * dpr * 5;
      ctx.fillStyle = colors[0];
      ctx.fill(edge);
      ctx.shadowBlur = scale * dpr * 2.6;
      ctx.shadowOffsetY = scale * dpr * 1.8;
      ctx.fill(edge);
      ctx.restore();
      fringe(ctx, clothW, clothH, scale, colors);
      ctx.clip(edge);
      ctx.drawImage(cloth, -scale * 1.2, -scale * 1.2, clothW + scale * 2.4, clothH + scale * 2.4);
      ctx.restore();
    } else {
      ctx.drawImage(cloth, 0, 0, w, h);
    }
    renderKeys.set(canvas, key);
  }

  window.Fabric = {draw};
})();
