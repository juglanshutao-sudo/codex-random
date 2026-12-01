(function () {
  'use strict';

  const commonJS = typeof module !== 'undefined' && module.exports;
  const solver = commonJS ? require('./solver.js') : globalThis.ThreadSolver;
  const rings = new Map();
  const layers = new WeakMap();
  const tau = 2 * Math.PI;
  const exhibitSide = 226;

  // All display and export geometry is expressed in millimetres about the centre.
  function ringFor(pinCount) {
    if (!rings.has(pinCount)) {
      const normalized = solver.pins(pinCount);
      const mmPerUnit = 100 / (.5 - normalized[0].y);
      const points = normalized.map(({ x, y }) => ({
        x: (x - .5) * mmPerUnit,
        y: (y - .5) * mmPerUnit
      }));
      rings.set(pinCount, { points, width: solver.LINE_WIDTH * mmPerUnit });
    }
    return rings.get(pinCount);
  }

  function visibleSteps(path, step) {
    const total = Math.max(0, path.length - 1);
    return step === undefined ? total : Math.max(0, Math.min(total, Math.floor(step)));
  }

  function revision(path, original, lock, i) {
    if (i <= lock) return 'locked';
    return path[i - 1] !== original[i - 1] || path[i] !== original[i] ? 'rerouted' : 'retained';
  }

  function closedPins(blocked, count) {
    return [...new Set(blocked)].filter(i => Number.isInteger(i) && i >= 0 && i < count).sort((a, b) => a - b);
  }

  function distance(a, b) {
    return Math.hypot(b.x - a.x, b.y - a.y);
  }

  function length(path, pinCount, step) {
    const { points } = ringFor(pinCount);
    const end = visibleSteps(path, step);
    let mm = 0;
    for (let i = 1; i <= end; i++) mm += distance(points[path[i - 1]], points[path[i]]);
    return mm / 1000;
  }

  function circle(ctx, x, y, radius, fill) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, tau);
    ctx.fillStyle = fill;
    ctx.fill();
  }

  function stroke(ctx, ax, ay, bx, by) {
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(bx, by);
    ctx.stroke();
  }

  function paperGrain(ctx) {
    let state = 13643;
    function sample() {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return state / 4294967296;
    }
    // Small irregular fibres keep their positions as the board resizes.
    ctx.save();
    ctx.beginPath();
    ctx.arc(0, 0, 102.8, 0, tau);
    ctx.clip();
    ctx.lineWidth = .12;
    ctx.strokeStyle = 'rgba(124, 101, 66, .15)';
    ctx.beginPath();
    for (let i = 0; i < 6200; i++) {
      const x = (sample() - .5) * 206;
      const y = (sample() - .5) * 206;
      const angle = sample() * tau;
      const size = .15 + sample() * .65;
      ctx.moveTo(x, y);
      ctx.lineTo(x + Math.cos(angle) * size, y + Math.sin(angle) * size);
    }
    ctx.stroke();
    ctx.restore();
  }

  function board(ctx, points) {
    const shadow = ctx.createRadialGradient(1.2, 3.5, 99, 1.2, 3.5, 110);
    shadow.addColorStop(0, 'rgba(9, 14, 8, .59)');
    shadow.addColorStop(.55, 'rgba(9, 14, 8, .35)');
    shadow.addColorStop(1, 'rgba(9, 14, 8, 0)');
    circle(ctx, 1.2, 3.5, 110, shadow);

    const edge = ctx.createLinearGradient(-59, -91, 63, 94);
    edge.addColorStop(0, '#f1e7c9');
    edge.addColorStop(.46, '#d3c8ae');
    edge.addColorStop(.78, '#998c73');
    edge.addColorStop(1, '#786e59');
    circle(ctx, 0, 1.25, 104.8, edge);

    const bevel = ctx.createLinearGradient(-63, -81, 64, 95);
    bevel.addColorStop(0, '#fffbed');
    bevel.addColorStop(.5, '#f0e9d4');
    bevel.addColorStop(1, '#c8bfa8');
    circle(ctx, 0, 0, 104.8, bevel);

    const paper = ctx.createRadialGradient(-40, -48, 6, 0, 0, 122);
    paper.addColorStop(0, '#faf6e9');
    paper.addColorStop(.68, '#f4efdf');
    paper.addColorStop(1, '#e9e1ce');
    circle(ctx, 0, 0, 103.65, paper);
    paperGrain(ctx);

    // A fine registration mark every twelve pins, with a brass inlay at noon.
    ctx.strokeStyle = 'rgba(116, 88, 50, .51)';
    ctx.lineWidth = .22;
    for (let i = 0; i < points.length; i += 12) {
      const { x, y } = points[i];
      stroke(ctx, x * 1.019, y * 1.019, x * 1.0305, y * 1.0305);
    }
    ctx.fillStyle = '#9b7042';
    ctx.beginPath();
    ctx.moveTo(0, -101.8);
    ctx.lineTo(-.64, -103.25);
    ctx.lineTo(.64, -103.25);
    ctx.closePath();
    ctx.fill();
  }

  function pinHeads(ctx, points) {
    points.forEach(({ x, y }, index) => {
      // The shank and off-centre glint read as metal at both phone and desktop sizes.
      circle(ctx, x + .28, y + .40, .71, 'rgba(63, 47, 25, .29)');
      circle(ctx, x, y, .62, index === 0 ? '#73502e' : '#786e59');
      circle(ctx, x - .035, y - .075, .47, index === 0 ? '#bf8b47' : '#b4aa91');
      circle(ctx, x - .14, y - .19, .18, index === 0 ? '#fff0bb' : '#f4edd9');
    });
  }

  function setPlateTransform(ctx, width, height) {
    const scale = Math.min(width, height) / exhibitSide;
    ctx.setTransform(scale, 0, 0, scale, width / 2, height / 2);
  }

  function makeLayer(canvas, width, height, paint, points) {
    const layer = canvas.ownerDocument.createElement('canvas');
    layer.width = width;
    layer.height = height;
    const ctx = layer.getContext('2d');
    setPlateTransform(ctx, width, height);
    paint(ctx, points);
    return layer;
  }

  function drawClosures(ctx, points, blocked) {
    ctx.lineCap = 'round';
    for (const i of blocked) {
      const { x, y } = points[i];
      const angle = Math.atan2(y, x);
      ctx.beginPath();
      ctx.arc(0, 0, 103.1, angle - .0105, angle + .0105);
      ctx.strokeStyle = '#a04d35';
      ctx.lineWidth = .91;
      ctx.stroke();
      circle(ctx, x, y, 1.61, '#f9eedb');
      circle(ctx, x, y, 1.39, '#8f432e');
      ctx.strokeStyle = '#fff4db';
      ctx.lineWidth = .39;
      stroke(ctx, x - .59, y - .59, x + .59, y + .59);
      stroke(ctx, x + .59, y - .59, x - .59, y + .59);
    }
  }

  function draw(canvas, { path = [0], pinCount = 144, step, mark = false, original, blocked = [], lock = 0 }) {
    const box = canvas.getBoundingClientRect();
    if (box.width <= 0 || box.height <= 0) return;
    const dpr = canvas.ownerDocument.defaultView.devicePixelRatio || 1;
    const width = Math.max(1, Math.round(box.width * dpr));
    const height = Math.max(1, Math.round(box.height * dpr));
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    const { points, width: threadWidth } = ringFor(pinCount);
    let cached = layers.get(canvas);
    if (!cached || cached.width !== width || cached.height !== height || cached.pinCount !== pinCount) {
      cached = {
        width, height, pinCount,
        board: makeLayer(canvas, width, height, board, points),
        pins: makeLayer(canvas, width, height, pinHeads, points)
      };
      layers.set(canvas, cached);
    }

    const ctx = canvas.getContext('2d');
    const end = visibleSteps(path, step);
    ctx.save();
    ctx.resetTransform();
    ctx.clearRect(0, 0, width, height);
    ctx.drawImage(cached.board, 0, 0);
    setPlateTransform(ctx, width, height);
    ctx.strokeStyle = '#000';
    ctx.lineWidth = threadWidth;
    ctx.globalAlpha = solver.LINE_OPACITY;
    for (let i = 1; i <= end; i++) {
      const a = points[path[i - 1]];
      const b = points[path[i]];
      stroke(ctx, a.x, a.y, b.x, b.y);
    }
    ctx.globalAlpha = 1;
    const changed = end > 0 && original && revision(path, original, lock, end) === 'rerouted';
    if (changed) {
      const a = points[original[end - 1]];
      const b = points[original[end]];
      ctx.setLineDash([2.2, 1.65]);
      ctx.strokeStyle = '#f4edda';
      ctx.lineWidth = 1.09;
      stroke(ctx, a.x, a.y, b.x, b.y);
      ctx.strokeStyle = '#396069';
      ctx.lineWidth = .61;
      stroke(ctx, a.x, a.y, b.x, b.y);
      ctx.setLineDash([]);
    }
    if ((mark || changed) && end > 0) {
      const a = points[path[end - 1]];
      const b = points[path[end]];
      if (changed) {
        ctx.strokeStyle = '#f9efdc';
        ctx.lineWidth = 1.19;
        stroke(ctx, a.x, a.y, b.x, b.y);
      }
      ctx.lineWidth = changed ? .77 : Math.max(threadWidth, .61);
      ctx.strokeStyle = changed ? '#ad542f' : '#b47748';
      stroke(ctx, a.x, a.y, b.x, b.y);
      ctx.lineWidth = .52;
      ctx.beginPath();
      ctx.arc(b.x, b.y, 1.6, 0, tau);
      ctx.stroke();
    }
    ctx.resetTransform();
    ctx.drawImage(cached.pins, 0, 0);
    if (blocked.length) {
      setPlateTransform(ctx, width, height);
      drawClosures(ctx, points, closedPins(blocked, pinCount));
    }
    ctx.restore();
  }

  function format(value) {
    return String(Number(value.toFixed(6)));
  }

  function xml(text) {
    const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' };
    return String(text)
      .replace(/[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/gu, '')
      .replace(/[&<>"']/g, char => entities[char]);
  }

  function pinNumber(index) {
    return String(index + 1).padStart(3, '0');
  }

  function printRepair(output, path, original, points, end, closed, fixed) {
    const numbers = closed.map(pinNumber).join(' ');
    output.push('<metadata id="repair" data-locked-steps="' + fixed + '" data-closed-pins="' + numbers + '">Closed pins apply after the locked prefix. Hollow rings identify replacement pins used in this excerpt.</metadata>',
      '<g id="repair-key" font-family="sans-serif" fill="#69513d">',
      '<text x="-99" y="-95" font-size="2.9">修复线谱 · 已绕 ' + fixed + ' 段</text>',
      '<text x="-99" y="-90.8" font-size="2.4">× 停用钉　○ 替代钉</text>',
      '<text x="-99" y="-86.8" font-size="2.4">' + numbers + '</text>',
      '</g>');
    const replacements = new Set();
    for (let i = fixed + 1; i <= end; i++) {
      if (path[i] !== original[i]) replacements.add(path[i]);
    }
    for (const i of replacements) {
      const { x, y } = points[i];
      output.push('<circle id="replacement-' + pinNumber(i) + '" cx="' + format(x) + '" cy="' + format(y) + '" r="1.27" fill="none" stroke="#995531" stroke-width=".34"/>');
    }
    for (const i of closed) {
      const { x, y } = points[i];
      output.push('<g id="closed-' + pinNumber(i) + '" transform="translate(' + format(x) + ' ' + format(y) + ')">',
        '<circle r="1.29" fill="#8f432e" stroke="#f9eedb" stroke-width=".23"/>',
        '<path d="M-.57 -.57L.57 .57M.57 -.57L-.57 .57" fill="none" stroke="#fff4db" stroke-width=".38" stroke-linecap="round"/>',
        '</g>');
    }
  }

  function svg({ path = [0], pinCount = 144, step, title = '', original, blocked = [], lock = 0 }) {
    const { points, width } = ringFor(pinCount);
    const end = visibleSteps(path, step);
    const fixed = visibleSteps(path, Number(lock) || 0);
    const output = [
      '<?xml version="1.0" encoding="UTF-8"?>',
      '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="210mm" viewBox="-105 -105 210 210" role="img" aria-labelledby="title description">',
      '<title id="title">' + xml(title || 'Threadform') + ' · Threadform plate</title>',
      '<desc id="description">Print at 100% for a 200 mm pitch circle. ' + pinCount + ' pins numbered clockwise from 001 at the top. Every twelfth pin is labelled. ' + end + ' consecutive thread segments.</desc>',
      '<circle cx="0" cy="0" r="104.6" fill="#f6f1e3" stroke="#b7ac93" stroke-width=".25"/>',
      '<g id="thread" stroke="#000" stroke-width="' + format(width) + '" stroke-opacity="' + solver.LINE_OPACITY + '">'
    ];
    for (let i = 1; i <= end; i++) {
      const a = points[path[i - 1]];
      const b = points[path[i]];
      const status = original ? ' data-revision="' + revision(path, original, fixed, i) + '"' : '';
      output.push('<line x1="' + format(a.x) + '" y1="' + format(a.y) + '" x2="' + format(b.x) + '" y2="' + format(b.y) + '"' + status + '/>');
    }
    output.push('</g>', '<g id="pins" fill="#887758">');
    points.forEach(({ x, y }, i) => {
      const n = pinNumber(i);
      output.push('<circle id="pin-' + n + '" cx="' + format(x) + '" cy="' + format(y) + '" r=".56"><title>Pin ' + n + '</title></circle>');
    });
    output.push('</g>',
      '<circle id="origin" cx="0" cy="-100" r=".98" fill="none" stroke="#906334" stroke-width=".24"/>',
      '<g id="labels" fill="#564938" font-family="sans-serif" font-size="2.35" text-anchor="middle" dominant-baseline="central">');
    for (let i = 0; i < points.length; i += 12) {
      const x = format(points[i].x * 1.0255);
      const y = format(points[i].y * 1.0255);
      const degrees = 360 * i / pinCount;
      const rotation = degrees > 90 && degrees <= 270 ? degrees - 180 : degrees;
      output.push('<text x="' + x + '" y="' + y + '" transform="rotate(' + format(rotation) + ' ' + x + ' ' + y + ')">' + pinNumber(i) + '</text>');
    }
    output.push('</g>');
    if (original) printRepair(output, path, original, points, end, closedPins(blocked, pinCount), fixed);
    output.push('</svg>');
    return output.join('\n');
  }

  function csv({ path = [0], pinCount = 144, step, title = '', original, blocked = [], lock = 0 }) {
    const { points } = ringFor(pinCount);
    const end = visibleSteps(path, step);
    const raw = String(title);
    const safe = /^\s*[=+@-]|^[\t\r\n]/u.test(raw) ? "'" + raw : raw;
    const source = '"' + safe.replace(/"/g, '""') + '"';
    let header = 'step,from_pin,to_pin,chord_mm,cumulative_cm,source';
    if (original) header += ',original_from_pin,original_to_pin,revision,locked_steps,closed_pins';
    const rows = [header];
    const fixed = visibleSteps(path, Number(lock) || 0);
    const closures = '"' + closedPins(blocked, pinCount).map(pinNumber).join(' ') + '"';
    let total = 0;
    for (let i = 1; i <= end; i++) {
      const from = path[i - 1];
      const to = path[i];
      const mm = distance(points[from], points[to]);
      total += mm;
      const row = [i, pinNumber(from), pinNumber(to), mm.toFixed(2), (total / 10).toFixed(2), source];
      if (original) {
        row.push(pinNumber(original[i - 1]), pinNumber(original[i]), revision(path, original, fixed, i), fixed, closures);
      }
      rows.push(row.join(','));
    }
    return rows.join('\r\n') + '\r\n';
  }

  const api = { draw, svg, csv, length };
  if (commonJS) module.exports = api;
  else globalThis.ThreadPlate = api;
})();
