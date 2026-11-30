(function () {
  'use strict';

  const charcoal = '#141d1c';
  const gridInk = '#34423d';
  const labelInk = '#9da99a';
  const amber = '#e7b36b';
  const buffers = new WeakMap();

  // Use the same transfer function for every specimen and every exposure.
  // Negative filter lobes are cool, zero is charcoal, and densities above one
  // have a short ivory shoulder before saturation.
  const density = palette([
    [-0.40, 58, 75, 72], [-0.06, 35, 49, 46], [0, 20, 29, 28],
    [0.035, 40, 46, 36], [0.12, 87, 78, 49], [0.30, 158, 125, 73],
    [0.55, 210, 167, 99], [0.78, 240, 204, 143], [1, 251, 231, 190],
    [1.40, 255, 249, 224]
  ]);
  // A projection value divided by the model width is in density units.
  const integral = palette([
    [0, 40, 48, 41], [0.025, 61, 63, 45], [0.09, 107, 88, 54],
    [0.20, 157, 116, 65], [0.36, 213, 163, 93], [0.55, 248, 214, 151],
    [1, 255, 244, 210]
  ]);

  function palette(stops) {
    const steps = 1024;
    const low = stops[0][0];
    const scale = steps / (stops[stops.length - 1][0] - low);
    const colors = new Uint8ClampedArray((steps + 1) * 4);
    let segment = 0;
    for (let i = 0; i <= steps; i++) {
      const value = low + i / scale;
      while (segment < stops.length - 2 && value > stops[segment + 1][0]) segment++;
      const a = stops[segment], b = stops[segment + 1];
      const t = (value - a[0]) / (b[0] - a[0]);
      for (let c = 0; c < 3; c++) colors[i * 4 + c] = a[c + 1] + (b[c + 1] - a[c + 1]) * t;
      colors[i * 4 + 3] = 255;
    }
    return { colors, low, scale, steps };
  }

  function colorAt(map, value) {
    return Math.max(0, Math.min(map.steps, Math.round(((Number.isFinite(value) ? value : 0) - map.low) * map.scale))) * 4;
  }

  function prepare(canvas) {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (w < 2 || h < 2) return null;
    const dpr = Math.min(globalThis.devicePixelRatio || 1, 2);
    const width = Math.round(w * dpr), height = Math.round(h * dpr);
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    const ctx = canvas.getContext('2d');
    ctx.setTransform(width / w, 0, 0, height / h, 0, 0);
    ctx.fillStyle = charcoal;
    ctx.fillRect(0, 0, w, h);
    ctx.lineWidth = 1;
    ctx.font = '9px ui-monospace, monospace';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    return { ctx, w, h, dpr };
  }

  function buffer(canvas, width, height) {
    let b = buffers.get(canvas);
    if (!b || b.surface.width !== width || b.surface.height !== height) {
      const surface = canvas.ownerDocument.createElement('canvas');
      surface.width = width;
      surface.height = height;
      const ctx = surface.getContext('2d');
      b = { surface, ctx, image: ctx.createImageData(width, height) };
      buffers.set(canvas, b);
    }
    return b;
  }

  function stroke(ctx, x1, y1, x2, y2) {
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
  }

  function scope(canvas, pixels, n, angle, mode) {
    const view = prepare(canvas);
    if (!view) return;
    const { ctx, w, h } = view;
    const pad = Math.max(4, Math.min(21, Math.round(Math.min(w, h) * 0.055)));
    const size = Math.max(1, Math.min(w, h) - pad * 2);
    const left = (w - size) / 2, top = (h - size) / 2;
    if (n > 0 && pixels && pixels.length === n * n) {
      const b = buffer(canvas, n, n);
      const rgba = b.image.data;
      for (let i = 0; i < pixels.length; i++) {
        const c = colorAt(density, pixels[i]), p = i * 4;
        rgba[p] = density.colors[c];
        rgba[p + 1] = density.colors[c + 1];
        rgba[p + 2] = density.colors[c + 2];
        rgba[p + 3] = 255;
      }
      b.ctx.putImageData(b.image, 0, 0);
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(b.surface, left, top, size, size);
    }

    ctx.strokeStyle = gridInk;
    ctx.strokeRect(left - 0.5, top - 0.5, size + 1, size + 1);
    ctx.beginPath();
    for (let i = 1; i < 16; i++) {
      const pos = i * size / 16;
      const len = i % 4 === 0 ? 5 : 2;
      stroke(ctx, left + pos, top - 1, left + pos, top - len - 1);
      stroke(ctx, left + pos, top + size + 1, left + pos, top + size + len + 1);
      stroke(ctx, left - 1, top + pos, left - len - 1, top + pos);
      stroke(ctx, left + size + 1, top + pos, left + size + len + 1, top + pos);
    }
    ctx.stroke();

    ctx.strokeStyle = mode === 'model' ? '#c4c6ae' : '#8f9a85';
    ctx.beginPath();
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) {
        const x = w / 2 + sx * (size / 2 + 2), y = h / 2 + sy * (size / 2 + 2);
        ctx.moveTo(x - sx * 8, y);
        ctx.lineTo(x, y);
        ctx.lineTo(x, y - sy * 8);
      }
    }
    ctx.stroke();

    if (Number.isFinite(angle)) {
      const rad = angle * Math.PI / 180;
      const dx = Math.cos(rad), dy = Math.sin(rad);
      const r = (size / 2 + 3) / Math.max(Math.abs(dx), Math.abs(dy));
      const x = w / 2 + r * dx, y = h / 2 + r * dy;
      ctx.strokeStyle = amber;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      stroke(ctx, x, y, x + dx * 8, y + dy * 8);
      ctx.stroke();
    }
  }

  // The projector reserves two guard bins and rounds up to an odd detector size.
  function modelWidth(bins) {
    return Math.max(1, Math.round((bins - 3) / Math.SQRT2));
  }

  function sinogram(canvas, byAngle, activeAngle) {
    const view = prepare(canvas);
    if (!view) return;
    const { ctx, w, h, dpr } = view;
    const left = 33, top = 6, width = w - left - 10, height = h - top * 2;
    if (width < 1 || height < 1) return;
    const rows = Math.max(1, Math.round(height * dpr));
    const first = byAngle && byAngle.values().next().value;
    if (first && first.length) {
      const bins = first.length, n = modelWidth(bins);
      const b = buffer(canvas, bins, rows);
      const rgba = b.image.data;
      // Missing angles are transparent, revealing the charcoal field. Rasterize
      // collected angles individually so even a single exposure survives downsampling.
      rgba.fill(0);
      for (const [degrees, projection] of byAngle) {
        if (degrees < 0 || degrees >= 180 || !projection || projection.length !== bins) continue;
        const y = Math.min(rows - 1, Math.floor(degrees / 180 * rows));
        const end = Math.min(rows, Math.max(y + 1, Math.floor((degrees + 2) / 180 * rows)));
        for (let x = 0; x < bins; x++) {
          const c = colorAt(integral, projection[x] / n), p = (y * bins + x) * 4;
          rgba[p] = integral.colors[c];
          rgba[p + 1] = integral.colors[c + 1];
          rgba[p + 2] = integral.colors[c + 2];
          rgba[p + 3] = 255;
        }
        for (let row = y + 1; row < end; row++) {
          rgba.copyWithin(row * bins * 4, y * bins * 4, (y + 1) * bins * 4);
        }
      }
      b.ctx.putImageData(b.image, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(b.surface, left, top, width, height);
    }
    ctx.strokeStyle = gridInk;
    ctx.strokeRect(left - 0.5, top - 0.5, width + 1, height + 1);
    ctx.fillStyle = labelInk;
    ctx.fillText('0°', 4, top + 5);
    ctx.fillText('178°', 4, top + height - 4);
    if (Number.isFinite(activeAngle) && activeAngle >= 0 && activeAngle < 180) {
      const y = top + (activeAngle + 1) * height / 180;
      ctx.fillStyle = amber;
      ctx.beginPath();
      ctx.moveTo(left - 1, y);
      ctx.lineTo(left - 6, y - 2.5);
      ctx.lineTo(left - 6, y + 2.5);
      ctx.fill();
      ctx.fillRect(left + width + 2, y - 0.5, 4, 1);
    }
  }

  function profile(canvas, projection) {
    const view = prepare(canvas);
    if (!view) return;
    const { ctx, w, h } = view;
    const left = 33, right = w - 10, top = 9, bottom = h - 10;
    const width = right - left, height = bottom - top;
    if (width < 1 || height < 1) return;
    const bins = projection ? projection.length : 0;
    let peak = 0;
    for (let i = 0; i < bins; i++) {
      if (Number.isFinite(projection[i])) peak = Math.max(peak, projection[i]);
    }
    const n = bins ? modelWidth(bins) : 192;
    const step = Math.max(1, Math.round(n / 16));
    const ceiling = Math.max(10, Math.ceil(peak / step)) * step;
    ctx.strokeStyle = gridInk;
    ctx.beginPath();
    for (let i = 0; i <= 4; i++) {
      const x = left + width * i / 4;
      stroke(ctx, x, top, x, bottom + 2);
    }
    for (let i = 0; i <= 2; i++) {
      const y = top + height * i / 2;
      stroke(ctx, left - 2, y, right, y);
    }
    ctx.stroke();
    ctx.fillStyle = labelInk;
    ctx.fillText(String(ceiling), 4, top + 1);
    ctx.fillText('0', 4, bottom - 1);
    if (bins < 2) return;
    const path = new Path2D();
    for (let i = 0; i < bins; i++) {
      const x = left + i * width / (bins - 1);
      const value = Number.isFinite(projection[i]) ? Math.max(0, projection[i]) : 0;
      const y = bottom - height * value / ceiling;
      if (i === 0) path.moveTo(x, y);
      else path.lineTo(x, y);
    }
    const area = new Path2D(path);
    area.lineTo(right, bottom);
    area.lineTo(left, bottom);
    area.closePath();
    ctx.fillStyle = 'rgba(222, 173, 103, 0.09)';
    ctx.fill(area);
    ctx.strokeStyle = amber;
    ctx.lineWidth = 1.4;
    ctx.lineJoin = 'round';
    ctx.stroke(path);
  }

  globalThis.ScopeRender = { scope, sinogram, profile };
})();
