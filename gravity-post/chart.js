// A chart unit is one physical planet radius. Both frames use the same chart orientation.
(function () {
  'use strict';

  function hash2(x, y) {
    let n = Math.imul(x, 374761393) + Math.imul(y, 668265263);
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
  }

  function noise2(x, y) {
    const i = Math.floor(x), j = Math.floor(y);
    const dx = x - i, dy = y - j;
    const u = dx * dx * (3 - 2 * dx), v = dy * dy * (3 - 2 * dy);
    const a = hash2(i, j), b = hash2(i + 1, j);
    const c = hash2(i, j + 1), d = hash2(i + 1, j + 1);
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v;
  }

  const atmospheres = [
    [[115, 62, 34], [213, 156, 94], [255, 226, 177]],
    [[56, 78, 91], [136, 179, 173], [221, 232, 205]],
    [[100, 58, 46], [185, 121, 95], [251, 207, 155]]
  ];

  function makePlanet(index) {
    const size = 224;
    const bitmap = document.createElement('canvas');
    bitmap.width = bitmap.height = size;
    const ctx = bitmap.getContext('2d');
    const image = ctx.createImageData(size, size);
    const [dark, mid, light] = atmospheres[index % atmospheres.length];
    const tilt = -0.24 + index * 0.045;
    const ct = Math.cos(tilt), st = Math.sin(tilt);
    for (let j = 0; j < size; j++) {
      for (let i = 0; i < size; i++) {
        const x = (i + 0.5 - size / 2) / (size / 2 - 1);
        const y = (j + 0.5 - size / 2) / (size / 2 - 1);
        const rr = x * x + y * y;
        if (rr >= 1) continue;
        const z = Math.sqrt(1 - rr);
        const along = x * ct + y * st, cross = -x * st + y * ct;
        // The small axial inclination bends every cloud belt around the limb.
        const lat = Math.asin(Math.max(-1, Math.min(1, cross * 0.976 + z * 0.218)));
        const lon = Math.atan2(along, z * 0.976 - cross * 0.218);
        const s = index * 9.37;
        const broad = noise2(lon * 2.8 + s, lat * 5.4 + 7);
        const flow = noise2(lon * 12.4 + broad * 4.4, lat * 12.0 + broad * 6.8);
        const curls = noise2(lon * 29.9 + flow * 5.2, lat * 32.5 + broad * 12.4);
        // An elongated storm displaces the belts and rolls several cloud filaments around it.
        const sx = (lon + 0.54 - 0.12 * index) / 0.31;
        const sy = (lat - 0.42) / 0.108;
        const sr = Math.sqrt(sx * sx + sy * sy);
        const wrap = Math.exp(-sr * sr * 0.68);
        const latitude = lat + 0.072 * (broad - 0.5) + 0.030 * (flow - 0.5) + 0.014 * (curls - 0.5) - 0.070 * wrap * sy;
        let tone = 0.50 + 0.075 * Math.cos(latitude * 10 + s)
          + 0.17 * Math.sin(latitude * 28 + 0.9 * Math.sin(latitude * 11) + s)
          + 0.11 * Math.sin(latitude * 68 + 1.7 * broad + s)
          + 0.064 * Math.sin(latitude * 153 + flow * 4.9)
          + 0.056 * Math.sin(latitude * 284 + curls * 4.1)
          + 0.11 * (flow - 0.5) + 0.085 * (curls - 0.5);
        if (sr < 2.4) {
          const swirl = Math.cos(sr * 11.0 + flow * 1.9 - Math.atan2(sy, sx));
          const eye = Math.exp(-sr * sr * 2.4);
          tone = tone * (1 - 0.68 * eye) + 0.14 * eye + (0.24 * swirl + 0.02) * wrap;
        }
        const grain = hash2(i + 3, j + index * 271);
        tone = Math.min(1, Math.max(0, tone + (grain - 0.5) * 0.09));
        const mix = tone < 0.5 ? tone * 2 : (tone - 0.5) * 2;
        const start = tone < 0.5 ? dark : mid, end = tone < 0.5 ? mid : light;
        const sun = Math.max(0, x * -0.87 + y * -0.34 + z * 0.38);
        const luminous = Math.pow(sun, 0.54);
        const night = 0.07 + 0.028 * z;
        const limb = Math.exp(-z * 12.5) * Math.max(0, -x * 0.87 - y * 0.34);
        const at = (j * size + i) * 4;
        for (let c = 0; c < 3; c++) {
          image.data[at + c] = (start[c] * (1 - mix) + end[c] * mix) * (night + 0.99 * luminous) + 4.8 * (1 - luminous) + limb * (c === 2 ? 64 : 45);
        }
        image.data[at + 3] = Math.min(1, (1 - Math.sqrt(rr)) * size / 2 + 0.5) * 255;
      }
    }
    ctx.putImageData(image, 0, 0);
    return bitmap;
  }

  const TAU = Math.PI * 2;
  const page = '#0e141a';
  const lime = '#d7fa82';
  const gold = '#f5c88d';
  const silver = '#b4bec2';
  const compactFont = '"Noto Sans CJK SC", "Microsoft YaHei", sans-serif';
  const mono = '"IBM Plex Mono", "Courier New", monospace';
  const surfaces = [];
  const charts = new WeakMap();

  function line(ctx, x1, y1, x2, y2) {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  }

  function circle(ctx, x, y, radius) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, TAU);
  }

  function sheet(w, h, dpr) {
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(w * dpr));
    canvas.height = Math.max(1, Math.round(h * dpr));
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    return { canvas, ctx };
  }

  function nightSky(w, h, dpr) {
    const { canvas, ctx } = sheet(w, h, dpr);
    const dust = ctx.createRadialGradient(w * 0.47, h * 0.52, 0, w * 0.47, h * 0.52, w * 0.66);
    dust.addColorStop(0, '#1a2125');
    dust.addColorStop(0.53, '#141b20');
    dust.addColorStop(1, page);
    ctx.fillStyle = dust;
    ctx.fillRect(0, 0, w, h);
    // Very low contrast dust and discrete stars leave the survey marks legible.
    const wash = sheet(Math.ceil(w / 5), Math.ceil(h / 5), 1);
    const fog = wash.ctx.createImageData(wash.canvas.width, wash.canvas.height);
    for (let j = 0; j < fog.height; j++) {
      for (let i = 0; i < fog.width; i++) {
        const off = (j * fog.width + i) * 4;
        const cloud = 0.67 * noise2(i * 0.061 + 8, j * 0.082) + 0.33 * noise2(i * 0.196, j * 0.22);
        const band = (j / fog.height - 0.43 + 0.24 * i / fog.width) * 2.8;
        fog.data[off] = 122;
        fog.data[off + 1] = 133;
        fog.data[off + 2] = 139;
        fog.data[off + 3] = Math.max(0, cloud - 0.35) * 16 * Math.exp(-band * band);
      }
    }
    wash.ctx.putImageData(fog, 0, 0);
    ctx.drawImage(wash.canvas, 0, 0, w, h);
    for (let i = 0; i < w * h / 300; i++) {
      const x = hash2(i, 16) * w, y = hash2(i, 31) * h;
      const magnitude = hash2(i, 78);
      const alpha = 0.11 + Math.pow(magnitude, 4) * 0.59;
      const size = 0.40 + 0.65 * Math.pow(magnitude, 7);
      ctx.fillStyle = 'rgba(205,218,221,' + alpha + ')';
      circle(ctx, x, y, size * 0.65);
      ctx.fill();
      if (magnitude > 0.992 && i % 3 === 0) {
        ctx.strokeStyle = 'rgba(220,230,225,.40)';
        ctx.lineWidth = 0.65;
        line(ctx, x - 1.7, y, x + 1.7, y);
        line(ctx, x, y - 1.7, x, y + 1.7);
      }
    }
    return canvas;
  }

  function viewport(w, h, options) {
    const { route, mission, frame } = options;
    const inertial = frame === 'inertial';
    const F = window.Flyby;
    const bendHalf = -Math.sign(mission.defaultB) * Math.atan2(F.mu,
      Math.abs(mission.defaultB) * F.radiusKm * mission.defaultV ** 2);
    const defaultChord = mission.inboundDeg * Math.PI / 180 + bendHalf;
    const angle = defaultChord - Math.sign(defaultChord || 1) * Math.atan2(h * 0.78, w);
    const cs = Math.cos(angle), sn = Math.sin(angle);
    const lean = (x, y) => ({ x: x * cs + y * sn, y: x * sn - y * cs });
    let left = Infinity, right = -Infinity, top = Infinity, bottom = -Infinity;
    function include(p, padding = 0) {
      left = Math.min(left, p.x - padding);
      right = Math.max(right, p.x + padding);
      top = Math.min(top, p.y - padding);
      bottom = Math.max(bottom, p.y + padding);
    }
    const samplePoint = p => lean(inertial ? p.ix : p.x, inertial ? p.iy : p.y);
    for (const p of route.samples) include(samplePoint(p));
    if (inertial) {
      for (const i of [0, route.samples.length - 1]) {
        const p = route.samples[i];
        include(lean(p.px, p.py), 1.2);
      }
    } else {
      include(lean(0, 0), 1.3);
    }
    const narrow = w < 510;
    const padX = narrow ? 26 : Math.max(50, w * 0.062);
    const marginTop = narrow ? 35 : 46;
    const marginBottom = narrow ? 49 : 54;
    const scale = Math.min((w - 2 * padX) / Math.max(5, right - left),
      (h - marginTop - marginBottom) / Math.max(4.8, bottom - top), w * 0.145);
    const cx = w / 2 - (right + left) * 0.5 * scale;
    const cy = (h + marginTop - marginBottom) / 2 - (bottom + top) * 0.5 * scale;
    const pixel = p => ({ x: cx + scale * p.x, y: cy + scale * p.y });
    const project = (x, y) => pixel(lean(x, y));
    return { w, h, scale, project, lean, inertial,
      points: route.samples.map(p => pixel(samplePoint(p))) };
  }

  function surveyGrid(ctx, v, center) {
    const { w, h, scale, lean } = v;
    const step = (scale < 26 ? 2 : 1) * scale;
    const across = Math.ceil(Math.hypot(w, h) / step);
    const ux = lean(1, 0), uy = lean(0, 1);
    ctx.save();
    ctx.translate(center.x, center.y);
    ctx.transform(ux.x, ux.y, uy.x, uy.y, 0, 0);
    for (let i = -across; i <= across; i++) {
      ctx.lineWidth = 0.7;
      ctx.strokeStyle = i === 0 ? 'rgba(152,173,180,.16)' : 'rgba(153,174,181,.060)';
      line(ctx, i * step, -across * step, i * step, across * step);
      line(ctx, -across * step, i * step, across * step, i * step);
    }
    ctx.strokeStyle = 'rgba(179,193,195,.24)';
    ctx.lineWidth = 0.7;
    for (let i = -across; i <= across; i += 2) {
      for (let j = -across; j <= across; j += 2) {
        const x = i * step, y = j * step;
        line(ctx, x - 2, y, x + 2, y);
        line(ctx, x, y - 2, x, y + 2);
      }
    }
    ctx.restore();

    ctx.strokeStyle = 'rgba(164,180,182,.25)';
    ctx.lineWidth = 0.7;
    for (let i = 14; i < w - 10; i += 14) {
      const len = i % 70 === 0 ? 6 : 3;
      line(ctx, i, 0, i, len);
      line(ctx, i, h, i, h - len);
    }
    for (let j = 14; j < h - 10; j += 14) {
      const len = j % 70 === 0 ? 6 : 3;
      line(ctx, 0, j, len, j);
      line(ctx, w, j, w - len, j);
    }
  }

  function drawPlanet(ctx, p, radius, index) {
    if (!surfaces[index]) surfaces[index] = makePlanet(index);
    const glow = ctx.createRadialGradient(p.x, p.y, radius * 0.87, p.x, p.y, radius * 1.55);
    const warm = index === 1 ? '158,190,184' : '226,158,85';
    glow.addColorStop(0, 'rgba(' + warm + ',.16)');
    glow.addColorStop(0.36, 'rgba(' + warm + ',.068)');
    glow.addColorStop(1, 'rgba(' + warm + ',0)');
    ctx.fillStyle = glow;
    circle(ctx, p.x, p.y, radius * 1.55);
    ctx.fill();
    ctx.drawImage(surfaces[index], p.x - radius, p.y - radius, 2 * radius, 2 * radius);
    ctx.beginPath();
    ctx.arc(p.x, p.y, radius * 0.992, Math.PI * 0.8, Math.PI * 1.48);
    ctx.lineWidth = Math.min(1.2, radius * 0.022);
    ctx.strokeStyle = index === 1 ? '#bed0c7a3' : '#ffe0abbd';
    ctx.stroke();
  }

  function entryGuide(ctx, v, route, mission) {
    const s = route.samples[0], p = v.points[0];
    const d = v.lean(s.vx + (v.inertial ? mission.planetSpeed : 0), s.vy);
    const unit = Math.hypot(d.x, d.y);
    const extension = 2 * Math.hypot(v.w, v.h) / unit;
    ctx.save();
    ctx.beginPath();
    ctx.rect(11, 11, v.w - 22, v.h - 22);
    ctx.clip();
    ctx.strokeStyle = 'rgba(203,213,210,.77)';
    ctx.lineWidth = 1.2;
    ctx.setLineDash([6, 6]);
    line(ctx, p.x, p.y, p.x + d.x * extension, p.y + d.y * extension);
    ctx.restore();
  }

  function path(ctx, points, from, to) {
    ctx.beginPath();
    ctx.moveTo(points[from].x, points[from].y);
    for (let i = from + 1; i <= to; i++) ctx.lineTo(points[i].x, points[i].y);
    ctx.stroke();
  }

  function arrow(ctx, p, next, size, color) {
    const angle = Math.atan2(next.y - p.y, next.x - p.x);
    ctx.save();
    ctx.translate(p.x, p.y);
    ctx.rotate(angle);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.25;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(-size, -size * 0.47);
    ctx.lineTo(0, 0);
    ctx.lineTo(-size, size * 0.47);
    ctx.stroke();
    ctx.restore();
  }

  function label(ctx, text, point, placement, v, obstacles, color) {
    ctx.font = (v.w < 510 ? '11px ' : '13px ') + compactFont;
    const width = ctx.measureText(text).width + 4;
    const high = 19;
    const dist = v.w < 510 ? 8 : 10;
    const choices = [placement, [1, -1], [-1, -1], [1, 1], [-1, 1], [0, -1], [0, 1]];
    let best, min = Infinity;
    for (let i = 0; i < choices.length; i++) {
      const [dx, dy] = choices[i];
      const left = dx > 0 ? point.x + dist : dx < 0 ? point.x - dist - width : point.x - width / 2;
      const top = dy > 0 ? point.y + dist : point.y - dist - high;
      const rect = { x: left, y: top, w: width, h: high };
      let score = i;
      if (left < 8 || left + width > v.w - 8 || top < 8 || top + high > v.h - 8) score += 1000;
      for (const box of obstacles) {
        if (left < box.x + box.w && left + width > box.x && top < box.y + box.h && top + high > box.y) score += 350;
      }
      for (let k = 0; k < v.points.length; k += 3) {
        const q = v.points[k];
        if (q.x > left - 2 && q.x < left + width + 2 && q.y > top - 2 && q.y < top + high + 2) score += 8;
      }
      if (score < min) { min = score; best = rect; }
    }
    obstacles.push(best);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#141a1f';
    ctx.strokeText(text, best.x + 2, best.y + high / 2);
    ctx.fillStyle = color;
    ctx.fillText(text, best.x + 2, best.y + high / 2);
  }

  function chartKey(ctx, v) {
    const { w, h, scale, lean } = v;
    const margin = w < 510 ? 16 : 22;
    const maxLength = w < 510 ? 50 : 83;
    const lengthR = [2, 1, 0.5, 0.25].find(n => n * scale <= maxLength) || 0.25;
    const x = margin, y = h - margin + 1, bar = scale * lengthR;
    ctx.strokeStyle = '#8a989c';
    ctx.lineWidth = 1;
    line(ctx, x, y, x + bar, y);
    line(ctx, x, y - 3, x, y + 2);
    line(ctx, x + bar, y - 3, x + bar, y + 2);
    ctx.font = (w < 510 ? '10px ' : '12px ') + mono;
    ctx.fillStyle = '#b5c0bd';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'bottom';
    ctx.fillText(lengthR + ' R / ' + (Math.round(lengthR * window.Flyby.radiusKm)).toLocaleString('en-US') + ' km', x, y - 5);
    const ox = w - margin - 28, oy = h - margin - 14;
    for (const [axis, name] of [[lean(1, 0), '+x'], [lean(0, 1), '+y']]) {
      const end = { x: ox + axis.x * 15, y: oy + axis.y * 15 };
      line(ctx, ox, oy, end.x, end.y);
      arrow(ctx, end, { x: end.x + axis.x, y: end.y + axis.y }, 3.1, '#8e9c9f');
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(name, ox + axis.x * 24, oy + axis.y * 24);
    }
    return [{ x: margin - 2, y: y - 23, w: 142, h: 30 }, { x: ox - 31, y: oy - 28, w: 67, h: 54 }];
  }

  function prepare(cache, w, h, dpr, options) {
    const { route, mission, missionIndex = 0 } = options;
    const v = viewport(w, h, options);
    let closest = route.samples.length - 1;
    if (!route.collision) {
      closest = route.samples.reduce((index, s, i, samples) =>
        Math.abs(s.t) < Math.abs(samples[index].t) ? i : index, 0);
    }
    const periSample = route.samples[closest];
    const center = v.project(v.inertial ? periSample.px : 0, v.inertial ? periSample.py : 0);
    const base = sheet(w, h, dpr), ctx = base.ctx;
    ctx.drawImage(cache.sky, 0, 0, w, h);
    surveyGrid(ctx, v, v.project(0, 0));
    ctx.strokeStyle = 'rgba(176,177,157,.23)';
    ctx.lineWidth = 0.7;
    ctx.setLineDash([2, 5]);
    circle(ctx, center.x, center.y, 2 * v.scale);
    ctx.stroke();
    ctx.setLineDash([]);
    entryGuide(ctx, v, route, mission);
    if (!v.inertial) drawPlanet(ctx, center, v.scale, missionIndex);
    else {
      ctx.strokeStyle = 'rgba(205,181,149,.35)';
      ctx.setLineDash([3, 5]);
      circle(ctx, center.x, center.y, v.scale);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    const foreground = sheet(w, h, dpr), fg = foreground.ctx;
    const list = v.points, last = list.length - 1;
    const peri = list[closest];
    if (!route.collision) {
      const dx = peri.x - center.x, dy = peri.y - center.y;
      const distance = Math.hypot(dx, dy);
      fg.strokeStyle = 'rgba(236,192,134,.56)';
      fg.lineWidth = 0.85;
      fg.setLineDash([2, 5]);
      line(fg, center.x + dx * v.scale / distance, center.y + dy * v.scale / distance, peri.x, peri.y);
      fg.setLineDash([]);
    }
    fg.lineCap = 'round';
    fg.lineJoin = 'round';
    fg.strokeStyle = 'rgba(181,233,108,.08)';
    fg.lineWidth = 5;
    path(fg, list, 0, last);
    fg.strokeStyle = lime;
    fg.lineWidth = w < 510 ? 1.45 : 1.75;
    path(fg, list, 0, last);
    for (const fraction of [0.21, 0.77]) {
      const i = Math.min(last - 1, Math.round(last * fraction));
      arrow(fg, list[i], list[i + 1], w < 510 ? 5 : 6.2, lime);
    }
    const start = list[0], end = list[last];
    fg.strokeStyle = lime;
    fg.fillStyle = '#171e20';
    fg.lineWidth = 1.25;
    circle(fg, start.x, start.y, 3.15);
    fg.fill();
    fg.stroke();
    if (!route.collision) {
      circle(fg, end.x, end.y, 3.4);
      fg.fillStyle = lime;
      fg.fill();
      circle(fg, peri.x, peri.y, 3.8);
      fg.fillStyle = gold;
      fg.fill();
      fg.strokeStyle = page;
      fg.stroke();
    } else {
      fg.strokeStyle = '#ffa87c';
      fg.lineWidth = 1.7;
      line(fg, end.x - 4, end.y - 4, end.x + 4, end.y + 4);
      line(fg, end.x + 4, end.y - 4, end.x - 4, end.y + 4);
    }
    const obstacles = chartKey(fg, v);
    obstacles.push({ x: center.x - v.scale, y: center.y - v.scale,
      w: 2 * v.scale, h: 2 * v.scale });
    if (!route.collision) label(fg, '近心点  ' + route.periapsisR.toFixed(2) + ' R',
      peri, [1, -1], v, obstacles, gold);
    label(fg, '入境', start, [1, 1], v, obstacles, silver);
    label(fg, route.collision ? '接触表面' : '出境', end, [-1, -1], v, obstacles, route.collision ? '#ffb792' : silver);
    return { v, back: base.canvas, track: foreground.canvas, closest, center };
  }

  function draw(canvas, options) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!(w > 0 && h > 0) || !options.route?.samples?.length) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    let cache = charts.get(canvas);
    if (!cache || cache.w !== w || cache.h !== h || cache.dpr !== dpr) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      cache = { w, h, dpr, sky: nightSky(w, h, dpr) };
      charts.set(canvas, cache);
    }
    if (cache.route !== options.route || cache.mission !== options.mission || cache.frame !== options.frame ||
        cache.missionIndex !== options.missionIndex) {
      cache.chart = prepare(cache, w, h, dpr, options);
      Object.assign(cache, { route: options.route, mission: options.mission, frame: options.frame,
        missionIndex: options.missionIndex });
    }
    const { v, back, track, closest } = cache.chart;
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.drawImage(back, 0, 0, w, h);

    const samples = options.route.samples, last = samples.length - 1;
    const phase = options.hasFlown ? Math.min(1, Math.max(0, options.progress || 0)) * last : closest;
    const i = Math.floor(phase), j = Math.min(i + 1, last), mix = phase - i;
    const lerp = (a, b) => a + (b - a) * mix;
    if (v.inertial) {
      const planet = v.project(lerp(samples[i].px, samples[j].px), lerp(samples[i].py, samples[j].py));
      drawPlanet(ctx, planet, v.scale, options.missionIndex || 0);
    }
    ctx.drawImage(track, 0, 0, w, h);
    if (options.hasFlown) {
      const p = { x: lerp(v.points[i].x, v.points[j].x), y: lerp(v.points[i].y, v.points[j].y) };
      const tail = Math.max(0, i - Math.max(2, Math.round(last * 0.08)));
      ctx.strokeStyle = '#f3ffce';
      ctx.lineWidth = 2.3;
      path(ctx, v.points, tail, i);
      line(ctx, v.points[i].x, v.points[i].y, p.x, p.y);
      ctx.strokeStyle = 'rgba(225,249,159,.62)';
      ctx.lineWidth = 1;
      circle(ctx, p.x, p.y, 6.3);
      ctx.stroke();
      circle(ctx, p.x, p.y, 2.7);
      ctx.fillStyle = '#f4ffce';
      ctx.fill();
    }
  }

  window.FlightChart = { draw };
})();
