/* Four-shaft drawdown rendered as two layers of spun yarn. */
(() => {
  'use strict';

  const TAU = Math.PI * 2;
  const mapsBySize = new Map();
  const makeCanvas = () => document.createElement('canvas');
  const clampByte = n => Math.max(0, Math.min(255, Math.round(n)));

  function noise(value) {
    let n = Math.imul(value ^ (value >>> 16), 0x21f0aaad);
    n = Math.imul(n ^ (n >>> 15), 0x735a2d97);
    return ((n ^ (n >>> 15)) >>> 0) / 4294967296;
  }

  function fibreNoise(x, salt, period) {
    const i = Math.floor(x);
    const frac = x - i;
    const smooth = frac * frac * (3 - 2 * frac);
    const wrapped = ((i % period) + period) % period;
    const first = noise(wrapped + salt);
    return first + (noise(((wrapped + 1) % period) + salt) - first) * smooth;
  }

  // Each small tile carries coverage and light, independent of the user's yarn dye.
  // A turn underneath the next yarn only darkens the end of a float.
  function strandMap(size, horizontal, turns, variant, phase) {
    let maps = mapsBySize.get(size);
    if (!maps) {
      if (mapsBySize.size >= 3) mapsBySize.delete(mapsBySize.keys().next().value);
      maps = new Map();
      mapsBySize.set(size, maps);
    }
    const key = (((horizontal * 5 + turns) * 4 + variant) * 4) + phase;
    if (maps.has(key)) return maps.get(key);

    const tile = new Uint16Array(size * size);
    const seed = (variant + 1) * 2.17 + horizontal * 0.91;
    const detail = Math.min(1, size / 25);
    const under = turns === 4;
    for (let a = 0; a < size; a++) {
      const v = (a + 0.5) / size;
      const along = v + phase;
      const angle = TAU * along * 0.25;
      const bend = 0.027 * Math.sin(angle * 2 + seed) + 0.023 * Math.cos(angle * 3 - seed);
      const descent = under ? 0 :
        ((turns & 1) ? Math.pow(1 - v, 3) : 0) + ((turns & 2) ? Math.pow(v, 3) : 0);
      const radius = 0.48 + 0.012 * Math.sin(angle + seed)
        + 0.008 * Math.cos(angle * 3 - seed) - 0.030 * descent;
      const slant = 0.54 * Math.sin(angle + seed) + 0.40 * Math.sin(angle * 2 - seed);
      const salt = 1543 * (variant + 1) + horizontal * 601;
      for (let b = 0; b < size; b++) {
        const u = ((b + 0.5) / size - 0.5 - bend) / radius;
        const d = Math.abs(u);
        const grain = noise(((phase * size + a) * 131 + b) ^ salt);
        // Neighbouring filaments run together and drift apart as the yarn twists.
        const drift = slant + 0.34 * Math.sin(angle * 2 + u * 1.55 + seed);
        const arc = Math.asin(Math.max(-1, Math.min(1, u))) / Math.PI;
        const twist = (variant % 2 ? 1 : -1) * along;
        const ply = fibreNoise(arc * 4 - twist + drift * 0.4, salt, 4);
        const bundle = fibreNoise(arc * 15 - twist * 2 + drift + 0.86 * ply, salt + 553, 8);
        const fine = fibreNoise(arc * 38 - twist * 5 + 2 * drift + 0.91 * bundle, salt + 137, 20);
        const softEdge = 0.07 + 1.25 / size;
        const halo = (bundle - 0.5) * 0.082 + (fine - 0.5) * 0.048;
        const cap = (turns & 1 ? Math.max(0, 1 - 9 * v) : 0)
          + (turns & 2 ? Math.max(0, 1 - 9 * (1 - v)) : 0);
        const coverage = clampByte(255 * Math.min(1, 0.52 + (1 - d + halo) / softEdge) * (1 - 0.17 * cap));
        if (!coverage) continue;
        const ridge = Math.sqrt(Math.max(0, 1 - Math.min(1, (u + 0.11) ** 2)));
        const light = (0.876 + 0.151 * ridge - 0.032 * u - 0.079 * descent
          + 0.105 * (ply - 0.48) + 0.155 * (bundle - 0.48)
          + (0.13 * (fine - 0.5) + 0.076 * (grain - 0.5)) * detail) * (under ? 0.91 : 1);
        const index = horizontal ? b * size + a : a * size + b;
        tile[index] = (coverage << 8) | clampByte((light - 0.36) * 255);
      }
    }
    maps.set(key, tile);
    return tile;
  }

  function yarnShade(hex, dye) {
    const rgb = Number.parseInt(hex.slice(1), 16);
    const red = rgb >> 16;
    const green = (rgb >> 8) & 255;
    const blue = rgb & 255;
    const palette = new Uint32Array(256);
    for (let i = 0; i < 256; i++) {
      const light = (0.36 + i / 255) * dye;
      palette[i] = (0xff000000 | (clampByte(blue * light) << 16)
        | (clampByte(green * light) << 8) | clampByte(red * light)) >>> 0;
    }
    return palette;
  }

  function mix(bottom, top, alpha) {
    if (alpha === 255) return top;
    if (alpha === 0) return bottom;
    const f = alpha / 255;
    const red = (bottom & 255) + ((top & 255) - (bottom & 255)) * f;
    const green = ((bottom >> 8) & 255) + (((top >> 8) & 255) - ((bottom >> 8) & 255)) * f;
    const blue = ((bottom >> 16) & 255) + (((top >> 16) & 255) - ((bottom >> 16) & 255)) * f;
    return (0xff000000 | ((blue + 0.5) << 16) | ((green + 0.5) << 8) | (red + 0.5)) >>> 0;
  }

  function yarns(count, colors, order, salt, edge) {
    const result = [];
    for (let i = 0; i < count; i++) {
      const variation = noise(i + salt);
      // At a cut edge the lightly lifted fibres catch a little more light.
      const edgeLight = edge ? 0.025 * Math.max(0, 1 - Math.min(i, count - i - 1) / 1.5) : 0;
      result.push({
        palette: yarnShade(colors[order[i % order.length]], 0.963 + variation * 0.074 + edgeLight),
        variant: Math.floor(noise(i * 19 + salt) * 4),
        phase: Math.floor(noise(i * 37 + salt) * 4)
      });
    }
    return result;
  }

  // Loose cotton ends cast fine broken strokes across the boundaries of a float.
  // Batch the paths by dye so the cost remains small on edits and PNG exports.
  function addNap(ctx, draft, up, cols, nx, ny, size) {
    const paths = new Map();
    for (let y = 0; y < ny; y++) {
      for (let x = 0; x < nx; x++) {
        const mark = Math.imul(y + 1, 907) + Math.imul(x + 2, 8171);
        if (noise(mark) > 0.37) continue;
        const warpUp = up[(y + 1) * cols + x + 1];
        const color = warpUp ? draft.warpColors[draft.warpOrder[x % draft.warpOrder.length]]
          : draft.weftColors[draft.weftOrder[y % draft.weftOrder.length]];
        let path = paths.get(color);
        if (!path) {
          path = new Path2D();
          paths.set(color, path);
        }
        const side = noise(mark + 1) < 0.5 ? -1 : 1;
        const across = side * (0.24 + noise(mark + 2) * 0.23);
        const along = noise(mark + 3) - 0.42;
        const swerve = side * (0.045 + 0.17 * noise(mark + 4));
        const length = 0.33 + noise(mark + 5) * 0.58;
        const centerX = (x + 0.5) * size;
        const centerY = (y + 0.5) * size;
        if (warpUp) {
          path.moveTo(centerX + across * size, centerY + along * size);
          path.quadraticCurveTo(centerX + (across + swerve) * size, centerY + (along + 0.44 * length) * size,
            centerX + (across + 0.48 * swerve) * size, centerY + (along + length) * size);
        } else {
          path.moveTo(centerX + along * size, centerY + across * size);
          path.quadraticCurveTo(centerX + (along + 0.44 * length) * size, centerY + (across + swerve) * size,
            centerX + (along + length) * size, centerY + (across + 0.48 * swerve) * size);
        }
      }
    }
    ctx.lineWidth = size * 0.035;
    ctx.lineCap = 'round';
    for (const [hex, path] of paths) {
      const rgb = Number.parseInt(hex.slice(1), 16);
      const sheen = channel => Math.round(channel * 0.62 + 244 * 0.38);
      ctx.strokeStyle = 'rgba(' + [sheen(rgb >> 16), sheen((rgb >> 8) & 255), sheen(rgb & 255), 0.33].join(',') + ')';
      ctx.stroke(path);
    }
  }

  function render(canvas, draft, options = {}) {
    if (!canvas.width || !canvas.height) return;
    const zoom = [1, 2, 4].includes(options.zoom) ? options.zoom : 1;
    // Use display width for density so a retina viewport and a 1× viewport agree.
    const displayWidth = options.referenceWidth || canvas.clientWidth || canvas.width;
    const count = displayWidth < 360 ? Math.min(84, Math.max(32, Math.round(displayWidth / 3)))
      : Math.min(108, 84 + Math.round((displayWidth - 360) / 9));
    const ends = count / zoom;
    const pitch = canvas.width / ends;
    const nx = Math.ceil(ends);
    const ny = Math.ceil(canvas.height / pitch);
    const size = Math.min(80, Math.max(10, Math.ceil(pitch)));
    const cloth = makeCanvas();
    cloth.width = nx * size;
    cloth.height = ny * size;
    const surface = cloth.getContext('2d', { alpha: false });
    const field = surface.createImageData(cloth.width, cloth.height);
    const pixels = new Uint32Array(field.data.buffer);
    const warps = yarns(nx, draft.warpColors, draft.warpOrder, 136, options.edge !== false);
    const wefts = yarns(ny, draft.weftColors, draft.weftOrder, 215, false);
    const cols = nx + 2;
    const up = new Uint8Array(cols * (ny + 2));
    for (let y = -1; y <= ny; y++) {
      for (let x = -1; x <= nx; x++) {
        const lifted = globalThis.LoomEngine.isWarpUp(draft,
          (x + draft.threading.length) % draft.threading.length,
          (y + draft.treadling.length) % draft.treadling.length);
        up[(y + 1) * cols + x + 1] = options.reverse ? !lifted : lifted;
      }
    }

    for (let y = 0; y < ny; y++) {
      const weft = wefts[y];
      for (let x = 0; x < nx; x++) {
        const warp = warps[x];
        const index = (y + 1) * cols + x + 1;
        const warpUp = up[index];
        const warpTurns = warpUp ? (1 - up[index - cols]) + 2 * (1 - up[index + cols]) : 4;
        const weftTurns = warpUp ? 4 : up[index - 1] + 2 * up[index + 1];
        const w = strandMap(size, 0, warpTurns, warp.variant, (y + warp.phase) % 4);
        const f = strandMap(size, 1, weftTurns, weft.variant, (x + weft.phase) % 4);
        const top = warpUp ? w : f;
        const lower = warpUp ? f : w;
        const frontDye = warpUp ? warp.palette : weft.palette;
        const backDye = warpUp ? weft.palette : warp.palette;
        const gap = mix(warp.palette[74], weft.palette[74], 128);
        const start = y * size * cloth.width + x * size;
        for (let dy = 0; dy < size; dy++) {
          let target = start + dy * cloth.width;
          let sample = dy * size;
          for (let dx = 0; dx < size; dx++, target++, sample++) {
            const strand = top[sample];
            const alpha = strand >>> 8;
            const color = frontDye[strand & 255];
            if (alpha === 255) {
              pixels[target] = color;
            } else {
              const back = lower[sample];
              const shadow = mix(gap, backDye[back & 255], back >>> 8);
              pixels[target] = mix(shadow, color, alpha);
            }
          }
        }
      }
    }
    surface.putImageData(field, 0, 0);
    addNap(surface, draft, up, cols, nx, ny, size);
    const ctx = canvas.getContext('2d');
    ctx.save();
    if (options.reverse) {
      ctx.translate(canvas.width, 0);
      ctx.scale(-1, 1);
    }
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(cloth, 0, 0, canvas.width / pitch * size, canvas.height / pitch * size,
      0, 0, canvas.width, canvas.height);
    ctx.restore();
  }

  globalThis.LoomCloth = { render };
})();
