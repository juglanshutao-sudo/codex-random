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
  const zoneId = index => 'S' + String(index + 1).padStart(2, '0');
  const modeNames = ['保电', '均衡', '强推'];
  const modeColors = ['#69c7ac', '#f5c568', '#ff7136'];

  function finishReading(charge) {
    const display = charge.toFixed(1);
    return charge < model.reserve && Number(display) >= model.reserve ? '＜' + display : display;
  }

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
    let run, baseline, zoneIndex, marker, zoneDots, finishDot, plot, activePointer;
    let cursorIndex = null;
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', '试跑策略和基准策略的电池余量随距离变化，单位千焦。');
    svg.style.touchAction = 'pan-y';
    svg.style.userSelect = 'none';
    svg.style.webkitUserSelect = 'none';

    function chargePath(result) {
      return stations.map((station, index) => {
        const x = plot.x(station);
        const y = plot.y(result.charge[index]);
        return (index ? 'L' : 'M') + fmt(x) + ',' + fmt(y);
      }).join('');
    }

    function chargeDots() {
      // The larger hollow reference marker surrounds the orange point when charge matches.
      return '<circle data-dot="baseline" r="4.8" fill="' + paper + '" stroke="' + ink + '" stroke-width="1.6"/>' +
        '<circle data-dot="current" r="2.8" fill="' + orange + '" stroke="' + paper + '" stroke-width="1"/>';
    }

    function positionDots(group, station) {
      group.setAttribute('transform', 'translate(' + fmt(plot.x(stations[station])) + ' 0)');
      const dots = group.querySelectorAll('circle');
      dots[0].setAttribute('cy', fmt(plot.y(baseline.charge[station])));
      dots[1].setAttribute('cy', fmt(plot.y(run.charge[station])));
    }

    function cursor(index) {
      cursorIndex = Number.isFinite(index) ? clamp(Math.round(index), 0, count) : null;
      if (!marker) return;
      if (zoneDots) zoneDots.setAttribute('visibility', cursorIndex === null ? 'visible' : 'hidden');
      marker.setAttribute('visibility', cursorIndex === null ? 'hidden' : 'visible');
      const markedStation = cursorIndex ?? model.zones[zoneIndex]?.end;
      finishDot.setAttribute('visibility', markedStation === count ? 'hidden' : 'visible');
      if (cursorIndex !== null) positionDots(marker, cursorIndex);
    }

    function draw() {
      if (!run || !baseline) return;
      const rect = svg.getBoundingClientRect();
      const width = Math.max(170, Math.round(rect.width || 640));
      const height = Math.max(95, Math.round(rect.height || 152));
      const left = 32, right = width - 4, top = 19, bottom = height - 25;
      plot = {
        left, right, width,
        x: distance => left + (right - left) * distance / model.trackLength,
        y: charge => bottom - (bottom - top) * charge / model.capacity
      };

      const grid = [], labels = [];
      for (let k = 0; k <= 4; k++) {
        const charge = model.capacity * k / 4, y = fmt(plot.y(charge));
        grid.push('<path d="M' + left + ' ' + y + 'H' + right + '"/>');
        labels.push('<text x="' + (left - 6) + '" y="' + (y + 3) + '" text-anchor="end">' + Math.round(charge) + '</text>');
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

      const current = chargePath(run), reference = chargePath(baseline);
      const selected = model.zones[zoneIndex];
      let zone = '';
      let accessible = '试跑策略和基准策略的电池余量随距离变化，单位千焦。仅在终点考核' + model.reserve +
        '千焦门槛。试跑冲线余电' + finishReading(run.finishCharge) + '千焦，' + (run.valid ? '达标' : '未达标') + '。';
      if (selected) {
        const x = fmt(plot.x(stations[selected.index])), end = fmt(plot.x(stations[selected.end]));
        zone = '<rect x="' + x + '" y="' + top + '" width="' + fmt(end - x) + '" height="' + (bottom - top) +
          '" fill="#a69c7c" opacity=".12"/><path d="M' + x + ' ' + (top - 2) + 'v-3H' + end + 'v3" fill="none" stroke="#a69c7c"/>' +
          '<text x="' + fmt((x + end) / 2) + '" y="11" text-anchor="middle" fill="' + muted + '" font-family="' +
          mono + '" font-size="10">' + zoneId(zoneIndex) + '</text>';
        accessible += selected.name + '区段末，试跑策略剩余' + Math.round(run.charge[selected.end]) +
          '千焦，基准策略剩余' + Math.round(baseline.charge[selected.end]) + '千焦。';
      }
      const reserveY = fmt(plot.y(model.reserve)), finishY = fmt(plot.y(run.finishCharge));
      const threshold = '<g fill="#315d51"><path data-reserve="" d="M' + (right - 98) + ' ' + reserveY + 'H' + right +
        '" fill="none" stroke="#52796b" stroke-width="1.4" stroke-dasharray="1 3"/>' +
        '<text x="' + (right - 2) + '" y="' + fmt(reserveY + (run.valid ? 13 : -5)) + '" text-anchor="end" font-family="' +
        sans + '" font-size="10" paint-order="stroke" stroke="' + paper + '" stroke-width="3.5">终点门槛 ' + model.reserve + ' kJ</text></g>';
      // Put the reading and the threshold caption on opposite sides of the finish value.
      const badgeY = fmt(clamp(finishY + (run.valid ? -19 : 19), top + 9, bottom - 9));
      const badgeRight = right - 14, badgeWidth = 99;
      const finishBadge = '<g data-finish-label="" pointer-events="none"><path d="M' + right + ' ' + finishY + 'L' + badgeRight +
        ' ' + badgeY + '" stroke="' + orange + '" fill="none"/><rect x="' + (badgeRight - badgeWidth) + '" y="' + fmt(badgeY - 8.5) +
        '" width="' + badgeWidth + '" height="17" rx="3" fill="' + paper + '" stroke="#c68870"/>' +
        '<text x="' + fmt(badgeRight - badgeWidth / 2) + '" y="' + fmt(badgeY + 3.6) +
        '" text-anchor="middle" font-family="' + sans + '" font-size="11" font-weight="650" fill="#973717">冲线 ' +
        finishReading(run.finishCharge) + ' kJ</text></g>';

      svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
      svg.setAttribute('aria-label', accessible);
      svg.innerHTML = '<title>电池余量</title><desc>橙线为试跑策略，炭灰虚线为基准。横轴为赛道距离（米），纵轴为电量（千焦）。阴影标出所选区段，圆点标出段末余电。拖动图表可定位回放。</desc>' +
        '<g fill="none" stroke="#d2d0c6" stroke-width="0.85">' + grid.join('') + '</g>' + zone +
        '<g font-family="' + mono + '" font-size="10" fill="' + muted + '"><text x="0" y="12">kJ</text>' + labels.join('') + '</g>' +
        '<path d="' + current + 'V' + bottom + 'H' + left + 'Z" fill="' + orange + '" opacity=".07"/>' +
        '<g fill="none" stroke-linejoin="round"><path data-line="current" d="' + current +
        '" stroke="' + orange + '" stroke-width="2.8"/><g stroke-dasharray="7 6"><path d="' + reference +
        '" stroke="' + paper + '" stroke-width="3.7"/><path data-line="baseline" d="' + reference +
        '" stroke="' + ink + '" stroke-width="1.9"/></g></g>' + threshold + finishBadge +
        '<circle data-finish-dot="" cx="' + right + '" cy="' + finishY + '" r="3.4" fill="' + orange +
        '" stroke="' + paper + '" stroke-width="1.2"/>' +
        (selected ? '<g data-zone-dots="" pointer-events="none">' + chargeDots() + '</g>' : '') +
        '<g data-cursor="" pointer-events="none"><path d="M0 ' + top + 'V' + bottom + '" stroke="' + ink +
        '" opacity=".62"/>' + chargeDots() + '</g>';
      marker = svg.querySelector('[data-cursor]');
      zoneDots = svg.querySelector('[data-zone-dots]');
      finishDot = svg.querySelector('[data-finish-dot]');
      if (zoneDots) positionDots(zoneDots, selected.end);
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
      update(currentRun, baselineRun, selectedZoneIndex) {
        run = currentRun;
        baseline = baselineRun;
        zoneIndex = selectedZoneIndex;
        draw();
      },
      cursor
    };
  }

  function circuitPath(start, end) {
    const points = [];
    for (let i = start; i <= end; i++) {
      const p = model.center[i % count];
      points.push((i === start ? 'M' : 'L') + fmt(p.x) + ',' + fmt(p.y));
    }
    return points.join('');
  }

  function card(run, baseline, levels = run.levels) {
    const text = (x, y, value, attrs = '') =>
      '<text x="' + x + '" y="' + y + '" ' + attrs + '>' + value + '</text>';
    const line = (x1, y1, x2, y2, color, width = 1) =>
      '<path d="M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2 + '" fill="none" stroke="' + color + '" stroke-width="' + width + '"/>';
    const rule = (y, color = '#c6c4b7') => line(46, y, 794, y, color);
    const meta = 'font-family="' + mono + '" font-size="14" fill="' + muted + '"';
    const right = ' text-anchor="end"';
    const fine = 'font-size="14" fill="' + muted + '"';
    const section = 'font-weight="700" font-size="21"';
    const number = 'font-family="' + mono + '" font-size="17"' + right;
    const track = circuitPath(0, count) + 'Z';
    const delta = run.lap - baseline.lap;
    const deltaText = (Math.abs(delta) < .0005 ? '' : delta < 0 ? '−' : '+') + Math.abs(delta).toFixed(3);
    const policy = model.zones.map((_, k) => [0, 1, 2].includes(levels[k]) ? levels[k] : 0);
    const labels = [[604,358], [661,302], [774,174], [616,34], [465,157], [290,42], [151,103], [38,215]];
    const marks = model.zones.map((z, k) => {
      const p = model.center[z.gateIndex], [x, y] = labels[k];
      return line(fmt(p.x), fmt(p.y), x, y, '#64685d', 1.2) +
        '<circle cx="' + fmt(p.x) + '" cy="' + fmt(p.y) + '" r="3.2" fill="' + ink + '"/>' +
        '<rect x="' + (x - 18) + '" y="' + (y - 9) + '" width="36" height="18" rx="2" fill="' + paper + '"/>' +
        text(x, y + 4, zoneId(k), 'text-anchor="middle" font-family="' + mono + '" font-size="13" font-weight="700"');
    }).join('');
    const segments = model.zones.map((z, k) => '<path data-segment="' + zoneId(k) + '" d="' +
      circuitPath(z.index, z.end) + '" stroke="' + modeColors[policy[k]] + '" stroke-width="7.2"/>').join('');
    const boundaries = model.zones.slice(1).map(z => {
      const p = model.center[z.index];
      return line(fmt(p.x - 5*p.nx), fmt(p.y - 5*p.ny), fmt(p.x + 5*p.nx), fmt(p.y + 5*p.ny), ink, 1.25);
    }).join('');
    const legend = modeNames.map((label, k) => {
      const x = 484 + k * 103;
      return line(x, 590, x + 26, 590, ink, 8) + line(x, 590, x + 26, 590, modeColors[k], 5.5) + text(x + 34, 595, label, fine);
    }).join('');
    const rows = model.zones.map((zone, k) => {
      const y = 853 + k * 29, data = run.zones[k];
      return '<g data-zone="' + zoneId(k) + '" data-level="' + policy[k] + '">' +
        text(46, y, zoneId(k), meta) + text(115, y, zone.name, 'font-size="17"') +
        '<circle cx="258" cy="' + (y - 5) + '" r="5" fill="' + modeColors[policy[k]] + '" stroke="' + ink + '" stroke-width=".8"/>' +
        text(273, y, modeNames[policy[k]], 'font-size="16"') + text(510, y, data.used.toFixed(1), number) +
        text(650, y, data.recovered.toFixed(1), number) + text(794, y, data.time.toFixed(3), number) + rule(y + 8) + '</g>';
    }).join('');
    const start = model.center[0];
    const metric = (x, title, value, color, size) =>
      text(x, 645, title, fine) + text(x, 702, value, 'font-family="' + mono + '" font-size="' + size + '" font-weight="700" fill="' + color + '"');
    const status = run.valid ? '达标' : '未达标';
    const finish = finishReading(run.finishCharge);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 840 1188" role="img" aria-labelledby="title desc" lang="zh-CN">' +
      '<title id="title">弯心 · APEX LINE / 雁岭能量赛策略卡</title><desc id="desc">赛道按八段助力策略着色。冲线余量须达到' +
      model.reserve + '千焦，本圈' + status + '。</desc>' +
      '<defs><pattern id="survey" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M18 20h4m-2 -2v4" fill="none" stroke="#c8c6b8" stroke-width=".8"/></pattern></defs>' +
      '<rect width="840" height="1188" fill="' + paper + '"/><g font-family="' + sans + '" fill="' + ink + '">' +
      '<rect x="46" y="43" width="42" height="7" fill="' + orange + '"/>' +
      text(102, 52, '能量部署策略卡', 'font-size="17" font-weight="650"') + text(794, 52, 'ENERGY STRATEGY  /  YL–01', meta + right) +
      text(43, 127, '弯心', 'font-size="69" font-weight="900"') +
      text(206, 126, '· APEX LINE', 'font-family="sans-serif" font-size="69" font-weight="900" font-style="italic" letter-spacing="-3"') +
      text(46, 170, '雁岭能量赛 / ENERGY RUN', 'font-size="21" font-weight="700" letter-spacing="1"') + rule(187, ink) +
      text(46, 217, '雁岭环道 · 分段部署', fine) + text(794, 217, '全长 ' + Math.round(model.trackLength) + ' m', fine + right) +
      '<rect x="46" y="232" width="748" height="339" fill="url(#survey)"/>' +
      '<g transform="translate(14 210)"><g fill="none" stroke-linejoin="round">' +
      '<path d="' + track + '" stroke="#b5b4a7" stroke-width="' + (2 * model.halfWidth + 2) + '"/>' +
      '<path d="' + track + '" stroke="#dfddcf" stroke-width="' + (2 * model.halfWidth) + '"/>' +
      '<path d="' + track + '" stroke="' + ink + '" stroke-width="9.2"/>' + segments + boundaries + '</g>' + marks +
      line(fmt(start.x - start.nx * model.halfWidth), fmt(start.y - start.ny * model.halfWidth),
        fmt(start.x + start.nx * model.halfWidth), fmt(start.y + start.ny * model.halfWidth), ink, 2.4) +
      text(fmt(start.x), 390, 'S/F', meta + ' text-anchor="middle"') +
      '<path d="M302 380h23m-6 -4 6 4-6 4" stroke="' + muted + '" fill="none" stroke-width="1.5"/></g>' + legend + rule(614, ink) +
      metric(46, '试跑圈速 / s', run.lap.toFixed(3), ink, 53) +
      metric(331, '相对基准 / s', deltaText, muted, 43) +
      metric(581, '冲线电量 / kJ', finish, run.valid ? '#286450' : '#b64021', 43) +
      text(46, 733, '基准圈速 ' + baseline.lap.toFixed(3) + ' s', fine) +
      text(581, 733, '最低余量 ' + model.reserve + ' kJ', fine) +
      text(794, 733, status, 'font-size="17" font-weight="700" fill="' + (run.valid ? '#286450' : '#b64021') + '"' + right) + rule(753, ink) +
      text(46, 790, '分段策略', section) +
      text(794, 790, '起步 ' + model.startCharge + ' kJ  /  容量 ' + model.capacity + ' kJ', fine + right) +
      text(46, 824, '区段', fine) + text(250, 824, '助力档位', fine) +
      text(510, 824, '耗电 / kJ', fine + right) + text(650, 824, '回收 / kJ', fine + right) +
      text(794, 824, '用时 / s', fine + right) + rule(832) + rows +
      text(46, 1100, '全圈合计', 'font-size="16" font-weight="700"') + text(510, 1100, run.used.toFixed(1), number) +
      text(650, 1100, run.recovered.toFixed(1), number) + text(794, 1100, run.lap.toFixed(3), number) + rule(1116, ink) +
      text(46, 1150, '助力 ' + model.vehicle.motorPower.join(' / ') + ' kW    ·    回收上限 ' + model.vehicle.regenPower +
        ' kW    ·    整车 ' + model.vehicle.mass + ' kg', 'font-size="15" xml:space="preserve"') + '</g></svg>';
  }
  return {create, card, finishReading};
});
