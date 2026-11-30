(function () {
  'use strict';

  const paper = '#faf3dc';
  const ink = '#37453b';
  const water = '#265b73';
  const umber = '#99623d';
  const serif = '"Songti SC", "Noto Serif CJK SC", "SimSun", serif';
  const latin = 'Georgia, "Times New Roman", serif';
  const mono = '"Courier New", monospace';

  function circle(ctx, point, radius, fill, stroke, weight) {
    ctx.beginPath();
    ctx.arc(point.x, point.y, radius, 0, Math.PI * 2);
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = weight;
      ctx.stroke();
    }
  }

  function letterpress(ctx, label, x, y, color) {
    ctx.lineJoin = 'round';
    ctx.lineWidth = 3;
    ctx.strokeStyle = 'rgba(250,243,220,0.92)';
    ctx.strokeText(label, x, y);
    ctx.fillStyle = color;
    ctx.fillText(label, x, y);
  }

  // A 1–2–5 interval in real metres, shared by the grid and scale bar.
  function metricInterval(maximum) {
    const power = 10 ** Math.floor(Math.log10(maximum));
    const unit = maximum / power;
    return (unit >= 5 ? 5 : unit >= 2 ? 2 : 1) * power;
  }

  function metricLabel(metres) {
    const value = metres >= 1000 ? metres / 1000 : metres;
    return Number(value.toPrecision(3)) + (metres >= 1000 ? ' km' : ' m');
  }

  function marginMarks(ctx, width, height, terrain, compact) {
    const inset = compact ? 4 : 7;
    const span = terrain.w * terrain.cellSize;
    const rise = terrain.h * terrain.cellSize;
    const interval = metricInterval(span / (compact ? 3 : 4));
    const stepX = width * interval / span;
    const stepY = height * interval / rise;
    ctx.lineWidth = 0.65;
    ctx.strokeStyle = 'rgba(63,77,66,0.15)';
    ctx.setLineDash([1.5, 4]);
    ctx.beginPath();
    for (let x = stepX; x < width - inset; x += stepX) {
      ctx.moveTo(x, inset); ctx.lineTo(x, height - inset);
    }
    for (let y = stepY; y < height - inset; y += stepY) {
      ctx.moveTo(inset, y); ctx.lineTo(width - inset, y);
    }
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.lineWidth = 0.7;
    ctx.strokeStyle = 'rgba(60,67,56,0.42)';
    ctx.strokeRect(inset, inset, width - 2 * inset, height - 2 * inset);
    ctx.beginPath();
    for (let x = stepX / 2; x < width - inset; x += stepX / 2) {
      ctx.moveTo(x, inset); ctx.lineTo(x, inset + 3.5);
      ctx.moveTo(x, height - inset); ctx.lineTo(x, height - inset - 3.5);
    }
    for (let y = stepY / 2; y < height - inset; y += stepY / 2) {
      ctx.moveTo(inset, y); ctx.lineTo(inset + 3.5, y);
      ctx.moveTo(width - inset, y); ctx.lineTo(width - inset - 3.5, y);
    }
    ctx.stroke();
    if (compact) return;
    ctx.font = '9px ' + mono;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    for (let n = 1; n * stepX < width - 58; n++) {
      letterpress(ctx, metricLabel(n * interval), n * stepX, inset + 6, '#697263');
    }
  }

  function compass(ctx, width, compact) {
    const x = width - (compact ? 20 : 34);
    const y = compact ? 22 : 37;
    const size = compact ? 8 : 12;
    ctx.font = 'bold ' + (compact ? 10 : 12) + 'px ' + latin;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'bottom';
    letterpress(ctx, 'N', x, y - 2, ink);
    ctx.beginPath();
    ctx.moveTo(x, y); ctx.lineTo(x + size * 0.44, y + size * 1.65);
    ctx.lineTo(x, y + size * 1.25); ctx.lineTo(x - size * 0.44, y + size * 1.65);
    ctx.closePath();
    ctx.fillStyle = paper; ctx.fill();
    ctx.strokeStyle = ink; ctx.lineWidth = 0.9; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x, y); ctx.lineTo(x, y + size * 1.25);
    ctx.lineTo(x - size * 0.44, y + size * 1.65); ctx.closePath();
    ctx.fillStyle = ink; ctx.fill();
    return { x: x - 10, y: y - 19, w: 20, h: 20 + size * 1.65 };
  }

  function scaleBar(ctx, width, height, terrain, compact) {
    const metresPerPixel = terrain.w * terrain.cellSize / width;
    const metres = metricInterval(metresPerPixel * (compact ? 70 : 110));
    const length = metres / metresPerPixel;
    const x = compact ? 16 : 27;
    const y = height - (compact ? 16 : 23);
    const label = metricLabel(metres);
    ctx.font = (compact ? '9px ' : '10px ') + mono;
    ctx.textBaseline = 'bottom';
    ctx.textAlign = 'left';
    letterpress(ctx, '0', x - 2, y - 3, ink);
    ctx.textAlign = 'right';
    letterpress(ctx, label, x + length + 2, y - 3, ink);
    ctx.fillStyle = paper; ctx.fillRect(x, y, length, 3);
    ctx.fillStyle = ink; ctx.fillRect(x, y, length / 2, 3);
    ctx.strokeStyle = ink; ctx.lineWidth = 0.8; ctx.strokeRect(x, y, length, 3);
    return { x: x - 3, y: y - 16, w: length + 7, h: 22 };
  }

  function route(ctx, points, former, compact) {
    if (points.length < 2) return;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(points[0].x, points[0].y);
    for (const p of points.slice(1)) ctx.lineTo(p.x, p.y);
    ctx.setLineDash(former ? [4, 4] : []);
    ctx.strokeStyle = 'rgba(250,243,220,0.9)';
    ctx.lineWidth = former ? 3.8 : compact ? 3.8 : 5;
    ctx.stroke();
    ctx.strokeStyle = former ? umber : water;
    ctx.lineWidth = former ? 1.7 : compact ? 2 : 2.8;
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Move at constant screen distance, including diagonal D8 steps.
  function traveller(ctx, points, progress, compact) {
    if (points.length < 2 || !(progress > 0 && progress < 1)) return;
    const lengths = [0];
    for (let i = 1; i < points.length; i++) {
      lengths.push(lengths[i - 1] + Math.hypot(
        points[i].x - points[i - 1].x, points[i].y - points[i - 1].y));
    }
    const distance = progress * lengths[lengths.length - 1];
    const end = lengths.findIndex(value => value >= distance);
    if (end < 1) return;
    const start = points[end - 1], finish = points[end];
    const fraction = (distance - lengths[end - 1]) / (lengths[end] - lengths[end - 1]);
    const p = { x: start.x + (finish.x - start.x) * fraction,
      y: start.y + (finish.y - start.y) * fraction };
    circle(ctx, p, compact ? 4 : 5.2, water, paper, 1.5);
    circle(ctx, p, compact ? 1.2 : 1.7, paper);
  }

  function collides(a, b) {
    const gap = 2;
    return a.x < b.x + b.w + gap && a.x + a.w + gap > b.x &&
      a.y < b.y + b.h + gap && a.y + a.h + gap > b.y;
  }

  // Try alternate sides of each mark before abbreviating an outlet to its letter.
  function findSpace(p, w, h, bounds, occupied) {
    const gap = bounds.compact ? 7 : 9;
    const nearLeft = p.x < bounds.width * 0.72;
    const vertical = p.y > bounds.height * 0.75 ? -1 : 1;
    const candidates = [];
    for (const offset of [gap, gap + 10, gap + 22]) {
      for (const sign of [vertical, -vertical]) {
        const top = sign > 0 ? p.y + offset : p.y - offset - h;
        const right = p.x + offset;
        const left = p.x - offset - w;
        for (const x of nearLeft ? [right, left] : [left, right]) {
          candidates.push({ x, y: top, w, h });
        }
        candidates.push({ x: p.x - w / 2, y: top, w, h });
      }
    }
    const margin = bounds.compact ? 6 : 10;
    return candidates.find(rect => rect.x >= margin && rect.y >= margin &&
      rect.x + rect.w <= bounds.width - margin && rect.y + rect.h <= bounds.height - margin &&
      !occupied.some(block => collides(rect, block)));
  }

  function leader(ctx, p, label, color) {
    const tx = Math.min(Math.max(p.x, label.x), label.x + label.w);
    const ty = Math.min(Math.max(p.y, label.y), label.y + label.h);
    const dx = tx - p.x, dy = ty - p.y;
    const length = Math.hypot(dx, dy);
    if (length < 7) return;
    ctx.beginPath();
    ctx.moveTo(p.x + dx * 5 / length, p.y + dy * 5 / length);
    ctx.lineTo(tx, ty);
    ctx.lineWidth = 2; ctx.strokeStyle = paper; ctx.stroke();
    ctx.lineWidth = 0.75; ctx.strokeStyle = color; ctx.stroke();
  }

  function outlet(ctx, p, name, letter, bounds, occupied) {
    const badge = bounds.compact ? 15 : 18;
    const size = bounds.compact ? 11 : 13;
    ctx.font = '600 ' + size + 'px ' + serif;
    const fullWidth = badge + 5 + ctx.measureText(name).width;
    let label = name && findSpace(p, fullWidth, badge, bounds, occupied);
    const showName = Boolean(label);
    if (!label) label = findSpace(p, badge, badge, bounds, occupied);
    circle(ctx, p, 3.5, ink, paper, 1.6);
    if (!label) return;
    occupied.push(label);
    leader(ctx, p, label, ink);
    ctx.fillStyle = ink;
    ctx.fillRect(label.x, label.y, badge, badge);
    ctx.strokeStyle = paper; ctx.lineWidth = 1;
    ctx.strokeRect(label.x + 0.5, label.y + 0.5, badge - 1, badge - 1);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = 'bold ' + size + 'px ' + latin;
    ctx.fillStyle = paper;
    ctx.fillText(letter, label.x + badge / 2, label.y + badge / 2 + 0.5);
    if (showName) {
      ctx.font = '600 ' + size + 'px ' + serif;
      ctx.textAlign = 'left';
      letterpress(ctx, name, label.x + badge + 5, label.y + badge / 2, ink);
    }
  }

  function pointLabel(ctx, p, text, color, bounds, occupied) {
    ctx.font = '600 ' + (bounds.compact ? 10 : 12) + 'px ' + serif;
    const rect = findSpace(p, ctx.measureText(text).width, bounds.compact ? 12 : 15, bounds, occupied);
    if (!rect) return;
    leader(ctx, p, rect, color);
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    letterpress(ctx, text, rect.x, rect.y + rect.h / 2, color);
    occupied.push(rect);
  }

  function passMark(ctx, p, compact) {
    const r = compact ? 4.4 : 5.7;
    ctx.beginPath();
    ctx.moveTo(p.x, p.y - r);
    ctx.lineTo(p.x + r, p.y + r * 0.76);
    ctx.lineTo(p.x - r, p.y + r * 0.76);
    ctx.closePath();
    ctx.fillStyle = paper; ctx.fill();
    ctx.lineWidth = 1.5; ctx.strokeStyle = umber; ctx.stroke();
  }

  function draw(canvas, terrain, flow, plate, options = {}) {
    const ctx = canvas.getContext('2d');
    const width = options.logicalWidth || canvas.clientWidth || canvas.width;
    if (!(width > 0 && canvas.width > 0 && canvas.height > 0)) return;
    const ratio = canvas.width / width, height = canvas.height / ratio;
    const compact = width < 510;
    const bounds = { width, height, compact };
    const project = index => ({
      x: (index % terrain.w + 0.5) / terrain.w * width,
      y: (Math.floor(index / terrain.w) + 0.5) / terrain.h * height
    });
    const selected = options.selected ?? terrain.source;
    const path = options.path || (flow?.next && globalThis.Hydro?.trace(flow.next, selected)) || [];
    const points = Array.from(path, project);
    const start = project(selected), pass = project(terrain.pass);
    const mouths = Array.from(terrain.outlets, project);
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    marginMarks(ctx, width, height, terrain, compact);
    if (options.basePath) route(ctx, Array.from(options.basePath, project), true, compact);
    route(ctx, points, false, compact);

    const occupied = [start, pass, ...mouths].map(p =>
      ({ x: p.x - 4, y: p.y - 4, w: 8, h: 8 }));
    occupied.push(compass(ctx, width, compact), scaleBar(ctx, width, height, terrain, compact));
    mouths.forEach((p, index) => outlet(ctx, p, plate?.outletNames?.[index] || '',
      String.fromCharCode(65 + index), bounds, occupied));
    pointLabel(ctx, start, '落雨点', water, bounds, occupied);
    pointLabel(ctx, pass, '山口', umber, bounds, occupied);
    passMark(ctx, pass, compact);
    const sameAsPass = selected === terrain.pass;
    circle(ctx, start, compact ? 4 : 5, sameAsPass ? 'transparent' : water, paper, 1.5);
    if (sameAsPass) {
      circle(ctx, start, compact ? 7 : 9, 'transparent', water, 1.5);
    } else {
      circle(ctx, start, compact ? 1.3 : 1.7, paper);
    }
    traveller(ctx, points, options.progress, compact);
    ctx.restore();
  }

  globalThis.MapInk = { draw };
})();
