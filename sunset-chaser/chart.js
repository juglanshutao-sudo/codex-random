(() => {
  'use strict';

  const profiles = new WeakMap();
  const colors = {
    paper: '#fbf7ee', grid: '#ded9cb', ink: '#625f52', horizon: '#938d78',
    ground: '#677c6e', plane: '#bc512f', fill: 'rgba(208, 104, 62, 0.09)',
  };

  function sampleProfile(canvas, config, duration) {
    const key = [config.lat, config.lon, Number(config.startMs), config.speed, config.direction, duration].join('|');
    const cached = profiles.get(canvas);
    if (cached && cached.key === key) return cached;

    const samples = [];
    const segments = Math.max(1, Math.min(360, Math.ceil(duration)));
    let low = 0;
    let high = 0;
    for (let i = 0; i <= segments; i++) {
      const minute = duration * i / segments;
      const { elevation, groundElevation } = globalThis.Solar.at(config, minute);
      samples.push({ minute, elevation, groundElevation });
      low = Math.min(low, elevation, groundElevation);
      high = Math.max(high, elevation, groundElevation);
    }
    const profile = { key, samples, low, high };
    profiles.set(canvas, profile);
    return profile;
  }

  function elevationAxis(low, high, height) {
    const intervals = height >= 145 ? 4 : 3;
    const minStep = Math.max(5, (high - low) / intervals);
    const step = [5, 10, 15, 20, 30, 45, 60, 90].find(value => value >= minStep) || 90;
    let min = Math.floor(low / step) * step;
    let max = Math.ceil(high / step) * step;
    if (min === max) { min -= step; max += step; }
    return { min, max, step };
  }

  function elapsedLabel(minutes) {
    if (minutes % 60 === 0) return `${minutes / 60}h`;
    if (minutes < 60) return `${minutes}m`;
    return `${Math.floor(minutes / 60)}h${String(minutes % 60).padStart(2, '0')}`;
  }

  function describeElevation(value) {
    return Math.abs(value) < 0.05 ? 'on the horizon' : `${Math.abs(value).toFixed(1)} degrees ${value > 0 ? 'above' : 'below'} the horizon`;
  }

  function draw(canvas, { config, minute }) {
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    const duration = Number(config.duration);
    if (!ctx || rect.width < 60 || rect.height < 40 || !(duration > 0)) return;

    const width = rect.width;
    const height = rect.height;
    const scale = Math.min(globalThis.devicePixelRatio || 1, 3);
    const backingWidth = Math.round(width * scale);
    const backingHeight = Math.round(height * scale);
    if (canvas.width !== backingWidth) canvas.width = backingWidth;
    if (canvas.height !== backingHeight) canvas.height = backingHeight;
    ctx.setTransform(backingWidth / width, 0, 0, backingHeight / height, 0, 0);
    ctx.fillStyle = colors.paper;
    ctx.fillRect(0, 0, width, height);

    const { samples, low, high } = sampleProfile(canvas, config, duration);
    const axis = elevationAxis(low, high, height);
    const left = 34, right = width - 16, top = 9, bottom = height - 23;
    const x = t => left + (right - left) * t / duration;
    const y = angle => bottom - (bottom - top) * (angle - axis.min) / (axis.max - axis.min);
    const line = (x1, y1, x2, y2) => {
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    };
    const trace = field => {
      ctx.beginPath();
      ctx.moveTo(left, y(samples[0][field]));
      for (let i = 1; i < samples.length; i++) ctx.lineTo(x(samples[i].minute), y(samples[i][field]));
    };

    trace('elevation');
    ctx.lineTo(right, y(0)); ctx.lineTo(left, y(0)); ctx.closePath();
    ctx.fillStyle = colors.fill; ctx.fill();

    ctx.font = '10px ui-monospace, "SFMono-Regular", Consolas, monospace';
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    for (let angle = axis.min; angle <= axis.max; angle += axis.step) {
      const py = y(angle);
      ctx.lineWidth = angle === 0 ? 1.3 : 0.8;
      ctx.strokeStyle = angle === 0 ? colors.horizon : colors.grid;
      line(left, py, right, py);
      ctx.fillStyle = colors.ink;
      ctx.fillText(`${angle < 0 ? '−' + Math.abs(angle) : angle}°`, left - 7, py);
    }

    const minTimeStep = duration / Math.max(2, Math.min(8, Math.floor((right - left) / 50)));
    const timeStep = [1, 5, 10, 15, 30, 60, 120, 180, 240, 360, 480, 720, 1440].find(v => v >= minTimeStep) || Math.ceil(minTimeStep / 1440) * 1440;
    ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    for (let tick = 0; tick <= duration; tick += timeStep) {
      const px = x(tick);
      ctx.strokeStyle = colors.grid; ctx.lineWidth = 1;
      line(px, bottom, px, bottom + 3);
      ctx.fillText(elapsedLabel(tick), px, bottom + 8);
    }

    ctx.strokeStyle = colors.ground; ctx.lineWidth = 1.8; ctx.setLineDash([4, 4]);
    trace('groundElevation'); ctx.stroke(); ctx.setLineDash([]);
    ctx.strokeStyle = colors.plane; ctx.lineWidth = 2.3;
    trace('elevation'); ctx.stroke();

    const current = Math.max(0, Math.min(duration, Number(minute) || 0));
    const { elevation, groundElevation } = globalThis.Solar.at(config, current);
    const px = x(current);
    ctx.strokeStyle = 'rgba(162, 74, 46, 0.55)'; ctx.lineWidth = 1; ctx.setLineDash([2, 3]);
    line(px, top, px, bottom); ctx.setLineDash([]);
    ctx.beginPath(); ctx.arc(px, y(elevation), 3.7, 0, 2 * Math.PI);
    ctx.fillStyle = colors.plane; ctx.fill();
    ctx.strokeStyle = colors.paper; ctx.lineWidth = 1.5; ctx.stroke();

    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', `Solar elevation over ${Math.round(duration)} minutes. After ${Math.round(current)} minutes, the Sun is ${describeElevation(elevation)} at the aircraft and ${describeElevation(groundElevation)} at the departure point.`);
  }

  globalThis.SunChart = { draw };
})();
