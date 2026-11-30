/* Re-fold the measured Kepler cadences in the browser. No network or chart library. */
(function () {
  'use strict';

  const BIN_COUNT = 49;
  const MINUTES_PER_DAY = 1440;
  const countFormat = new Intl.NumberFormat('zh-CN');
  const numberFont = 'ui-monospace, SFMono-Regular, Consolas, monospace';
  const labelFont = 'system-ui, "Noto Sans CJK SC", sans-serif';

  function phaseDays(time, epoch, period) {
    const elapsed = time - epoch;
    return elapsed - Math.round(elapsed / period) * period;
  }

  function signedNumber(value, digits, positiveSign) {
    const rounded = Number(value.toFixed(digits));
    const sign = rounded < 0 ? '−' : (rounded > 0 && positiveSign ? '+' : '');
    return sign + Math.abs(rounded).toFixed(digits);
  }

  function labelPlanet(signal, i) {
    const match = String(signal.planet || '').trim().match(/(?:^|[\s-])([b-z])$/i);
    return match ? match[1].toLowerCase() : String.fromCharCode(98 + i);
  }

  function prepareSignal(selected, signals, curve, middleDay) {
    const otherSignals = signals.filter(signal => signal !== selected).map(signal => ({
      epoch: signal.epochBkjd,
      period: signal.periodDays,
      // Allow for finite exposures, timing variations and search-duration uncertainty.
      halfWidth: Math.max(signal.maskHalfWidthDays || 0, signal.durationHours * 0.85 / 24 + 0.015)
    }));
    const times = [];
    const fluxes = [];
    for (const [time, flux] of curve) {
      if (!Number.isFinite(time) || !Number.isFinite(flux)) continue;
      if (otherSignals.some(s => Math.abs(phaseDays(time, s.epoch, s.period)) <= s.halfWidth)) continue;
      times.push(time);
      fluxes.push(flux);
    }
    const period = selected.periodDays;
    const epoch = selected.epochBkjd + Math.round((middleDay - selected.epochBkjd) / period) * period;
    return {
      times, fluxes, period, epoch,
      duration: selected.durationHours,
      halfRange: Math.max(4, 2 * Math.ceil(selected.durationHours))
    };
  }

  function fold(series, minutes) {
    const bins = Array.from({length: BIN_COUNT}, () => ({n: 0, sum: 0, sumSquares: 0}));
    const period = series.period + minutes / MINUTES_PER_DAY;
    const width = 2 * series.halfRange / BIN_COUNT;
    let outsideSum = 0, outsideCount = 0, centerSum = 0, centerCount = 0, count = 0;
    for (let i = 0; i < series.times.length; i++) {
      const hours = 24 * phaseDays(series.times[i], series.epoch, period);
      const distance = Math.abs(hours);
      if (distance > series.halfRange) continue;
      const index = Math.min(BIN_COUNT - 1, Math.floor((hours + series.halfRange) / width));
      const flux = series.fluxes[i];
      const bin = bins[index];
      bin.n++;
      bin.sum += flux;
      bin.sumSquares += flux * flux;
      count++;
      if (distance >= series.duration) {
        outsideSum += flux;
        outsideCount++;
      } else if (distance <= series.duration / 4) {
        centerSum += flux;
        centerCount++;
      }
    }
    for (const [i, bin] of bins.entries()) {
      bin.hours = (i + 0.5) * width - series.halfRange;
      bin.mean = bin.n ? bin.sum / bin.n : NaN;
      const varianceSum = Math.max(0, bin.sumSquares - bin.sum * bin.mean);
      bin.se = bin.n > 1 ? Math.sqrt(varianceSum / (bin.n * (bin.n - 1))) : 0;
    }
    const depth = outsideCount && centerCount ? outsideSum / outsideCount - centerSum / centerCount : NaN;
    return {bins, period, count, depth};
  }

  function niceStep(rough) {
    const power = 10 ** Math.floor(Math.log10(rough));
    const unit = [1, 2, 2.5, 5, 10].reduce((nearest, n) =>
      Math.abs(n - rough / power) < Math.abs(nearest - rough / power) ? n : nearest);
    return unit * power;
  }

  function fluxScale(reference, measuredDepth) {
    let low = -Math.abs(measuredDepth || 0), high = 0;
    for (const bin of reference.bins) {
      if (bin.n) {
        low = Math.min(low, bin.mean - bin.se);
        high = Math.max(high, bin.mean + bin.se);
      }
    }
    const padding = Math.max(3, (high - low) * 0.13);
    const step = niceStep((high - low + 2 * padding) / 4.5);
    return {low: Math.floor((low - padding) / step) * step, high: Math.ceil((high + padding) / step) * step, step};
  }

  window.initPhaseLab = function initPhaseLab(data) {
    const el = id => document.getElementById(id);
    const canvas = el('phase-canvas');
    const controls = el('phase-planet');
    const slider = el('phase-offset');
    if (!canvas || !controls || !slider) return;
    const context = canvas.getContext('2d');
    if (!context) return;
    const signals = data.signals.slice().sort((a, b) => a.periodDays - b.periodDays);
    if (!signals.length || !data.lightCurve.length) return;
    const labels = signals.map(labelPlanet);
    let lowDay = Infinity, highDay = -Infinity;
    for (const [time] of data.lightCurve) {
      if (Number.isFinite(time)) { lowDay = Math.min(lowDay, time); highDay = Math.max(highDay, time); }
    }
    const middleDay = (lowDay + highDay) / 2;
    const cache = new Map();
    const buttons = [];
    const offsetValue = el('phase-offset-value'), periodValue = el('phase-period');
    const depthValue = el('phase-depth'), countValue = el('phase-count');
    let selectedIndex = Math.max(0, labels.indexOf('c'));
    let series, result, scale, plot, activeBin = -1, frame = 0;
    let recalculate = true;
    controls.replaceChildren();
    canvas.tabIndex = 0;

    function requestDraw(changed) {
      if (changed) recalculate = true;
      if (!frame) frame = requestAnimationFrame(draw);
    }

    function select(index) {
      selectedIndex = index;
      if (!cache.has(index)) {
        const selected = signals[index];
        const prepared = prepareSignal(selected, signals, data.lightCurve, middleDay);
        const reference = fold(prepared, 0);
        cache.set(index, {prepared, reference, scale: fluxScale(reference, selected.depthPpm)});
      }
      const current = cache.get(index);
      series = current.prepared;
      scale = current.scale;
      activeBin = -1;
      slider.value = '0';
      buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
      requestDraw(true);
    }

    labels.forEach((label, i) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.planet = label;
      button.textContent = 'Kepler-18 ' + label;
      button.addEventListener('click', () => select(i));
      controls.appendChild(button);
      buttons.push(button);
    });
    slider.addEventListener('input', () => { activeBin = -1; requestDraw(true); });
    const reset = el('phase-reset');
    if (reset) reset.addEventListener('click', () => { slider.value = '0'; activeBin = -1; requestDraw(true); });

    function refreshNumbers() {
      const minutes = Number(slider.value);
      result = minutes === 0 ? cache.get(selectedIndex).reference : fold(series, minutes);
      const offsetText = signedNumber(minutes, 1, true) + ' 分钟';
      const periodText = result.period.toFixed(6) + ' 天';
      const depthText = Number.isFinite(result.depth) ? signedNumber(result.depth, 0, false) + ' ppm' : '数据不足';
      if (offsetValue) offsetValue.textContent = offsetText;
      if (periodValue) periodValue.textContent = periodText;
      if (depthValue) depthValue.textContent = depthText;
      if (countValue) countValue.textContent = countFormat.format(result.count) + ' 个观测点';
      slider.setAttribute('aria-valuetext', offsetText);
      return `Kepler-18 ${labels[selectedIndex]}，试验周期 ${periodText}，中心缺光量 ${depthText}`;
    }

    const style = getComputedStyle(canvas);
    const color = (name, fallback) => style.getPropertyValue('--phase-' + name).trim() || fallback;
    const colors = {
      paper: color('paper', '#fcfaf5'), ink: color('ink', '#363832'), muted: color('muted', '#666963'),
      accent: color('accent', '#a44428'), grid: color('grid', '#dcd9cf'), whisker: color('whisker', '#b08b77')
    };
    let description = '';
    function line(x0, y0, x1, y1) {
      context.beginPath(); context.moveTo(x0, y0); context.lineTo(x1, y1); context.stroke();
    }

    function draw() {
      frame = 0;
      if (recalculate) { description = refreshNumbers(); recalculate = false; }
      const rect = canvas.getBoundingClientRect();
      const w = rect.width, h = rect.height;
      if (w < 10 || h < 10) return;
      const pixelRatio = Math.min(3, window.devicePixelRatio || 1);
      const pw = Math.round(w * pixelRatio), ph = Math.round(h * pixelRatio);
      if (canvas.width !== pw || canvas.height !== ph) { canvas.width = pw; canvas.height = ph; }
      context.setTransform(pw / w, 0, 0, ph / h, 0, 0);
      context.fillStyle = colors.paper;
      context.fillRect(0, 0, w, h);
      const small = w < 420;
      context.font = `${small ? 10 : 11}px ${numberFont}`;
      const tickWidth = Math.max(...[scale.low, scale.high].map(v => context.measureText(signedNumber(v, 0, false)).width));
      const left = Math.ceil(tickWidth) + (small ? 12 : 19), right = w - (small ? 13 : 20);
      const top = 29, bottom = h - 48;
      const x = hours => left + (hours / series.halfRange + 1) * (right - left) / 2;
      const y = flux => bottom - (flux - scale.low) * (bottom - top) / (scale.high - scale.low);
      plot = {left, right, top, bottom};
      context.lineWidth = 1;
      context.fillStyle = colors.muted;
      context.strokeStyle = colors.grid;
      context.textAlign = 'right';
      context.textBaseline = 'middle';
      for (let value = scale.low; value <= scale.high + scale.step * 0.001; value += scale.step) {
        const py = y(value);
        context.fillText(signedNumber(value, 0, false), left - 6, py);
        line(left, py, right, py);
      }
      const xStep = series.halfRange / 2;
      context.textAlign = 'center';
      context.textBaseline = 'top';
      for (let i = -2; i <= 2; i++) {
        const px = x(i * xStep);
        context.fillText(signedNumber(i * xStep, 0, true), px, bottom + 8);
        if (i !== 0) line(px, top, px, bottom);
      }
      context.strokeStyle = colors.muted;
      context.setLineDash([3, 5]);
      context.globalAlpha = 0.65;
      line(x(0), top, x(0), bottom);
      line(left, y(0), right, y(0));
      context.setLineDash([]);
      context.globalAlpha = 1;
      context.font = `${small ? 11 : 12}px ${labelFont}`;
      context.textAlign = 'left';
      context.fillText('相对亮度（ppm）', left, 5);
      context.textAlign = 'center';
      context.fillText('距凌星中心的时间（小时）', (left + right) / 2, bottom + 27);

      context.save();
      context.beginPath(); context.rect(left, top - 1, right - left, bottom - top + 2); context.clip();
      context.strokeStyle = colors.whisker;
      context.lineWidth = 1;
      context.beginPath();
      for (const bin of result.bins) {
        if (bin.n < 2) continue;
        const px = x(bin.hours);
        context.moveTo(px, y(bin.mean - bin.se)); context.lineTo(px, y(bin.mean + bin.se));
      }
      context.stroke();
      context.strokeStyle = colors.accent;
      context.lineWidth = small ? 1.5 : 1.8;
      context.lineJoin = 'round';
      let drawing = false;
      context.beginPath();
      for (const bin of result.bins) {
        if (!bin.n) { drawing = false; continue; }
        if (drawing) context.lineTo(x(bin.hours), y(bin.mean));
        else context.moveTo(x(bin.hours), y(bin.mean));
        drawing = true;
      }
      context.stroke();
      context.fillStyle = colors.accent;
      const radius = small ? 1.55 : 2.45;
      for (const bin of result.bins) {
        if (!bin.n) continue;
        const px = x(bin.hours), py = y(bin.mean);
        context.beginPath(); context.arc(px, py, radius, 0, Math.PI * 2); context.fill();
      }
      context.restore();
      let accessible = description + '。用左右方向键查看各箱均值。';
      if (activeBin >= 0) {
        const bin = result.bins[activeBin];
        const px = x(bin.hours), py = Math.min(bottom - 3, Math.max(top + 3, y(bin.mean)));
        const info = `${signedNumber(bin.hours, 1, true)} h  ·  ${bin.n ? signedNumber(bin.mean, 0, false) + ' ppm' : '无数据'}  ·  n=${bin.n}`;
        if (bin.n) {
          context.beginPath(); context.arc(px, py, 4.5, 0, Math.PI * 2);
          context.fillStyle = colors.paper; context.fill(); context.strokeStyle = colors.accent; context.stroke();
        }
        context.font = `11px ${numberFont}`;
        const tw = context.measureText(info).width + 14, th = 23;
        const tx = Math.max(2, Math.min(w - tw - 2, px - tw / 2));
        const ty = py < top + (bottom - top) / 2 ? bottom - th - 6 : top + 6;
        context.fillStyle = colors.ink; context.fillRect(tx, ty, tw, th);
        context.fillStyle = colors.paper; context.textAlign = 'center'; context.textBaseline = 'middle';
        context.fillText(info, tx + tw / 2, ty + th / 2);
        accessible += ` 当前箱中心 ${signedNumber(bin.hours, 1, false)} 小时，${bin.n} 个观测点`;
        if (bin.n) accessible += `，均值 ${signedNumber(bin.mean, 0, false)} ppm`;
      }
      canvas.setAttribute('aria-label', accessible);
    }

    function inspectPointer(event) {
      if (!plot) return;
      const rect = canvas.getBoundingClientRect();
      const px = event.clientX - rect.left, py = event.clientY - rect.top;
      const inside = px >= plot.left && px <= plot.right && py >= plot.top && py <= plot.bottom;
      const index = inside ? Math.min(BIN_COUNT - 1, Math.floor((px - plot.left) * BIN_COUNT / (plot.right - plot.left))) : -1;
      if (index !== activeBin) { activeBin = index; requestDraw(false); }
    }
    function clearInspection() { activeBin = -1; requestDraw(false); }
    canvas.addEventListener('pointermove', inspectPointer);
    canvas.addEventListener('pointerdown', inspectPointer);
    canvas.addEventListener('pointerleave', clearInspection);
    canvas.addEventListener('blur', clearInspection);
    canvas.addEventListener('keydown', event => {
      if (event.key === 'Escape') { clearInspection(); return; }
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      if (event.key === 'Home') activeBin = 0;
      else if (event.key === 'End') activeBin = BIN_COUNT - 1;
      else if (activeBin < 0) activeBin = (BIN_COUNT - 1) / 2;
      else activeBin = Math.max(0, Math.min(BIN_COUNT - 1, activeBin + (event.key === 'ArrowLeft' ? -1 : 1)));
      requestDraw(false);
    });
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(() => requestDraw(false)).observe(canvas);
    window.addEventListener('resize', () => requestDraw(false));
    select(selectedIndex);
  };
})();
