/* The mat, paper and pins are stationary layers; only real consecutive pin pairs
   contribute ink to the thread layer. Pin 001 is due north. */
(() => {
  'use strict';

  const TAU = 2 * Math.PI;
  const states = new WeakMap();
  let grainTile;

  function surface(w, h, ratio) {
    const el = document.createElement('canvas');
    el.width = Math.max(1, Math.round(w * ratio));
    el.height = Math.max(1, Math.round(h * ratio));
    const ctx = el.getContext('2d');
    ctx.scale(el.width / w, el.height / h);
    return {el, ctx};
  }

  function disc(ctx, x, y, radius, fill) {
    ctx.fillStyle = fill;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, TAU);
    ctx.fill();
  }

  function grain(ctx, w, h, opacity) {
    if (!grainTile) {
      grainTile = document.createElement('canvas');
      grainTile.width = grainTile.height = 121;
      const tile = grainTile.getContext('2d');
      const pixels = tile.createImageData(121, 121);
      let seed = 8623;
      for (let i = 0; i < pixels.data.length; i += 4) {
        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
        const light = (seed >>> 31) * 255;
        pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = light;
        pixels.data[i + 3] = (seed >>> 20) % 110;
      }
      tile.putImageData(pixels, 0, 0);
    }
    ctx.save();
    ctx.globalAlpha = opacity;
    ctx.fillStyle = ctx.createPattern(grainTile, 'repeat');
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }

  function drawMat(ctx, w, h, cx, cy) {
    const field = ctx.createRadialGradient(cx * 0.7, cy * 0.65, h * 0.12, cx, cy, w * 0.8);
    field.addColorStop(0, '#304b4a');
    field.addColorStop(0.52, '#23403f');
    field.addColorStop(1, '#142d30');
    ctx.fillStyle = field;
    ctx.fillRect(0, 0, w, h);
    grain(ctx, w, h, 0.12);
    const spacing = 23;
    for (const major of [false, true]) {
      ctx.beginPath();
      for (let i = -Math.ceil(cx / spacing); i <= Math.ceil((w - cx) / spacing); i++) {
        if ((i % 5 === 0) !== major) continue;
        const x = cx + spacing * i;
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
      }
      for (let i = -Math.ceil(cy / spacing); i <= Math.ceil((h - cy) / spacing); i++) {
        if ((i % 5 === 0) !== major) continue;
        const y = cy + spacing * i;
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
      }
      ctx.strokeStyle = major ? 'rgba(209,224,202,.18)' : 'rgba(209,224,202,.085)';
      ctx.lineWidth = major ? 0.75 : 0.65;
      ctx.stroke();
    }
    ctx.beginPath();
    for (let x = cx % 115; x < w; x += 115) {
      for (let y = cy % 115; y < h; y += 115) {
        ctx.moveTo(x - 2.4, y); ctx.lineTo(x + 2.4, y);
        ctx.moveTo(x, y - 2.4); ctx.lineTo(x, y + 2.4);
      }
    }
    ctx.strokeStyle = 'rgba(211,224,205,.29)';
    ctx.lineWidth = 0.8;
    ctx.stroke();
  }

  function drawDisc(ctx, s) {
    const {w, h, cx, cy, r, edge} = s;
    ctx.save();
    ctx.shadowBlur = edge * 2.4;
    ctx.shadowOffsetX = edge * 0.3;
    ctx.shadowOffsetY = edge * 1.4;
    ctx.shadowColor = 'rgba(4,16,15,.6)';
    disc(ctx, cx, cy + edge * 0.36, r + edge + 0.4, '#846a50');
    ctx.restore();
    disc(ctx, cx, cy + edge * 0.2, r + edge, '#aa9271');
    const paper = ctx.createLinearGradient(cx - r, cy - r, cx + r, cy + r);
    paper.addColorStop(0, '#f8f3e6');
    paper.addColorStop(0.64, '#f0ebdc');
    paper.addColorStop(1, '#e7e1d1');
    disc(ctx, cx, cy, r + edge, paper);
    ctx.save();
    ctx.clip();
    grain(ctx, w, h, 0.108);
    ctx.restore();
    ctx.strokeStyle = 'rgba(255,255,248,.62)';
    ctx.lineWidth = 0.9;
    ctx.beginPath();
    ctx.arc(cx, cy, r + edge - 0.65, 0, TAU);
    ctx.stroke();
  }

  function drawPins(ctx, s) {
    const {cx, cy, r, edge, points} = s;
    const head = Math.max(1.08, Math.min(2.2, r * 0.0096));
    points.forEach(({x, y}, i) => {
      disc(ctx, x + head * 0.35, y + head * 0.62, head * 1.12, 'rgba(66,47,26,.32)');
      disc(ctx, x, y, head, i === 0 ? '#ac492b' : '#6e6857');
      disc(ctx, x - head * 0.12, y - head * 0.18, head * 0.7, i === 0 ? '#df8c61' : '#bbb7a4');
      disc(ctx, x - head * 0.29, y - head * 0.32, head * 0.29, '#f7f1df');
    });

    const labels = s.w < 440 ? 4 : 8;
    const fontSize = Math.max(9, Math.min(11, r * 0.052));
    ctx.font = '500 ' + fontSize + 'px ui-monospace, "Liberation Mono", monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (let k = 0; k < labels; k++) {
      const i = Math.round(k * points.length / labels);
      const angle = TAU * i / points.length;
      const dx = Math.sin(angle), dy = -Math.cos(angle);
      const start = r + edge + 3;
      ctx.beginPath();
      ctx.moveTo(cx + dx * start, cy + dy * start);
      ctx.lineTo(cx + dx * (start + 4), cy + dy * (start + 4));
      ctx.lineWidth = 0.85;
      ctx.strokeStyle = i === 0 ? '#eab087' : '#91a7a0';
      ctx.stroke();
      const offset = start + 12 + 3.5 * Math.abs(dx);
      ctx.fillStyle = i === 0 ? '#ffd3ab' : '#ced9cd';
      ctx.fillText(String(i + 1).padStart(3, '0'), cx + dx * offset, cy + dy * offset);
    }
  }

  function setup(w, h, ratio, pins) {
    const cx = w * 0.5, cy = h * 0.49;
    const r = Math.min(w * 0.41, h * 0.389);
    const edge = Math.max(3, Math.min(7, r * 0.029));
    const points = Array.from({length: pins}, (_, i) => {
      const angle = TAU * i / pins;
      return {x: cx + r * Math.sin(angle), y: cy - r * Math.cos(angle)};
    });
    const s = {w, h, ratio, pins, points, cx, cy, r, edge,
      base: surface(w, h, ratio), lines: surface(w, h, ratio), hardware: surface(w, h, ratio),
      path: null, drawn: 0};
    drawMat(s.base.ctx, w, h, cx, cy);
    drawDisc(s.base.ctx, s);
    drawPins(s.hardware.ctx, s);
    return s;
  }

  function layThreads(s, path, step) {
    const ctx = s.lines.ctx;
    if (path !== s.path || step < s.drawn) {
      ctx.clearRect(0, 0, s.w, s.h);
      s.drawn = 0;
      s.path = path;
    }
    const diameter = 2 * s.r;
    ctx.lineWidth = Math.max(0.35, diameter / 650);
    ctx.strokeStyle = 'rgba(25,28,25,.35)';
    for (let i = s.drawn; i < step; i++) {
      const a = s.points[path[i]], b = s.points[path[i + 1]];
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    }
    s.drawn = step;
  }

  function paint(canvas, {pins, path = [], step = 0, mode = 'thread', image, highlight = false}) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w < 1 || h < 1 || !pins) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2.5);
    let s = states.get(canvas);
    if (!s || s.w !== w || s.h !== h || s.ratio !== ratio || s.pins !== pins) {
      s = setup(w, h, ratio, pins);
      canvas.width = s.base.el.width;
      canvas.height = s.base.el.height;
      states.set(canvas, s);
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
    ctx.drawImage(s.base.el, 0, 0, w, h);
    step = Math.max(0, Math.min(path.length - 1, Math.floor(step)));
    if (mode === 'source' && image) {
      ctx.save();
      ctx.beginPath();
      ctx.arc(s.cx, s.cy, s.r, 0, TAU);
      ctx.clip();
      ctx.globalCompositeOperation = 'multiply';
      ctx.drawImage(image, s.cx - s.r, s.cy - s.r, s.r * 2, s.r * 2);
      ctx.restore();
    } else {
      layThreads(s, path, step);
      ctx.drawImage(s.lines.el, 0, 0, w, h);
      if (highlight && step > 0) {
        const a = s.points[path[step - 1]], b = s.points[path[step]];
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.strokeStyle = '#a94525';
        ctx.lineWidth = 1.4;
        ctx.stroke();
        disc(ctx, b.x, b.y, s.edge, '#ad5432');
      }
    }
    ctx.drawImage(s.hardware.el, 0, 0, w, h);
  }

  globalThis.ThreadBoard = {paint};
})();
