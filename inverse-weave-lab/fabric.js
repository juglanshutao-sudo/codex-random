/* A small, repeatable yarn renderer for the four-shaft drawdown. */
(() => {
  "use strict";

  const materials = new Map();
  const tau = 2 * Math.PI;
  const sine = Float32Array.from({ length: 1024 }, (_, index) => Math.sin(tau * index / 1024));
  const roundness = Float32Array.from({ length: 256 }, (_, index) => Math.sqrt(1 - (index / 255) ** 2));

  function wave(turns) {
    return sine[Math.floor(turns * 1024) & 1023];
  }

  function random(seed) {
    let word = Math.imul(seed + 1, 0x9e3779b1);
    word = Math.imul(word ^ word >>> 16, 0x85ebca6b);
    word = Math.imul(word ^ word >>> 13, 0xc2b2ae35);
    return ((word ^ word >>> 16) >>> 0) / 4294967296;
  }

  function parseColor(value) {
    return [1, 3, 5].map(start => Number.parseInt(value.slice(start, start + 2), 16));
  }

  function colorAt(color, brightness, alpha = 1) {
    return 'rgba(' + color.map(channel => Math.min(255, Math.round(channel * brightness))).join(',') + ',' + alpha + ')';
  }

  function canvasOf(width, height) {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    return canvas;
  }

  function makeStrands(count, seed) {
    return Array.from({ length: count }, (_, i) => ({
      shade: 0.945 + 0.10 * random(i + seed),
      phase: random(i + seed + 811),
      radius: 0.93 + 0.10 * random(i + seed + 517)
    }));
  }

  // At a binding point the upper yarn dives below its neighbour. Its height
  // at the edge is shared by the next crossing, so a float reads as one yarn.
  function crossingHeight(over, neighbour, along) {
    const edge = Math.max(0, Math.abs(along) * 2 - 0.38) / 0.62;
    return over + (neighbour - over) * edge * edge * (1.5 - edge);
  }

  function yarnTone(strand, across, along, arch, lift, twist, woolNoise) {
    const ply = wave(twist + across * 0.82 + strand.phase);
    const fine = wave(twist * 3 + across * 3.4 + strand.phase * 3);
    const filament = wave(along + across * 6.6 + strand.phase);
    return strand.shade * (0.49 + 0.41 * arch + 0.115 * lift - 0.075 * across
      + 0.090 * ply + 0.047 * fine + 0.031 * filament + woolNoise);
  }

  function makeMaterial(draft, columns, rows, density) {
    const tile = canvasOf(columns * density, rows * density);
    const context = tile.getContext("2d");
    const pixels = context.createImageData(tile.width, tile.height);
    const rgba = pixels.data;
    const warp = parseColor(draft.warp);
    const weft = parseColor(draft.weft);
    const warps = makeStrands(columns, 119);
    const wefts = makeStrands(rows, 769);
    const face = Array.from({ length: rows }, (_, y) =>
      Uint8Array.from({ length: columns }, (_, x) => Number(Loom.warpOnTop(draft, x, y))));
    // Whole turns across the material keep yarn plies and the gently imperfect
    // spacing continuous across the exported tile.
    const warpTwists = Math.round(rows * 0.68);
    const weftTwists = Math.round(columns * 0.73);
    const columnBend = Float32Array.from({ length: tile.width }, (_, x) => {
      const t = (x + 0.5) / tile.width;
      return 0.105 * wave(t * 2) + 0.044 * wave(t * 5 + 0.31) + 0.024 * wave(t * 9 + 0.13);
    });
    let grain = 17813;
    let offset = 0;
    for (let y = 0; y < tile.height; y++) {
      const ty = (y + 0.5) / tile.height;
      const rowBend = 0.095 * wave(ty * 2 + 0.17) + 0.044 * wave(ty * 5 + 0.37) + 0.02 * wave(ty * 7);
      for (let x = 0; x < tile.width; x++) {
        const tx = (x + 0.5) / tile.width;
        const yarnX = (x + 0.5) / density + rowBend + columns;
        const yarnY = (y + 0.5) / density + columnBend[x] + rows;
        const ix = Math.floor(yarnX);
        const iy = Math.floor(yarnY);
        const col = ix % columns;
        const row = iy % rows;
        const u = yarnX - ix - 0.5;
        const v = yarnY - iy - 0.5;
        const warpStrand = warps[col];
        const weftStrand = wefts[row];
        const warpAcross = (u * 2 + 0.11 * wave(ty * 4 + warpStrand.phase * 2)
          + 0.044 * wave(ty * 11 + warpStrand.phase)) / warpStrand.radius;
        const weftAcross = (v * 2 + 0.12 * wave(tx * 5 + weftStrand.phase)
          + 0.048 * wave(tx * 12 + weftStrand.phase * 2)) / weftStrand.radius;
        const warpArch = roundness[Math.min(255, Math.abs(warpAcross) * 255 | 0)];
        const weftArch = roundness[Math.min(255, Math.abs(weftAcross) * 255 | 0)];
        const over = face[row][col];
        const verticalNeighbour = face[(row + (v < 0 ? rows - 1 : 1)) % rows][col];
        const horizontalNeighbour = face[row][(col + (u < 0 ? columns - 1 : 1)) % columns];
        const warpLift = crossingHeight(over, verticalNeighbour, v);
        const weftLift = crossingHeight(1 - over, 1 - horizontalNeighbour, u);
        const warpZ = warpLift * 0.81 + warpArch * 0.52 - Math.max(0, Math.abs(warpAcross) - 0.77) * 2.2;
        const weftZ = weftLift * 0.81 + weftArch * 0.52 - Math.max(0, Math.abs(weftAcross) - 0.77) * 2.2;
        const faceWeight = Math.max(0, Math.min(1, 0.5 + (warpZ - weftZ) * 10));
        grain = (Math.imul(grain, 1664525) + 1013904223) >>> 0;
        const woolNoise = (grain / 4294967296 - 0.5) * 0.105;
        const warpBrightness = yarnTone(warpStrand, warpAcross, ty * rows, warpArch, warpLift, ty * warpTwists, woolNoise);
        const weftBrightness = yarnTone(weftStrand, weftAcross, tx * columns, weftArch, weftLift, tx * weftTwists, woolNoise);
        const warpLight = warpBrightness * faceWeight;
        const weftLight = weftBrightness * (1 - faceWeight);
        // A few glancing fibres catch light even in a strongly dyed yarn.
        const glint = (faceWeight * warpArch + (1 - faceWeight) * weftArch) * (5.5 + woolNoise * 85);
        for (let channel = 0; channel < 3; channel++) {
          rgba[offset++] = warp[channel] * warpLight + weft[channel] * weftLight + glint;
        }
        rgba[offset++] = 255;
      }
    }
    context.putImageData(pixels, 0, 0);
    surfaceFibres(context, face, columns, rows, density, warp, weft);
    return tile;
  }

  function surfaceFibres(context, face, columns, rows, density, warp, weft) {
    const width = columns * density;
    const height = rows * density;
    const fiberCount = rows * columns * 12;
    context.lineCap = "round";
    for (let i = 0; i < fiberCount; i++) {
      const seed = 14101 + i * 13;
      const col = random(seed) * columns;
      const row = random(seed + 1) * rows;
      const isWarp = face[Math.floor(row)][Math.floor(col)];
      const color = isWarp ? warp : weft;
      const x = col * density;
      const y = row * density;
      const length = (0.24 + 1.27 * random(seed + 3)) * density;
      const slope = (random(seed + 4) - 0.59) * 0.91;
      const dx = isWarp ? slope * length : length;
      const dy = isWarp ? length : slope * length;
      const bow = (random(seed + 6) - 0.5) * density * 0.45;
      const light = random(seed + 5) > 0.34;
      context.strokeStyle = light ? "rgba(248,236,213,0.22)" : colorAt(color, 0.48, 0.28);
      context.lineWidth = density * (0.020 + 0.033 * random(seed + 7));
      // Repeat any fibre that crosses the tile edge on the opposite side.
      const shiftX = x + dx + density * 0.5 > width ? -width : x + dx < density * 0.5 ? width : 0;
      const shiftY = y + dy + density * 0.5 > height ? -height : y + dy < density * 0.5 ? height : 0;
      context.beginPath();
      const stroke = (ox, oy) => {
        context.moveTo(x + ox, y + oy);
        context.quadraticCurveTo(x + dx * 0.54 + (isWarp ? bow : 0) + ox,
          y + dy * 0.54 + (isWarp ? 0 : bow) + oy, x + dx + ox, y + dy + oy);
      };
      stroke(0, 0);
      if (shiftX) stroke(shiftX, 0);
      if (shiftY) stroke(0, shiftY);
      if (shiftX && shiftY) stroke(shiftX, shiftY);
      context.stroke();
    }
  }

  function materialFor(draft, pitch,
    columns = Math.ceil(17 / draft.threading.length) * draft.threading.length,
    rows = Math.ceil(14 / draft.treadling.length) * draft.treadling.length) {
    const density = pitch > 22 ? 30 : pitch > 13 ? 20 : 12;
    const key = [draft.warp, draft.weft, draft.threading.join(''), draft.treadling.join(''),
      draft.tieup.map(row => row.map(Number).join('')).join(''), columns, rows, density].join('/');
    let material = materials.get(key);
    if (!material) {
      material = { tile: makeMaterial(draft, columns, rows, density), columns, rows, density };
      if (materials.size >= 8) materials.delete(materials.keys().next().value);
      materials.set(key, material);
    }
    return material;
  }

  function paintMaterial(context, material, pitchX, pitchY, width, height) {
    context.save();
    context.scale(pitchX / material.density, pitchY / material.density);
    context.fillStyle = context.createPattern(material.tile, "repeat");
    context.fillRect(0, 0, width * material.density / pitchX, height * material.density / pitchY);
    context.restore();
  }

  function drawSquares(context, draft, width, height, columns, rows, grid) {
    const stepX = width / columns;
    const stepY = height / rows;
    context.fillStyle = draft.weft;
    context.fillRect(0, 0, width, height);
    context.fillStyle = draft.warp;
    for (let row = 0; row < rows; row++) {
      const y = Math.round(row * stepY);
      for (let col = 0; col < columns; col++) {
        if (Loom.warpOnTop(draft, col, row)) {
          const x = Math.round(col * stepX);
          context.fillRect(x, y, Math.round((col + 1) * stepX) - x, Math.round((row + 1) * stepY) - y);
        }
      }
    }
    if (grid && Math.min(stepX, stepY) >= 8) {
      const line = Math.max(0.7, Math.min(stepX, stepY) * 0.042);
      context.fillStyle = "rgba(81,65,43,0.21)";
      for (let col = 0; col < columns; col++) context.fillRect(Math.round(col * stepX), 0, line, height);
      for (let row = 0; row < rows; row++) context.fillRect(0, Math.round(row * stepY), width, line);
    }
  }

  function drawThumbnail(canvas, draft, diagram) {
    const width = canvas.width;
    const height = canvas.height;
    if (!width || !height) return;
    const columns = Math.max(1, Math.round(24 / draft.threading.length)) * draft.threading.length;
    const rows = Math.max(1, Math.round(columns * height / width / draft.treadling.length)) * draft.treadling.length;
    const context = canvas.getContext("2d");
    context.clearRect(0, 0, width, height);
    if (diagram) {
      drawSquares(context, draft, width, height, columns, rows, false);
    } else {
      const material = materialFor(draft, width / columns, columns, rows);
      paintMaterial(context, material, width / columns, height / rows, width, height);
    }
  }

  // Each edge is shared by the clipping path, its shadow, and the yarn ends.
  function edgeOffset(side, t, pitch) {
    const last = Math.min(1, Math.max(0, t));
    const rough = last * 44;
    const index = Math.floor(rough);
    const fraction = rough - index;
    const noise = random(side * 211 + index) * (1 - fraction) + random(side * 211 + index + 1) * fraction;
    return pitch * (0.34 * wave(last * 1.5 + side * 0.7) + 0.18 * wave(last * 3 + side * 0.13)
      + 0.10 * wave(last * 6.2 + side * 0.4) + 0.46 * (noise - 0.5)) * Math.min(1, last * 15, (1 - last) * 15);
  }

  function edgePoint(side, t, offset, width, height) {
    switch (side) {
      case 0: return [t * width, -offset];
      case 1: return [width + offset, t * height];
      case 2: return [(1 - t) * width, height + offset];
      default: return [-offset, (1 - t) * height];
    }
  }

  function outline(width, height, pitch) {
    const path = new Path2D();
    path.moveTo(0, 0);
    for (let side = 0; side < 4; side++) {
      for (let step = 1; step <= 104; step++) {
        const t = step / 104;
        path.lineTo(...edgePoint(side, t, edgeOffset(side, t, pitch), width, height));
      }
    }
    path.closePath();
    return path;
  }

  function drawEnds(context, draft, width, height, pitch) {
    const warp = parseColor(draft.warp);
    const weft = parseColor(draft.weft);
    context.lineCap = "round";
    for (let side = 0; side < 4; side++) {
      const isWarp = side % 2 === 0;
      const length = isWarp ? width : height;
      const count = Math.round(length / pitch);
      const color = isWarp ? warp : weft;
      for (let i = 0; i < count; i++) {
        const seed = 4727 * side + 31 * i;
        const t = (i + 0.50) / count;
        const edge = edgeOffset(side, t, pitch);
        const cluster = Math.floor(i / 4);
        const mix = (i % 4) / 4;
        const freeEnds = random(side * 367 + cluster) * (1 - mix) + random(side * 367 + cluster + 1) * mix;
        const reach = (isWarp ? 0.44 : 0.23) + (isWarp ? 0.97 : 0.57) * freeEnds * (0.45 + 0.70 * random(seed + 1));
        const lean = (random(seed + 2) - 0.5) * (isWarp ? 0.9 : 0.6);
        const shade = 0.76 + 0.23 * random(seed + 4);
        const fibers = (isWarp ? 5 : 4) + Math.round(freeEnds * 6);
        const root = edgePoint(side, t, edge - 0.35 * pitch, width, height);
        const middle = edgePoint(side, t + lean * 0.38 * pitch / length, edge + 0.45 * reach * pitch, width, height);
        const split = edgePoint(side, t + lean * 0.64 * pitch / length, edge + 0.70 * reach * pitch, width, height);
        context.strokeStyle = colorAt(color, shade, 0.88);
        context.lineWidth = pitch * (0.24 + 0.16 * random(seed + 21));
        context.beginPath();
        context.moveTo(...root);
        context.quadraticCurveTo(...middle, ...split);
        context.stroke();
        for (let f = 0; f < fibers; f++) {
          const fiberSeed = seed + f * 647;
          const lateral = (random(fiberSeed + 3) - 0.5) * 0.67;
          const fray = (random(fiberSeed + 8) - 0.5) * 0.88;
          const tip = pitch * reach * (0.72 + 0.65 * random(fiberSeed + 5));
          const root = edgePoint(side, t + lateral * pitch / length, edge - pitch, width, height);
          const bend = edgePoint(side, t + (lateral + lean * 0.3 - fray * 0.4) * pitch / length, edge + tip * 0.55, width, height);
          const end = edgePoint(side, t + (lateral + lean + fray) * pitch / length, edge + tip, width, height);
          context.strokeStyle = colorAt(color, shade + random(fiberSeed + 7) * 0.38, 0.64);
          context.lineWidth = pitch * (0.033 + 0.069 * random(fiberSeed + 9));
          context.beginPath();
          context.moveTo(...root);
          context.quadraticCurveTo(...bend, ...end);
          context.stroke();
        }
        if (freeEnds > 0.36 && random(seed + 13) > 0.67) {
          const root = edgePoint(side, t, edge - pitch * 0.2, width, height);
          const bend = edgePoint(side, t + lean * pitch / length, edge + pitch * (reach + 0.87), width, height);
          const end = edgePoint(side, t + (lean * 2.4 + 0.35) * pitch / length, edge + pitch * (reach + 0.50), width, height);
          context.strokeStyle = colorAt(color, 0.84, 0.45);
          context.lineWidth = pitch * 0.042;
          context.beginPath();
          context.moveTo(...root);
          context.quadraticCurveTo(...bend, ...end);
          context.stroke();
        }
      }
    }
  }

  function diagramLayout(canvas, draft, zoom = 1) {
    const usableWidth = Math.max(1, canvas.width * 0.79);
    const usableHeight = Math.max(1, canvas.height * 0.71);
    const pitch = Math.min(usableWidth / Math.max(30, draft.threading.length), usableHeight / draft.treadling.length);
    const columns = Math.max(draft.threading.length, Math.floor(usableWidth / pitch + 1e-8));
    const rows = Math.max(draft.treadling.length, Math.floor(usableHeight / pitch + 1e-8));
    const width = Math.max(1, Math.round(pitch * zoom * columns));
    const height = Math.max(1, Math.round(pitch * zoom * rows));
    return { x: Math.round((canvas.width - width) / 2), y: Math.round(canvas.height * 0.491 - height / 2),
      width, height, columns, rows };
  }

  function drawSample(canvas, draft, { zoom = 1, diagram = false, thumbnail = false } = {}) {
    if (thumbnail) {
      drawThumbnail(canvas, draft, diagram);
      return;
    }
    const width = canvas.width;
    const height = canvas.height;
    if (!width || !height) return;
    const context = canvas.getContext("2d");
    context.clearRect(0, 0, width, height);
    if (diagram) {
      const layout = diagramLayout(canvas, draft, zoom);
      context.save();
      context.translate(layout.x, layout.y);
      drawSquares(context, draft, layout.width, layout.height, layout.columns, layout.rows, true);
      context.restore();
      return;
    }
    const clothWidth = Math.min(width * 0.79, height * 1.56) * zoom;
    const clothHeight = Math.min(height * 0.71, width * 0.60) * zoom;
    const pitch = clothWidth / 78;
    context.save();
    context.translate(width * 0.5, height * 0.491);
    context.rotate(-0.048);
    context.translate(-clothWidth / 2, -clothHeight / 2);
    const body = outline(clothWidth, clothHeight, pitch);
    context.save();
    context.shadowColor = "rgba(60,45,27,0.24)";
    context.shadowBlur = pitch * 1.35;
    context.shadowOffsetX = pitch * 0.16;
    context.shadowOffsetY = pitch * 0.95;
    context.fillStyle = draft.weft;
    context.fill(body);
    context.restore();
    drawEnds(context, draft, clothWidth, clothHeight, pitch);
    context.clip(body);
    const material = materialFor(draft, pitch);
    context.translate(-pitch, -pitch);
    paintMaterial(context, material, pitch, pitch, clothWidth + pitch * 2, clothHeight + pitch * 2);
    const light = context.createLinearGradient(0, 0, clothWidth * 0.87, clothHeight);
    light.addColorStop(0, "rgba(255,250,230,0.052)");
    light.addColorStop(0.47, "rgba(255,250,230,0)");
    light.addColorStop(1, "rgba(45,33,20,0.070)");
    context.fillStyle = light;
    context.fillRect(0, 0, clothWidth + pitch * 2, clothHeight + pitch * 2);
    context.restore();
  }

  function drawTile(canvas, draft, { diagram = false } = {}) {
    const { width, height } = canvas;
    if (!width || !height) return;
    const context = canvas.getContext("2d");
    context.clearRect(0, 0, width, height);
    if (diagram) {
      drawSquares(context, draft, width, height, draft.threading.length, draft.treadling.length, false);
      return;
    }
    const material = materialFor(draft, width / 64);
    const across = Math.max(1, Math.round(64 / material.columns));
    const down = Math.max(1, Math.round(across * material.columns * height / width / material.rows));
    paintMaterial(context, material, width / (across * material.columns), height / (down * material.rows), width, height);
  }

  globalThis.Fabric = Object.freeze({ drawSample, drawTile, diagramLayout });
})();
