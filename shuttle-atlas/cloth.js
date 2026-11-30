/* A four-shaft drawdown. Each lifted shaft puts the warp on the face of the cloth. */
(function () {
  'use strict';

  const wave = new Float32Array(2048);
  for (let i = 0; i < wave.length; i++) wave[i] = Math.sin(i * Math.PI / 1024);
  const sin = (turns) => wave[Math.floor(turns * 2048) & 2047];
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

  function random(seed) {
    let bits = Math.imul(seed ^ (seed >>> 16), 0x45d9f3b);
    bits = Math.imul(bits ^ (bits >>> 16), 0x45d9f3b);
    return ((bits ^ (bits >>> 16)) >>> 0) / 4294967296;
  }

  const grain = new Float32Array(128 * 128);
  for (let i = 0; i < grain.length; i++) grain[i] = random(i + 7919) - 0.5;

  function rgb(color) {
    let hex = String(color || '').replace(/^#/, '');
    if (hex.length === 3) hex = hex.split('').map((c) => c + c).join('');
    const value = parseInt(hex, 16) || 0;
    return [value >> 16 & 255, value >> 8 & 255, value & 255];
  }

  function threads(count, palette, seed) {
    const colors = palette.map(rgb);
    return Array.from({ length: count }, (_, i) => {
      const id = seed + i * 59;
      return {
        color: colors[i % colors.length],
        phase: random(id + 1),
        tint: 0.96 + random(id + 2) * 0.085,
        lean: (random(id + 3) - 0.5) * 0.046,
        gauge: 0.965 + random(id + 4) * 0.085,
      };
    });
  }

  function geometry(width, height, cols, fringe) {
    const margin = fringe ? Math.min(width * 0.042, height * 0.056, width / cols * 1.85) : 0;
    const pitchX = (width - 2 * margin) / cols;
    const rows = Math.max(1, Math.round((height - 2 * margin) / pitchX));
    const pitchY = (height - 2 * margin) / rows;
    return { width, height, cols, rows, margin, pitchX, pitchY };
  }

  function axis(count, start, pitch, dimension) {
    const edges = new Int32Array(count + 1);
    const local = new Float32Array(dimension);
    for (let i = 0; i <= count; i++) edges[i] = clamp(Math.ceil(start + i * pitch - 0.5), 0, dimension);
    for (let i = 0; i < count; i++) {
      for (let p = edges[i]; p < edges[i + 1]; p++) local[p] = (p + 0.5 - start) / pitch - i;
    }
    return { edges, local };
  }

  function clipEdges(length, margin, pitch, seed) {
    const offsets = new Float32Array(length);
    for (let i = 0; i < length; i++) {
      const t = (i - margin) / pitch;
      offsets[i] = pitch * (0.22 + sin(t * 0.043 + seed) * 0.09 + sin(t * 0.117 + seed * 0.31) * 0.07 + sin(t * 0.33 + seed * 0.8) * 0.03);
    }
    return offsets;
  }

  function makeFringe(ctx, g, warp, weft) {
    ctx.save();
    ctx.globalCompositeOperation = 'destination-over';
    ctx.lineCap = 'round';
    function hem(yarns, vertical, end, seed) {
      const pitch = vertical ? g.pitchX : g.pitchY;
      const crossPitch = vertical ? g.pitchY : g.pitchX;
      const edge = end ? (vertical ? g.height : g.width) - g.margin : g.margin;
      const dir = end ? 1 : -1;
      for (let i = 0; i < yarns.length; i++) {
        const id = seed + i * 97;
        const yarn = yarns[i];
        const anchor = g.margin + (i + 0.5 + yarn.lean) * pitch;
        const length = Math.min(g.margin * 0.84, crossPitch * (0.23 + random(id + 6) * 1.16));
        const sway = pitch * ((random(id + 4) - 0.5) * 0.38 + sin(i * 0.073 + seed) * 0.19);
        const root = edge - dir * 0.66 * crossPitch;
        for (let fiber = 0; fiber < 7; fiber++) {
          const f = id + fiber * 977;
          const spread = ((fiber + 0.5) / 7 - 0.5) * pitch * 0.84;
          const tip = edge + dir * Math.min(g.margin * 0.95, length * (0.5 + random(f + 1) * 0.76));
          const loose = spread + sway + (random(f + 3) - 0.5) * pitch * 0.32;
          const brightness = 0.76 + 0.34 * random(f + 5);
          const [r, gr, b] = yarn.color.map((v) => Math.min(255, Math.round(v * brightness + 4)));
          ctx.strokeStyle = `rgba(${r},${gr},${b},0.94)`;
          ctx.lineWidth = Math.max(0.42, pitch * (0.065 + random(f + 9) * 0.077));
          ctx.beginPath();
          if (vertical) {
            ctx.moveTo(anchor + spread * 0.8, root);
            ctx.quadraticCurveTo(anchor + spread * 0.85, edge + dir * length * 0.33, anchor + loose, tip);
          } else {
            ctx.moveTo(root, anchor + spread * 0.8);
            ctx.quadraticCurveTo(edge + dir * length * 0.33, anchor + spread * 0.85, tip, anchor + loose);
          }
          ctx.stroke();
        }
      }
    }
    hem(warp, true, false, 743);
    hem(warp, true, true, 617);
    hem(weft, false, false, 1367);
    hem(weft, false, true, 941);
    ctx.restore();
  }

  // The yarn's cross section and the self-shadow cast near a float's two ends.
  const section = new Float32Array(1024);
  const coverage = new Float32Array(1024);
  for (let i = 0; i < section.length; i++) {
    const cross = (i - 512) / 940;
    const round = Math.sqrt(Math.max(0, 1 - (cross / 0.48) ** 2));
    section[i] = 0.65 + 0.35 * round - 0.085 * cross + 0.035 * (1 - Math.min(1, Math.abs(cross + 0.2) * 4));
    coverage[i] = clamp((0.484 - Math.abs(cross)) * 12, 0, 1);
  }

  function endShadow(t) {
    const left = Math.max(0, 1 - t * 2.35);
    return left * left * 0.19;
  }

  function paint(canvas, draft, options = {}) {
    const ctx = canvas.getContext('2d');
    const width = canvas.width, height = canvas.height;
    if (!ctx || !width || !height) return;
    const { columns = 64, mode = 'cloth', fringe = false } = options;
    const g = geometry(width, height, Math.max(1, Math.round(columns) || 64), fringe);
    const { cols, rows, margin, pitchX, pitchY } = g;
    const warp = threads(cols, draft.warpColors?.length ? draft.warpColors : ['#803d3b'], 4271);
    const weft = threads(rows, draft.weftColors?.length ? draft.weftColors : ['#dbbd95'], 2741);
    const xs = axis(cols, margin, pitchX, width), ys = axis(rows, margin, pitchY, height);
    const { threading, treadling, tieup } = draft;
    const face = (row, col) => {
      const treadle = treadling[(row % treadling.length + treadling.length) % treadling.length];
      const shaft = threading[(col % threading.length + threading.length) % threading.length];
      return Boolean(tieup[treadle][shaft]);
    };

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, width, height);
    if (mode === 'structure') {
      ctx.fillStyle = '#e8dfca';
      ctx.fillRect(xs.edges[0], ys.edges[0], xs.edges[cols] - xs.edges[0], ys.edges[rows] - ys.edges[0]);
      ctx.fillStyle = '#413b33';
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          if (face(r, c)) ctx.fillRect(xs.edges[c], ys.edges[r], xs.edges[c + 1] - xs.edges[c], ys.edges[r + 1] - ys.edges[r]);
        }
      }
      ctx.restore();
      return;
    }

    const raster = ctx.createImageData(width, height);
    const data = raster.data;
    const top = fringe && clipEdges(width, margin, pitchX, 31);
    const bottom = fringe && clipEdges(width, margin, pitchX, 53);
    const left = fringe && clipEdges(height, margin, pitchY, 17);
    const right = fringe && clipEdges(height, margin, pitchY, 43);
    // Reduce very fine relief below its sampling frequency on small previews.
    const detail = clamp((Math.min(pitchX, pitchY) - 2) / 8, 0.12, 1);
    const spinDetail = Math.min(1, detail + 0.26);
    const grainScale = 10 / pitchX;
    const grainX = Uint8Array.from({ length: width }, (_, x) => Math.floor(x * grainScale) & 127);
    const xsBefore = Float32Array.from(xs.local, endShadow);
    const xsAfter = Float32Array.from(xs.local, (t) => endShadow(1 - t));
    const twistX = new Float32Array(width);
    const overX = new Float32Array(width);
    const lightX = new Float32Array(width);
    const gaugeX = new Float32Array(width);

    for (let r = 0; r < rows; r++) {
      const pick = weft[r];
      for (let c = 0; c < cols; c++) {
        const end = warp[c];
        const warpUp = face(r, c);
        const start = warpUp ? !face(r - 1, c) : face(r, c - 1);
        const stop = warpUp ? !face(r + 1, c) : face(r, c + 1);
        const faceYarn = warpUp ? end : pick;
        const underYarn = warpUp ? pick : end;
        const [fr, fg, fb] = faceYarn.color;
        const [ur, ug, ub] = underYarn.color;
        const x0 = xs.edges[c], x1 = xs.edges[c + 1];
        for (let x = x0; x < x1; x++) {
          const t = c + xs.local[x];
          twistX[x] = t * 0.83 + pick.phase;
          overX[x] = pick.lean + 0.026 * sin(t * 0.139 + pick.phase) + 0.011 * sin(t * 0.61 + pick.phase);
          gaugeX[x] = pick.gauge + 0.028 * sin(t * 0.18 + pick.phase);
          lightX[x] = (start ? xsBefore[x] : 0) + (stop ? xsAfter[x] : 0);
        }
        for (let y = ys.edges[r]; y < ys.edges[r + 1]; y++) {
          const v = ys.local[y], t = r + v;
          const twistY = t * 0.83 + end.phase;
          const overY = end.lean + 0.026 * sin(t * 0.139 + end.phase) + 0.011 * sin(t * 0.61 + end.phase);
          const gaugeY = end.gauge + 0.028 * sin(t * 0.18 + end.phase);
          const lightY = (start ? endShadow(v) : 0) + (stop ? endShadow(1 - v) : 0);
          const noiseRow = (Math.floor(y * grainScale) & 127) << 7;
          let p = (y * width + x0) * 4;
          for (let x = x0; x < x1; x++, p += 4) {
            let alpha = 255;
            if (fringe) {
              const distance = Math.min(y + 0.5 - margin - top[x], height - y - 0.5 - margin - bottom[x], x + 0.5 - margin - left[y], width - x - 0.5 - margin - right[y]);
              if (distance < -0.5) continue;
              alpha = clamp(distance + 0.5, 0, 1) * 255;
            }
            const u = xs.local[x];
            const dx = u - 0.5 - overY, dy = v - 0.5 - overX[x];
            const warpSection = clamp((512 + dx * 940 * gaugeY) | 0, 0, 1023);
            const weftSection = clamp((512 + dy * 940 * gaugeX[x]) | 0, 0, 1023);
            const front = warpUp ? warpSection : weftSection;
            const back = warpUp ? weftSection : warpSection;
            const cross = warpUp ? dx : dy;
            const turn = warpUp ? twistY : twistX[x];
            const bend = warpUp ? lightY : lightX[x];
            const ply = sin(cross * 2.7 - turn);
            const fibers = sin(cross * 8.5 - turn * 1.37 + 0.14 * ply);
            const nap = grain[noiseRow + grainX[x]];
            const light = faceYarn.tint * (section[front] - bend + 0.052 * spinDetail * ply + 0.035 * detail * fibers + 0.07 * detail * nap);
            const under = underYarn.tint * (0.58 + 0.22 * section[back]);
            const frontAmount = clamp(coverage[front] + (1 - coverage[front]) * 0.08 * (nap + 0.5), 0, 1);
            const backAmount = (1 - frontAmount) * (0.57 + 0.43 * coverage[back]);
            const shadeFront = frontAmount * light, shadeBack = backAmount * under;
            const fluff = Math.max(0, nap * 11 + fibers * 1.5) * detail;
            data[p] = fr * shadeFront + ur * shadeBack + fluff;
            data[p + 1] = fg * shadeFront + ug * shadeBack + fluff;
            data[p + 2] = fb * shadeFront + ub * shadeBack + fluff;
            data[p + 3] = alpha;
          }
        }
      }
    }
    ctx.putImageData(raster, 0, 0);
    if (fringe) makeFringe(ctx, g, warp, weft);
    ctx.restore();
  }

  globalThis.Cloth = { paint };
})();
