/* A small CPU fabric shader. All distances below are in yarn spacings. */
(function (root) {
  'use strict';

  const wave = new Float32Array(4096);
  const profile = new Float32Array(1025);
  const grain = new Float32Array(8192);
  const cachedRenders = new WeakMap();

  function noise(seed) {
    let value = Math.imul(seed ^ 0x45d9f3b, 0x27d4eb2d);
    value = Math.imul(value ^ (value >>> 15), 0x85ebca6b);
    return ((value ^ (value >>> 13)) >>> 0) / 4294967296;
  }
  for (let i = 0; i < wave.length; i++) wave[i] = Math.sin(i * Math.PI * 2 / wave.length);
  for (let i = 0; i < grain.length; i++) grain[i] = noise(i) - 0.5;
  for (let i = 0; i < profile.length; i++) {
    const side = (i - 512) / 512;
    // A matte cylinder under broad light from the upper left.
    profile[i] = 0.58 + 0.43 * Math.sqrt(1 - side * side) - side * 0.14;
  }

  function clampUnit(value) {
    return Math.max(0, Math.min(1, value));
  }

  function yarns(count, colors, seed) {
    const yarn = [];
    for (let i = 0; i < count; i++) {
      const n = (offset) => noise(seed + i * 41 + offset);
      const color = parseInt(colors[i % colors.length].slice(1), 16);
      yarn.push({
        red: color >>> 16, green: (color >>> 8) & 255, blue: color & 255,
        width: 0.485 + 0.042 * (n(1) - 0.5), dye: 0.98 + 0.08 * n(2),
        phase: Math.floor(n(3) * 4096), spacing: 0.90 + 0.20 * n(4),
        endA: 0.40 + 0.60 * n(5), endB: 0.40 + 0.60 * n(6),
        lean: n(7) * 0.7 - 0.35, twist: 3600 + 1000 * n(8)
      });
    }
    return yarn;
  }

  // Invert the slightly uneven spacing once, before adding local crimp.
  function axisPixels(length, margin, extent, yarn) {
    const ends = [margin];
    const total = yarn.reduce((sum, item) => sum + item.spacing, 0);
    for (const item of yarn) ends.push(ends[ends.length - 1] + extent * item.spacing / total);
    const coords = new Float32Array(length);
    let thread = 0;
    for (let px = 0; px < length; px++) {
      while (thread < yarn.length - 1 && px + 0.5 >= ends[thread + 1]) thread++;
      coords[px] = thread + (px + 0.5 - ends[thread]) / (ends[thread + 1] - ends[thread]);
    }
    return coords;
  }

  function displacement(across, along, yarn, otherCount, drift) {
    const outside = Math.max(0, -along, along - otherCount);
    // Frayed ends relax away from their position under tension.
    const tail = outside * outside / (1 + outside);
    return across + drift + 0.072 * wave[(yarn.phase + along * 147) & 4095]
      + 0.027 * wave[(yarn.phase * 2 + along * 389) & 4095]
      + yarn.lean * tail;
  }

  function shade(yarn, side, along, facet, fiberDetail, speck, isWarp) {
    const sideIndex = Math.max(0, Math.min(1024, (512 + 512 * side) | 0));
    // Offset the strand helix along its axis so that plies travel across a float.
    const wobble = wave[(yarn.phase + along * 899) & 4095];
    const turn = yarn.phase + along * yarn.twist + side * (4630 + wobble * 180) + wobble * 280;
    const plies = wave[turn & 4095] + 0.42 * wave[(turn * 2.03 + along * 193) & 4095];
    // Shorter, finer fibers cross each ply, with only the lit ridges catching the light.
    const filament = Math.max(0, wave[(turn * 3.76 - along * 1781 + side * 533) & 4095] - 0.4);
    const dye = 0.024 * wave[(yarn.phase + along * 299) & 4095]
      + 0.018 * wave[(yarn.phase * 3 + along * 757) & 4095];
    return (profile[sideIndex] + fiberDetail * (plies + filament) + dye + speck * 0.095)
      * yarn.dye * facet * (isWarp ? 1 : 0.965);
  }

  function coverage(distance, radius, tail, length, antiAlias, yarn, axis) {
    if (tail <= 0) return clampUnit((radius - Math.abs(distance)) * antiAlias + 0.5);
    const fraction = tail / length;
    if (fraction >= 1) return 0;
    const split = fraction * fraction;
    const tip = clampUnit((length - tail) * antiAlias);
    const width = radius * (1 - 0.66 * split);
    const separation = split * (0.21 + 0.06 * wave[(yarn.phase + axis * 851) & 4095]);
    const dist = Math.min(Math.abs(distance + separation * 0.7), Math.abs(distance - separation));
    return clampUnit((width * (1 - 0.40 * split) - dist) * antiAlias + 0.5) * tip;
  }

  // A few stray fibers catch more light than the tightly twisted plies below.
  // Composite them into the raster so export and on-screen display agree.
  function looseFibers(image, width, height, pitch, xCoords, yCoords, lifts, draft, fringe) {
    const pixels = image.data;
    const warpWidth = draft.threading.length, weftHeight = draft.treadling.length;
    const amount = Math.round(width * height / (pitch * pitch) * 3);
    const thickness = Math.max(0.45, Math.min(1.2, pitch * 0.032));
    for (let fiber = 0; fiber < amount; fiber++) {
      const seed = fiber * 13 + 117;
      const x = noise(seed) * (width - 1), y = noise(seed + 1) * (height - 1);
      const start = ((y | 0) * width + (x | 0)) * 4;
      if (pixels[start + 3] < 212) continue;
      const col = Math.floor(xCoords[x | 0]), row = Math.floor(yCoords[y | 0]);
      const warpUp = col >= 0 && (row < 0 || lifts[(row % weftHeight) * warpWidth + col % warpWidth]);
      const direction = noise(seed + 2) < 0.5 ? 1 : -1;
      const length = Math.max(1.1, pitch * (0.12 + 0.60 * noise(seed + 3)));
      const slant = 0.08 + noise(seed + 4) * 0.33, bow = (noise(seed + 5) - 0.5) * 0.34;
      const contrast = noise(seed + 6) < 0.78 ? 12 + noise(seed + 7) * 37 : -24;
      const red = Math.max(0, Math.min(255, pixels[start] + contrast));
      const green = Math.max(0, Math.min(255, pixels[start + 1] + contrast));
      const blue = Math.max(0, Math.min(255, pixels[start + 2] + contrast));
      const steps = Math.ceil(length * 1.2);
      for (let step = 0; step <= steps; step++) {
        const t = step / steps, parallel = direction * length * t;
        const lateral = length * (slant * t + 4 * bow * t * (1 - t));
        const px = x + (warpUp ? lateral : parallel), py = y + (warpUp ? parallel : lateral);
        const ix = Math.floor(px), iy = Math.floor(py);
        if (ix < 0 || iy < 0 || ix + 1 >= width || iy + 1 >= height) continue;
        const weight = (1 - Math.abs(t - 0.5) * 1.55) * thickness * 0.80;
        for (let dy = 0; dy <= 1; dy++) {
          for (let dx = 0; dx <= 1; dx++) {
            const idx = ((iy + dy) * width + ix + dx) * 4;
            const opacity = weight * (1 - Math.abs(px - ix - dx)) * (1 - Math.abs(py - iy - dy));
            const baseAlpha = pixels[idx + 3] / 255;
            if (!fringe && !baseAlpha) continue;
            const alpha = opacity + (1 - opacity) * baseAlpha;
            const blend = opacity / (alpha || 1);
            pixels[idx] += blend * (red - pixels[idx]);
            pixels[idx + 1] += blend * (green - pixels[idx + 1]);
            pixels[idx + 2] += blend * (blue - pixels[idx + 2]);
            pixels[idx + 3] = alpha * 255;
          }
        }
      }
    }
  }

  function render(canvas, draft, options = {}) {
    const width = canvas.width;
    const height = canvas.height;
    if (!width || !height) return;
    const context = canvas.getContext('2d');
    const zoom = [1, 2, 4].includes(options.zoom) ? options.zoom : 1;
    const reverse = options.face === 'back';
    const fringe = options.fringe !== false;
    const key = JSON.stringify([width, height, zoom, reverse, fringe, draft.threading,
      draft.treadling, draft.tieUp, draft.warpColors, draft.weftColors]);
    const cached = cachedRenders.get(canvas);
    if (cached && cached.key === key) {
      context.putImageData(cached.image, 0, 0);
      return;
    }

    const pad = fringe ? Math.min(width, height) * 0.024 : 0;
    const loose = fringe ? Math.min(width, height) * 0.031 : 0;
    const margin = pad + loose;
    const bodyWidth = width - 2 * margin;
    const bodyHeight = height - 2 * margin;
    const cols = Math.max(1, Math.round(76 / zoom));
    const pitch = bodyWidth / cols;
    const rows = Math.max(1, Math.round(bodyHeight / pitch));
    const warp = yarns(cols, draft.warpColors, 1871);
    const weft = yarns(rows, draft.weftColors, 3143);
    const xCoords = axisPixels(width, margin, bodyWidth, warp);
    const yCoords = axisPixels(height, margin, bodyHeight, weft);
    const warpWidth = draft.threading.length;
    const weftHeight = draft.treadling.length;
    const lifts = new Uint8Array(warpWidth * weftHeight);
    for (let y = 0; y < weftHeight; y++) {
      for (let x = 0; x < warpWidth; x++) {
        const onTop = Boolean(root.Loom.warpOnTop(draft, x, y));
        lifts[y * warpWidth + x] = Number(reverse ? !onTop : onTop);
      }
    }

    const fiberDetail = Math.min(0.10, pitch * 0.007);
    const fringeUnits = loose / pitch;
    const image = context.createImageData(width, height);
    const data = image.data;
    const picks = new Array(width);
    for (let x = 0; x < width; x++) {
      const across = xCoords[x];
      picks[x] = {
        yarn: warp[Math.max(0, Math.min(cols - 1, Math.floor(across)))],
        drift: 0.085 * wave[(212 + across * 113) & 4095] + 0.06 * wave[(across * 39) & 4095]
      };
    }

    for (let y = 0; y < height; y++) {
      const along = yCoords[y];
      const baseWeft = weft[Math.max(0, Math.min(rows - 1, Math.floor(along)))];
      const drift = 0.10 * wave[(412 + along * 91) & 4095] + 0.064 * wave[(along * 23) & 4095];
      const maxYGrain = (y * 827 + (y * y % 17) * 73) & 8191;
      for (let x = 0; x < width; x++) {
        const across = xCoords[x];
        const u = displacement(across, along, picks[x].yarn, rows, drift);
        const v = displacement(along, across, baseWeft, cols, picks[x].drift);
        const col = Math.floor(u), row = Math.floor(v);
        const hasWarp = col >= 0 && col < cols, hasWeft = row >= 0 && row < rows;
        if (!(hasWarp || hasWeft)) continue;
        const warpYarn = hasWarp ? warp[col] : picks[x].yarn;
        const weftYarn = hasWeft ? weft[row] : baseWeft;
        const warpDist = u - col - 0.5, weftDist = v - row - 0.5;
        const warpTail = Math.max(0, -v, v - rows), weftTail = Math.max(0, -u, u - cols);
        const warpRadius = warpYarn.width + 0.023 * wave[(v * 2490 + warpYarn.phase) & 4095] + 0.017 * wave[(v * 710 + warpYarn.phase) & 4095];
        const weftRadius = weftYarn.width + 0.023 * wave[(u * 2680 + weftYarn.phase) & 4095] + 0.017 * wave[(u * 685 + weftYarn.phase) & 4095];
        const warpAlpha = hasWarp ? coverage(warpDist, warpRadius, warpTail,
          fringeUnits * (v < 0 ? warpYarn.endA : warpYarn.endB), pitch, warpYarn, v) : 0;
        const weftAlpha = hasWeft ? coverage(weftDist, weftRadius, weftTail,
          fringeUnits * (u < 0 ? weftYarn.endA : weftYarn.endB), pitch, weftYarn, u) : 0;
        if (!warpAlpha && !weftAlpha) continue;

        let warpMix = hasWarp ? 1 : 0, warpFacet = 1, weftFacet = 1;
        if (hasWarp && hasWeft) {
          const liftX = col % warpWidth, liftY = row % weftHeight;
          const warpUp = !!lifts[liftY * warpWidth + liftX];
          warpMix = warpUp ? 1 : 0;
          // A continuous float stays full and lit until the next interlacement.
          if (warpUp) {
            const nextY = (liftY + (weftDist < 0 ? weftHeight - 1 : 1)) % weftHeight;
            if (!lifts[nextY * warpWidth + liftX]) warpFacet -= 0.85 * weftDist * weftDist;
            weftFacet = 0.77;
            const neighborX = (liftX + (warpDist < 0 ? warpWidth - 1 : 1)) % warpWidth;
            if (!lifts[liftY * warpWidth + neighborX]) {
              const lip = 0.085 * Math.max(0, 1 - 4 * weftDist * weftDist);
              warpMix = 1 - clampUnit((Math.abs(warpDist) - 0.5 + lip) * pitch + 0.5);
              weftFacet += (1 - warpMix) * 0.07;
            }
          } else {
            const nextX = (liftX + (warpDist < 0 ? warpWidth - 1 : 1)) % warpWidth;
            if (lifts[liftY * warpWidth + nextX]) weftFacet -= 0.85 * warpDist * warpDist;
            warpFacet = 0.77;
            const neighborY = (liftY + (weftDist < 0 ? weftHeight - 1 : 1)) % weftHeight;
            if (lifts[neighborY * warpWidth + liftX]) {
              const lip = 0.085 * Math.max(0, 1 - 4 * warpDist * warpDist);
              warpMix = clampUnit((Math.abs(weftDist) - 0.5 + lip) * pitch + 0.5);
              warpFacet += warpMix * 0.07;
            }
          }
        }
        const warpWeight = warpAlpha * (1 - (1 - warpMix) * weftAlpha);
        const weftWeight = weftAlpha * (1 - warpMix * warpAlpha);
        const alpha = warpWeight + weftWeight;
        const speck = grain[(maxYGrain + x * 151) & 8191];
        const warpLight = warpWeight ? warpWeight / alpha * shade(warpYarn,
          warpDist / warpRadius, v, warpFacet, fiberDetail, speck, true) : 0;
        const weftLight = weftWeight ? weftWeight / alpha * shade(weftYarn,
          weftDist / weftRadius, u, weftFacet, fiberDetail, speck, false) : 0;
        // Wool fibers scatter a little light, even in a deeply dyed yarn.
        const scatter = 3 + (warpLight + weftLight - 0.85) * 25 + speck * 5;
        const i = (y * width + x) * 4;
        data[i] = warpLight * warpYarn.red + weftLight * weftYarn.red + scatter;
        data[i + 1] = warpLight * warpYarn.green + weftLight * weftYarn.green + scatter;
        data[i + 2] = warpLight * warpYarn.blue + weftLight * weftYarn.blue + scatter;
        data[i + 3] = alpha * 255;
      }
    }
    looseFibers(image, width, height, pitch, xCoords, yCoords, lifts, draft, fringe);
    // Turning the sample over a vertical edge also reverses its warp sequence.
    if (reverse) {
      const rgba = new Uint32Array(data.buffer, data.byteOffset, width * height);
      for (let y = 0; y < height; y++) {
        let left = y * width, right = left + width - 1;
        while (left < right) {
          const pixel = rgba[left];
          rgba[left++] = rgba[right];
          rgba[right--] = pixel;
        }
      }
    }
    context.putImageData(image, 0, 0);
    cachedRenders.set(canvas, { key, image });
  }

  root.Textile = Object.freeze({ render });
})(globalThis);
