(() => {
  "use strict";

  const gold = "#ffc681";
  const mint = "#93e5cb";
  const mono = "ui-monospace, SFMono-Regular, Consolas, monospace";

  // Keep both extrema of each physical-pixel column in their original time order.
  function waveform(ctx, signal, xAt, center, scale, samplesPerPixel, color) {
    let active = false;
    ctx.beginPath();
    for (let i = 0; i < signal.length;) {
      const column = Math.floor(i / samplesPerPixel);
      const end = Math.min(signal.length, Math.max(i + 1, Math.ceil((column + 1) * samplesPerPixel)));
      let low = i;
      let high = i;
      for (let j = i + 1; j < end; j++) {
        if (signal[j] < signal[low]) low = j;
        if (signal[j] > signal[high]) high = j;
      }
      if (signal[low] || signal[high]) {
        if (!active) ctx.moveTo(xAt(Math.max(0, i - 1)), center);
        const first = Math.min(low, high);
        const last = Math.max(low, high);
        ctx.lineTo(xAt(first), center - signal[first] * scale);
        if (last !== first) ctx.lineTo(xAt(last), center - signal[last] * scale);
        active = true;
      } else if (active) {
        ctx.lineTo(xAt(i), center);
        active = false;
      }
      i = end;
    }
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.strokeStyle = color;
    ctx.globalAlpha = 0.13;
    ctx.lineWidth = 4;
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.lineWidth = 1.55;
    ctx.stroke();
  }

  function draw(canvas, origin, comparison, options = {}) {
    const { width, height } = canvas.getBoundingClientRect();
    if (!width || !height) return;
    const dpr = globalThis.devicePixelRatio || 1;
    const w = Math.round(width * dpr);
    const h = Math.round(height * dpr);
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(w / width, 0, 0, h / height, 0, 0);

    const upper = options.originSignal ?? Survey.trace(origin);
    const lower = options.comparisonSignal ?? (comparison?.length ? Survey.trace(comparison) : []);
    const rate = Survey.rate;
    const selected = options.selected === undefined ? 0 : options.selected;
    // A common 52 ms window includes every survey and stays fixed as the probe moves.
    const windowSamples = Math.max(Math.ceil(0.052 * rate), upper.length, lower.length);
    const left = width < 420 ? 18 : 26;
    const right = width - left;
    const plotWidth = right - left;
    const xAt = sample => left + sample / windowSamples * plotWidth;
    const axis = height - 22;
    const split = axis / 2;
    const upperCenter = split * 0.69;
    const lowerCenter = split * 1.59;
    const amplitude = split * 0.265;
    let peak = 0;
    for (const signal of [upper, lower]) {
      for (const value of signal) peak = Math.max(peak, Math.abs(value));
    }
    const scale = amplitude / (peak || 1);
    const background = ctx.createLinearGradient(0, 0, 0, height);
    background.addColorStop(0, "#162f31");
    background.addColorStop(1, "#102729");
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, width, height);
    ctx.lineCap = "butt";
    ctx.setLineDash([]);
    function line(x1, y1, x2, y2, stroke, weight = 1) {
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.strokeStyle = stroke;
      ctx.lineWidth = weight;
      ctx.stroke();
    }

    const tickMs = plotWidth < 475 ? 10 : 5;
    const windowMs = windowSamples * 1000 / rate;
    ctx.font = "11px " + mono;
    ctx.textBaseline = "top";
    ctx.textAlign = "center";
    for (let ms = 0; ms <= windowMs; ms++) {
      const x = xAt(ms * rate / 1000);
      const major = ms % tickMs === 0;
      const stroke = major ? "#395052" : ms % 5 === 0 ? "#304749" : "#223b3d";
      line(x, 0, x, axis, stroke, major ? 1 : 0.65);
      line(x, axis, x, axis + (major ? 4 : 2), major ? "#708580" : "#425a59");
      if (major) {
        ctx.fillStyle = "#adc2b9";
        ctx.fillText(ms === 0 ? "0 ms" : String(ms), x, axis + 7);
      }
    }
    for (const center of [upperCenter, lowerCenter]) {
      for (const offset of [-1, -0.5, 0.5, 1]) {
        const y = center + amplitude * offset;
        line(left, y, right, y, "#2a4243", 0.7);
        line(left - 3, y, left + 1, y, "#48615f");
      }
      line(left - 3, center, right, center, "#55706c");
    }
    line(left, axis, right, axis, "#657b75");
    line(0, split, width, split, "#455c59");

    // A guide is justified by equal observed times alone, independently of any wall assignment.
    ctx.setLineDash([3, 4]);
    for (const pulse of origin) {
      if (comparison?.some(moved => Math.abs(moved.sample - pulse.sample) <= 1)) {
        const x = xAt(pulse.sample);
        line(x, upperCenter, x, lowerCenter, "rgba(166, 219, 193, 0.49)");
      }
    }
    ctx.setLineDash([]);

    const labelY = Math.max(29, split * 0.245);
    const labels = origin.map(pulse => xAt(pulse.sample));
    const gap = 30;
    // Shift crowded tags while leaving their leaders anchored to the measured onsets.
    for (let i = 0; i < labels.length; i++) {
      labels[i] = Math.max(labels[i], i ? labels[i - 1] + gap : left + 12);
    }
    for (let i = labels.length - 1; i >= 0; i--) {
      labels[i] = Math.min(labels[i], i + 1 < labels.length ? labels[i + 1] - gap : right - 12);
    }
    for (let i = 0; i < origin.length; i++) {
      const pulse = origin[i];
      const x = xAt(pulse.sample);
      const isSelected = i === selected;
      let crest = 0;
      const end = origin[i + 1]?.sample ?? upper.length;
      for (let j = pulse.sample; j < end; j++) crest = Math.max(crest, upper[j]);
      const tipY = upperCenter - crest * scale - 3;
      ctx.setLineDash(isSelected ? [] : [2, 3]);
      const color = isSelected ? "#d8a96e" : "#8c856b";
      line(labels[i], labelY + 9, x, labelY + 15, color);
      line(x, labelY + 15, x, Math.max(labelY + 15, tipY), color);
      ctx.setLineDash([]);
      if (isSelected) {
        const cursorEnd = split - 4;
        ctx.fillStyle = "rgba(255, 198, 129, 0.075)";
        ctx.fillRect(x - 2, labelY + 11, 4, cursorEnd - labelY - 11);
        line(x, upperCenter + 2, x, cursorEnd, "rgba(255, 198, 129, 0.5)");
        ctx.fillStyle = gold;
        ctx.fillRect(labels[i] - 14, labelY - 8, 28, 17);
      }
      ctx.font = "bold 11px " + mono;
      ctx.fillStyle = isSelected ? "#21312c" : gold;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("P" + (i + 1), labels[i], labelY + 0.5);
    }

    const samplesPerPixel = windowSamples / (plotWidth * w / width);
    waveform(ctx, upper, xAt, upperCenter, scale, samplesPerPixel, gold);
    waveform(ctx, lower, xAt, lowerCenter, scale, samplesPerPixel, mint);

    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.font = '600 12px system-ui, sans-serif';
    function laneLabel(text, y, color) {
      ctx.fillStyle = color;
      ctx.fillRect(left, y - 4, 3, 8);
      ctx.fillText(text, left + 9, y);
    }
    laneLabel("原点记录", 13, gold);
    laneLabel(options.station === "north" ? "北移 1 m" : "东移 1 m", split + 14, mint);
    if (origin[selected]) {
      ctx.font = "11px " + mono;
      ctx.textAlign = "right";
      ctx.fillStyle = gold;
      const time = (origin[selected].sample * 1000 / rate).toFixed(2);
      ctx.fillText("P" + (selected + 1) + "  " + time + " ms", right, 13);
    }
  }

  globalThis.SurveyTraces = { draw };
})();
