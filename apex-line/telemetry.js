(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./model.js'));
  else root.ApexTelemetry = factory(root.ApexModel);
})(globalThis, function (model) {
  'use strict';

  const ink = '#292e2c', muted = '#626760', orange = '#d95022', paper = '#f4f2e9';
  const mono = 'ui-monospace, monospace';
  const sans = 'system-ui, sans-serif';
  const count = model.center.length;
  const stations = model.center.map(p => p.station).concat(model.trackLength);
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const fmt = v => Number(v.toFixed(2));
  const gateId = index => 'T' + String(index + 1).padStart(2, '0');

  function nearestStation(distance) {
    let low = 0, high = count;
    while (high - low > 1) {
      const mid = Math.floor((low + high) / 2);
      if (stations[mid] <= distance) low = mid;
      else high = mid;
    }
    return distance - stations[low] < stations[high] - distance ? low : high;
  }

  function create(svg, options = {}) {
    let run, baseline, gateIndex, marker, gateDots, plot, activePointer;
    let cursorIndex = null;
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', '按中线距离比较试跑线和中线的速度，单位千米每小时。');
    svg.style.touchAction = 'pan-y';
    svg.style.userSelect = 'none';
    svg.style.webkitUserSelect = 'none';

    function speedPath(result) {
      return stations.map((station, index) => {
        const x = plot.x(station);
        const y = plot.y(result.speeds[index % count] * 3.6);
        return (index ? 'L' : 'M') + fmt(x) + ',' + fmt(y);
      }).join('');
    }

    function speedDots() {
      // The larger hollow reference marker surrounds the orange point when speeds match.
      return '<circle data-dot="baseline" r="4.8" fill="' + paper + '" stroke="' + ink + '" stroke-width="1.6"/>' +
        '<circle data-dot="current" r="2.8" fill="' + orange + '" stroke="' + paper + '" stroke-width="1"/>';
    }

    function positionDots(group, station) {
      group.setAttribute('transform', 'translate(' + fmt(plot.x(stations[station])) + ' 0)');
      const dots = group.querySelectorAll('circle');
      dots[0].setAttribute('cy', fmt(plot.y(baseline.speeds[station % count] * 3.6)));
      dots[1].setAttribute('cy', fmt(plot.y(run.speeds[station % count] * 3.6)));
    }

    function cursor(index) {
      cursorIndex = Number.isFinite(index) ? clamp(Math.round(index), 0, count) : null;
      if (!marker) return;
      if (gateDots) gateDots.setAttribute('visibility', cursorIndex === null ? 'visible' : 'hidden');
      marker.setAttribute('visibility', cursorIndex === null ? 'hidden' : 'visible');
      if (cursorIndex !== null) positionDots(marker, cursorIndex);
    }

    function draw() {
      if (!run || !baseline) return;
      const rect = svg.getBoundingClientRect();
      const width = Math.max(170, Math.round(rect.width || 640));
      const height = Math.max(95, Math.round(rect.height || 152));
      const left = 32, right = width - 4, top = 19, bottom = height - 25;
      const minSpeed = 3.6 * Math.min(...run.speeds, ...baseline.speeds);
      const maxSpeed = 3.6 * Math.max(...run.speeds, ...baseline.speeds);
      const tick = maxSpeed - minSpeed > 110 ? 40 : 20;
      const halfTick = tick / 2;
      const lo = Math.floor(minSpeed / halfTick) * halfTick;
      const hi = Math.max(lo + tick, Math.ceil(maxSpeed / halfTick) * halfTick);
      plot = {
        left, right, width,
        x: distance => left + (right - left) * distance / model.trackLength,
        y: speed => bottom - (bottom - top) * (speed - lo) / (hi - lo)
      };

      const grid = [], labels = [];
      if (lo % tick !== 0) grid.push('<path d="M' + left + ' ' + bottom + 'H' + right + '"/>');
      for (let speed = Math.ceil(lo / tick) * tick; speed <= hi; speed += tick) {
        const y = fmt(plot.y(speed));
        grid.push('<path d="M' + left + ' ' + y + 'H' + right + '"/>');
        labels.push('<text x="' + (left - 6) + '" y="' + (y + 3) + '" text-anchor="end">' + speed + '</text>');
      }
      const step = width < 440 ? 500 : width < 760 ? 400 : 250;
      const xs = [0];
      for (let s = step; s < model.trackLength; s += step) {
        if (right - plot.x(s) > 59) xs.push(s);
      }
      xs.push(model.trackLength);
      xs.forEach((s, i) => {
        const x = fmt(plot.x(s)), end = i === xs.length - 1;
        grid.push('<path d="M' + x + ' ' + bottom + 'v4"/>');
        const anchor = end ? 'end' : 'middle';
        labels.push('<text x="' + x + '" y="' + (bottom + 17) + '" text-anchor="' + anchor + '">' +
          Math.round(s) + (end ? ' m' : '') + '</text>');
      });

      const current = speedPath(run), reference = speedPath(baseline);
      const selected = model.gates[gateIndex];
      let gate = '';
      let accessible = '按中线距离比较试跑线和中线的速度，单位千米每小时。';
      if (selected) {
        const x = fmt(plot.x(stations[selected.index]));
        gate = '<path d="M' + x + ' ' + top + 'V' + bottom + '" stroke="#ac846b" stroke-dasharray="2 4"/>' +
          '<text x="' + x + '" y="12" text-anchor="middle" fill="' + muted + '" font-family="' + mono +
          '" font-size="10">' + gateId(gateIndex) + '</text>';
        accessible += selected.name + '的试跑速度为' + Math.round(run.speeds[selected.index] * 3.6) +
          '，中线速度为' + Math.round(baseline.speeds[selected.index] * 3.6) + '。';
      }

      svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
      svg.setAttribute('aria-label', accessible);
      svg.innerHTML = '<title>速度曲线</title><desc>橙线为试跑线，灰色虚线为中线。横轴以中线距离（米）对齐，纵轴为千米每小时。拖动图表或使用回放进度查看对应位置。</desc>' +
        '<g fill="none" stroke="#d2d0c6" stroke-width="0.85">' + grid.join('') + '</g>' +
        '<g font-family="' + mono + '" font-size="10" fill="' + muted + '"><text x="0" y="12">km/h</text>' + labels.join('') + '</g>' +
        '<path d="' + current + 'V' + bottom + 'H' + left + 'Z" fill="' + orange + '" opacity=".07"/>' + gate +
        '<g fill="none" stroke-linejoin="round"><path data-line="current" d="' + current +
        '" stroke="' + orange + '" stroke-width="2.8"/><g stroke-dasharray="7 6"><path d="' + reference +
        '" stroke="' + paper + '" stroke-width="3.7"/><path data-line="baseline" d="' + reference +
        '" stroke="' + ink + '" stroke-width="1.9"/></g></g>' +
        (selected ? '<g data-gate-dots="" pointer-events="none">' + speedDots() + '</g>' : '') +
        '<g data-cursor="" pointer-events="none"><path d="M0 ' + top + 'V' + bottom + '" stroke="' + ink +
        '" opacity=".62"/>' + speedDots() + '</g>';
      marker = svg.querySelector('[data-cursor]');
      gateDots = svg.querySelector('[data-gate-dots]');
      if (gateDots) positionDots(gateDots, selected.index);
      cursor(cursorIndex);
    }

    function seek(event) {
      if (!plot || typeof options.onSeek !== 'function') return;
      const rect = svg.getBoundingClientRect();
      if (!rect.width) return;
      const localX = (event.clientX - rect.left) * plot.width / rect.width;
      const distance = clamp((localX - plot.left) / (plot.right - plot.left), 0, 1) * model.trackLength;
      options.onSeek(nearestStation(distance));
    }

    svg.addEventListener('pointerdown', event => {
      if (event.button !== 0 || event.isPrimary === false) return;
      activePointer = event.pointerId;
      svg.setPointerCapture(event.pointerId);
      seek(event);
    });
    svg.addEventListener('pointermove', event => {
      if (event.pointerId === activePointer) seek(event);
    });
    svg.addEventListener('lostpointercapture', () => { activePointer = undefined; });
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(draw).observe(svg);
    else if (typeof window !== 'undefined') window.addEventListener('resize', draw);

    return {
      update(currentRun, centerRun, selectedGateIndex) {
        run = currentRun;
        baseline = centerRun;
        gateIndex = selectedGateIndex;
        draw();
      },
      cursor
    };
  }

  function circuitPath(points) {
    return points.map((p, i) => (i ? 'L' : 'M') + fmt(p.x) + ',' + fmt(p.y)).join('') + 'Z';
  }

  function card(run, baseline, offsets = model.zero) {
    const text = (x, y, value, attrs = '') =>
      '<text x="' + x + '" y="' + y + '" ' + attrs + '>' + value + '</text>';
    const line = (x1, y1, x2, y2, color, width = 1, extra = '') =>
      '<path d="M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2 + '" fill="none" stroke="' + color +
        '" stroke-width="' + width + '" ' + extra + '/>';
    const rule = (y, color = '#b6b5a9') => line(46, y, 794, y, color);
    const metadata = 'font-family="' + mono + '" font-size="14" fill="' + muted + '"';
    const section = 'font-weight="700" font-size="21"';
    const fine = 'font-size="14" fill="' + muted + '"';
    const track = circuitPath(model.center);
    const centerLine = circuitPath(baseline.points);
    const trialLine = circuitPath(run.points);
    const delta = run.lap - baseline.lap;
    const signed = (value, digits) => {
      const absolute = Math.abs(value).toFixed(digits);
      return (Number(absolute) === 0 ? '' : value < 0 ? '−' : '+') + absolute;
    };
    const rows = model.gates.map((gate, index) => {
      const x = index < 4 ? 46 : 440;
      const y = 864 + (index % 4) * 45;
      const offset = Number.isFinite(offsets[index]) ? clamp(offsets[index], -model.maxOffset, model.maxOffset) : 0;
      const amount = signed(offset, Number.isInteger(offset) ? 0 : 1);
      return text(x, y, gateId(index), metadata) + text(x + 67, y, gate.name, 'font-size="18"') +
        text(x + 351, y, amount + ' m', 'text-anchor="end" font-family="' + mono + '" font-size="19"') +
        line(x, y + 13, x + 353, y + 13, '#cdcbbf');
    }).join('');
    const labels = [[604,358], [661,302], [774,174], [616,34], [465,157], [290,42], [151,103], [38,215]];
    const marks = model.gates.map((gate, i) => {
      const p = run.points[gate.index], [x, y] = labels[i];
      return line(fmt(p.x), fmt(p.y), x, y, '#76796f', 1.2) +
        '<circle cx="' + fmt(p.x) + '" cy="' + fmt(p.y) + '" r="2.6" fill="' + orange + '"/>' +
        '<rect x="' + (x - 18) + '" y="' + (y - 9) + '" width="36" height="18" rx="2" fill="' + paper + '"/>' +
        text(x, y + 4, gateId(i), 'text-anchor="middle" font-family="' + mono + '" font-size="13" font-weight="700"');
    }).join('');
    const start = model.center[0];
    const car = model.vehicle;
    const firstMetric = (x, title, value, color, size) =>
      text(x, 656, title, fine) +
      text(x, 721, value, 'font-family="' + mono + '" font-size="' + size + '" font-weight="700" fill="' + color + '"');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 840 1188" role="img" aria-labelledby="title desc" lang="zh-CN">' +
      '<title id="title">弯心 / APEX LINE · 雁岭环道走线记录</title><desc id="desc">从八个弯位的横向偏移，可复原本次试跑线。圈速以秒计，实际线路和中线基准以相同比例叠绘。</desc>' +
      '<defs><pattern id="survey" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M18 20h4m-2 -2v4" fill="none" stroke="#c8c6b8" stroke-width=".8"/></pattern></defs>' +
      '<rect width="840" height="1188" fill="' + paper + '"/><g font-family="' + sans + '" fill="' + ink + '">' +
      '<rect x="46" y="43" width="42" height="7" fill="' + orange + '"/>' +
      text(102, 52, '走线试验记录', 'font-size="17" font-weight="650"') +
      text(794, 52, 'LAP STUDY  /  YL–01', metadata + ' text-anchor="end"') +
      text(43, 127, '弯心', 'font-size="69" font-weight="900"') +
      text(206, 126, '/ APEX LINE', 'font-family="sans-serif" font-size="69" font-weight="900" font-style="italic" letter-spacing="-3"') +
      text(46, 170, '雁岭环道 / YANLING CIRCUIT', 'font-size="21" font-weight="700" letter-spacing="1"') + rule(187, ink) +
      text(46, 217, '赛道平面', fine) + text(794, 217, '中线长 ' + Math.round(model.trackLength) + ' m', fine + ' text-anchor="end"') +
      '<rect x="46" y="232" width="748" height="339" fill="url(#survey)"/>' +
      '<g transform="translate(14 210)"><g fill="none" stroke-linejoin="round">' +
      '<path d="' + track + '" stroke="#b5b4a7" stroke-width="' + (2 * model.halfWidth + 2) + '"/>' +
      '<path d="' + track + '" stroke="#dfddcf" stroke-width="' + (2 * model.halfWidth) + '"/>' +
      '<path data-line="current" d="' + trialLine + '" stroke="' + orange + '" stroke-width="3.8"/>' +
      '<path data-line="baseline" d="' + centerLine + '" stroke="' + ink + '" stroke-width="1.75" stroke-dasharray="5 4"/></g>' +
      marks + line(fmt(start.x - start.nx * model.halfWidth), fmt(start.y - start.ny * model.halfWidth),
        fmt(start.x + start.nx * model.halfWidth), fmt(start.y + start.ny * model.halfWidth), ink, 2.5) +
      text(fmt(start.x), 390, 'S/F', metadata + ' text-anchor="middle"') +
      '<path d="M302 380h23m-6 -4 6 4-6 4" stroke="' + muted + '" fill="none" stroke-width="1.5"/></g>' +
      line(555, 591, 590, 591, orange, 4) + text(599, 596, '试跑线', fine) +
      line(683, 591, 718, 591, ink, 2, 'stroke-dasharray="5 4"') + text(727, 596, '中线', fine) + rule(619, ink) +
      firstMetric(46, '试跑圈速 / s', run.lap.toFixed(3), ink, 54) +
      firstMetric(332, '中线圈速 / s', baseline.lap.toFixed(3), muted, 42) +
      firstMetric(578, '相对中线 / s', signed(delta, 3), orange, 42) + rule(754, ink) +
      text(46, 804, '弯位横移', section) + text(794, 804, '沿行车方向，正值向右，负值向左。', fine + ' text-anchor="end"') +
      rule(828) + rows +
      text(46, 1076, '车辆模型', section) + text(794, 1076, '平面质点 · 飞行圈', fine + ' text-anchor="end"') + rule(1095) +
      text(46, 1131, '侧向极限 ' + car.lateral + ' m/s²     ·     加速 ' + car.acceleration +
        ' m/s²     ·     制动 ' + car.braking + ' m/s²     ·     极速 ' + Math.round(car.topSpeed * 3.6) + ' km/h',
        'font-size="17" xml:space="preserve"') + '</g></svg>';
  }
  return {create, card};
});
