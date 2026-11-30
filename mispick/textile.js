/* A yarn-level cloth renderer. Coordinates are measured in thread spacings, so a
   high-resolution export sees the same fibres as its on-screen swatch. */
(function (root) {
  'use strict';

  const swatches = new WeakMap();
  const wave = Float32Array.from({ length: 1024 }, (_, i) => Math.sin(i * Math.PI / 512));
  const sine = phase => wave[(phase * 1024) & 1023];
  const cylinder = Float32Array.from({ length: 513 }, (_, i) => Math.sqrt(1 - (i / 512) ** 2));

  function noise(id) {
    let n = Math.imul(id ^ 2718, 1597334677);
    n = Math.imul(n ^ (n >>> 15), 2246822519);
    return ((n ^ (n >>> 13)) >>> 0) / 4294967296;
  }

  function yarnColours(palette) {
    return palette.map(hex => {
      const full = hex.length === 4 ? hex.slice(1).replace(/./g, c => c + c) : hex.slice(1);
      const n = parseInt(full, 16);
      return [n >> 16 & 255, n >> 8 & 255, n & 255];
    });
  }

  function axis(size, pitch, sequence, palette, salt) {
    return Array.from({ length: Math.ceil(size / pitch) }, (_, i) => ({
      first: Math.max(0, Math.ceil(i * pitch - 0.5)),
      end: Math.min(size, Math.ceil((i + 1) * pitch - 0.5)),
      dye: palette[sequence[i % sequence.length]],
      thickness: 0.91 + noise(i + salt) * 0.08,
      lustre: 0.96 + noise(i * 3 + salt) * 0.085,
      phase: noise(i * 7 + salt)
    }));
  }

  function sampleAxis(size, pitch) {
    const frac = new Float32Array(size);
    const blend = new Float32Array(size);
    for (let pixel = 0; pixel < size; pixel++) {
      const pos = (pixel + 0.5) / pitch;
      const offset = 2 * (pos - Math.floor(pos)) - 1;
      frac[pixel] = offset;
      // A raised yarn bends into the neighbouring underpass over half a pick.
      blend[pixel] = offset * offset * 0.5;
    }
    return { frac, blend };
  }

  function surfaceShade(round, side, height, ply, fibre, lustre, light) {
    // Near the contact between yarns, indirect light drops off. Grazing light
    // catches the left edge of each twisted ply.
    return (0.34 + 0.57 * round - 0.17 * side + 0.21 * height
      + ply * (0.035 + round * 0.025) + fibre * 0.028) * lustre * light;
  }

  // Loose staple fibres catch light above the yarn surface, crossing its edge
  // by a few millimetres on a magnified print. A subpixel stroke keeps them
  // soft at display scale, and repeatable on a larger export.
  function addFibreEnds(image, width, height, warp, weft, draft, pitch, warpOnly) {
    if (pitch < 4) return;
    const data = image.data;
    const fibresPerPick = 6;
    for (let row = 0; row < weft.length; row++) {
      for (let col = 0; col < warp.length; col++) {
        const vertical = warpOnly || root.LoomWeave.warpUp(draft, col, row);
        const dye = vertical ? warp[col].dye : weft[row].dye;
        for (let k = 0; k < fibresPerPick; k++) {
          const id = ((col * 821 + row * 1493) * fibresPerPick + k) * 13;
          const axialStart = noise(id);
          const side = (noise(id + 1) - 0.5) * 0.95;
          const length = (0.34 + noise(id + 2) * 0.66) * pitch;
          const drift = (noise(id + 3) - 0.47) * pitch * 0.46;
          const bow = (noise(id + 4) - 0.5) * pitch * 0.24;
          const bright = noise(id + 5) < 0.71;
          const mix = bright ? 0.4 + noise(id + 6) * 0.25 : -0.44;
          const pigment = dye.map(v => v + (mix > 0 ? 248 - v : v) * mix);
          const alpha = Math.min(0.64, 0.13 + pitch * 0.013) * (0.5 + noise(id + 7) * 0.5);
          const samples = Math.ceil(length);
          for (let i = 0; i <= samples; i++) {
            const t = i / samples;
            const across = side * pitch + drift * t + bow * 4 * t * (1 - t);
            const along = (axialStart - 0.3) * pitch + length * t;
            const x = (col + (vertical ? 0.5 : 0)) * pitch + (vertical ? across : along);
            const y = (row + (vertical ? 0 : 0.5)) * pitch + (vertical ? along : across);
            if (x < 0 || x >= width - 1 || y < 0 || y >= height - 1) continue;
            const ix = Math.floor(x), iy = Math.floor(y);
            const dx = x - ix, dy = y - iy;
            const fade = alpha * (0.4 + 2.4 * t * (1 - t));
            for (let b = 0; b < 4; b++) {
              const offX = b & 1, offY = b >> 1;
              const offset = ((iy + offY) * width + ix + offX) * 4;
              const coverage = fade * (offX ? dx : 1 - dx) * (offY ? dy : 1 - dy);
              for (let c = 0; c < 3; c++) data[offset + c] += (pigment[c] - data[offset + c]) * coverage;
            }
          }
        }
      }
    }
  }

  function renderCloth(ctx, width, height, draft, palette, pitch, warpOnly) {
    const image = ctx.createImageData(width, height);
    const pixels = image.data;
    const colours = yarnColours(palette);
    const warp = axis(width, pitch, draft.warp, colours, 17);
    const weft = axis(height, pitch, draft.weft, colours, 1021);
    const xPos = sampleAxis(width, pitch);
    const yPos = sampleAxis(height, pitch);
    // Fade subpixel fibres smoothly at low resolution or a high thread count.
    const plyAmount = Math.min(1, Math.max(0, (pitch - 3) / 8));
    const fibreAmount = Math.min(1, Math.max(0, (pitch - 8) / 16));
    const up = root.LoomWeave.warpUp;
    for (let row = 0; row < weft.length; row++) {
      const across = weft[row];
      for (let col = 0; col < warp.length; col++) {
        const down = warp[col];
        const raised = +up(draft, col, row);
        const left = +up(draft, col - 1, row) - raised;
        const right = +up(draft, col + 1, row) - raised;
        const above = +up(draft, col, row - 1) - raised;
        const below = +up(draft, col, row + 1) - raised;
        const light = 1.02 - (col / warp.length + row / weft.length) * 0.018
          + sine(col * 0.024 + row * 0.015) * 0.013;
        for (let py = across.first; py < across.end; py++) {
          const fy = yPos.frac[py];
          const v = row + fy * 0.5;
          const warpHeight = warpOnly ? 0.56 : raised + yPos.blend[py] * (fy < 0 ? above : below);
          const warpBend = 0.044 * sine(v * 0.27 + down.phase) + 0.023 * sine(v * 0.91 + down.phase);
          const warpWidth = down.thickness * (0.82 + 0.16 * warpHeight) * (1 + 0.051 * sine(v * 1.7 + down.phase));
          const warpTwist = v * 1.55 + down.phase + 0.12 * sine(v * 0.43 + down.phase);
          let index = (py * width + down.first) * 4;
          for (let px = down.first; px < down.end; px++, index += 4) {
            const fx = xPos.frac[px];
            const u = col + fx * 0.5;
            const weftHeight = 1 - raised - xPos.blend[px] * (fx < 0 ? left : right);
            const weftBend = 0.045 * sine(u * 0.23 + across.phase) + 0.023 * sine(u * 0.86 + across.phase);
            const wx = (fx + warpBend) / warpWidth;
            const wy = (fy + weftBend) / (across.thickness * (0.82 + 0.16 * weftHeight) * (1 + 0.052 * sine(u * 1.65 + across.phase)));
            const w = Math.abs(wx);
            const f = Math.abs(wy);
            const wRound = w <= 1 ? cylinder[w * 512 | 0] : -2;
            const fRound = f <= 1 ? cylinder[f * 512 | 0] : -2;
            const wTop = warpHeight * 0.84 + wRound * 0.82;
            const fTop = weftHeight * 0.84 + fRound * 0.82;
            const showWarp = warpOnly || wTop >= fTop;
            const radius = showWarp ? wRound : fRound;
            const colour = showWarp ? down.dye : across.dye;
            if (radius < 0) {
              // A glimpse of the dark loom bed between threads.
              pixels[index] = 37; pixels[index + 1] = 38; pixels[index + 2] = 34;
              pixels[index + 3] = 255;
              continue;
            }
            const side = showWarp ? wx : wy;
            const twist = showWarp ? warpTwist : u * 1.51 + across.phase + 0.13 * sine(u * 0.38 + across.phase);
            const ply = sine(side * 1.68 - twist) * plyAmount;
            const fibre = sine(side * 6.1 - twist * 3.6 + ply * 0.12) * fibreAmount;
            const height = showWarp ? warpHeight : weftHeight;
            let shade = surfaceShade(radius, side, height, ply, fibre,
              showWarp ? down.lustre : across.lustre, light);
            // A lower pick carries a small contact shadow from its crossing.
            if (!warpOnly && height < 0.5) shade -= 0.066 * (1 - height * 2);
            const sheen = radius * radius * (3 + Math.max(0, ply + fibre * 0.38) * 5);
            pixels[index] = colour[0] * shade + sheen;
            pixels[index + 1] = colour[1] * shade + sheen * 0.93;
            pixels[index + 2] = colour[2] * shade + sheen * 0.8;
            pixels[index + 3] = 255;
          }
        }
      }
    }
    addFibreEnds(image, width, height, warp, weft, draft, pitch, warpOnly);
    return image;
  }

  function draw(canvas, draft, palette, options = {}) {
    const width = canvas.width;
    const height = canvas.height;
    if (!width || !height) return;
    // The caller already sized the bitmap for its device-pixel ratio. Both
    // visible thread count and exported cloth therefore use its intrinsic width.
    const threads = Math.max(1, Math.min(512, Number(options.threads) || 64));
    const pitch = width / threads;
    const key = JSON.stringify([width, height, threads, draft.threading, draft.treadling,
      draft.tieup, draft.warp, draft.weft, palette]);
    const ctx = canvas.getContext('2d');
    let cached = swatches.get(canvas);
    if (!cached || cached.key !== key) {
      cached = { key, cloth: renderCloth(ctx, width, height, draft, palette, pitch, false), visible: null };
      swatches.set(canvas, cached);
    }
    const limit = Number.isFinite(options.rows)
      ? Math.max(0, Math.min(height, Math.round(options.rows * pitch))) : height;
    if (cached.visible === limit) return;
    if (limit < height && !cached.bare) {
      cached.bare = renderCloth(ctx, width, height, draft, palette, pitch, true);
    }
    if (cached.visible === null) {
      if (limit < height) ctx.putImageData(cached.bare, 0, 0, 0, limit, width, height - limit);
      if (limit > 0) ctx.putImageData(cached.cloth, 0, 0, 0, 0, width, limit);
    } else {
      const first = Math.min(cached.visible, limit);
      const buffer = limit > cached.visible ? cached.cloth : cached.bare;
      ctx.putImageData(buffer, 0, 0, 0, first, width, Math.abs(limit - cached.visible));
    }
    cached.visible = limit;
  }

  root.LoomTextile = { draw };
})(globalThis);
