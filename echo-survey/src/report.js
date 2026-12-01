(() => {
  'use strict';

  const ink = '#202e2b';
  const teal = '#245c52';
  const rust = '#9e462e';
  const faint = '#d1d8ce';
  const muted = '#4d6056';
  const paper = '#fffef9';
  const mono = 'Consolas, Liberation Mono, monospace';
  const serif = 'Noto Serif CJK SC, Songti SC, SimSun, serif';
  const sans = 'Noto Sans CJK SC, PingFang SC, Microsoft YaHei, sans-serif';
  const walls = { north: '北', east: '东', south: '南', west: '西' };
  const stations = [
    { key: 'origin', id: 'O', label: '原点', dx: 0, dy: 0 },
    { key: 'east', id: 'E', label: '东移', dx: 1, dy: 0 },
    { key: 'north', id: 'N', label: '北移', dx: 0, dy: 1 }
  ];

  function escapeXml(value) {
    const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' };
    return String(value).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').replace(/[&<>"']/g, c => entities[c]);
  }

  function text(x, y, value, attrs = '') {
    return '<text x="' + x + '" y="' + y + '" ' + attrs + '>' + escapeXml(value) + '</text>';
  }

  function line(x1, y1, x2, y2, color = faint, width = 1, dash = '') {
    return '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2
      + '" stroke="' + color + '" stroke-width="' + width + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + '/>';
  }

  function ruler(length, label, transform) {
    const gap = 38;
    const pieces = ['<g transform="' + transform + '">'];
    if (length > gap * 2 + 4) {
      pieces.push(line(0, 0, length / 2 - gap, 0, muted), line(length / 2 + gap, 0, length, 0, muted));
    }
    for (const end of [0, length]) {
      const inset = end === 0 ? 5 : -5;
      pieces.push(line(end, -5, end, 10, muted), line(end, 0, end + inset, -2.3, muted), line(end, 0, end + inset, 2.3, muted));
    }
    pieces.push(text(length / 2, 4, label, 'class="esr-measure" text-anchor="middle"'), '</g>');
    return pieces.join('');
  }

  function wallTag(x, y, direction, peak) {
    return '<g transform="translate(' + x + ' ' + y + ')">'
      + '<rect x="-24" y="-9.5" width="48" height="19" fill="' + paper + '" stroke="#99afa0"/>'
      + text(0, 4, walls[direction] + '  P' + (peak + 1), 'class="esr-tag" text-anchor="middle"') + '</g>';
  }

  function section(x, y, n, name) {
    return text(x, y, n, 'class="esr-index"') + text(x + 35, y + 1, name, 'class="esr-section"');
  }

  function planDrawing(plan, assignment, recorded) {
    // Screen y increases downward. North wall clearance gives the origin's y from the top.
    const scale = Math.min(439 / plan.width, 224 / plan.height);
    const w = plan.width * scale, h = plan.height * scale;
    const x = 328 - w / 2, y = 333 - h / 2;
    const ox = x + plan.west * scale, oy = y + plan.north * scale;
    const drawing = [
      ruler(w, plan.width.toFixed(2) + ' m', 'translate(' + x + ' ' + (y - 37) + ')'),
      ruler(h, plan.height.toFixed(2) + ' m', 'translate(' + (x - 70) + ' ' + (y + h) + ') rotate(-90)'),
      '<rect x="' + (x - 4) + '" y="' + (y - 4) + '" width="' + (w + 8) + '" height="' + (h + 8) + '" fill="#87988a" stroke="' + ink + '" stroke-width="1.2"/>',
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="#f1f4eb"/>'
    ];
    const gridStep = scale * (scale < 17 ? 2 : 1);
    for (let gx = ox - Math.floor((ox - x) / gridStep) * gridStep; gx <= x + w; gx += gridStep) {
      drawing.push(line(gx, y, gx, y + h, faint, 0.7));
    }
    for (let gy = oy - Math.floor((oy - y) / gridStep) * gridStep; gy <= y + h; gy += gridStep) {
      drawing.push(line(x, gy, x + w, gy, faint, 0.7));
    }
    drawing.push(
      line(ox, y, ox, y + h, '#90a99a', 0.9, '4 5'),
      line(x, oy, x + w, oy, '#90a99a', 0.9, '4 5'),
      '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="none" stroke="' + ink + '" stroke-width="1.25"/>',
      wallTag(x + w / 2, y - 16, 'north', assignment.north),
      wallTag(x + w + 35, y + h / 2, 'east', assignment.east),
      wallTag(x + w / 2, y + h + 16, 'south', assignment.south),
      wallTag(x - 35, y + h / 2, 'west', assignment.west)
    );

    for (const station of recorded) {
      const px = ox + station.dx * scale, py = oy - station.dy * scale;
      if (station.key !== 'origin') {
        drawing.push(line(ox, oy, px, py, teal, 2));
      }
    }
    for (const station of recorded) {
      const px = ox + station.dx * scale, py = oy - station.dy * scale;
      const atOrigin = station.key === 'origin';
      const color = atOrigin ? rust : teal;
      let labelX = px + (station.key === 'east' ? 8 : -8);
      let labelY = py + (atOrigin ? 15 : -7);
      let anchor = station.key === 'east' ? 'start' : 'end';
      if (labelX < x + 12) { labelX = px + 8; anchor = 'start'; }
      if (labelX > x + w - 12) { labelX = px - 8; anchor = 'end'; }
      if (labelY < y + 12) labelY = py + 14;
      if (labelY > y + h - 3) labelY = py - 7;
      drawing.push(
        '<circle cx="' + px + '" cy="' + py + '" r="' + (atOrigin ? 5 : 4) + '" fill="' + (atOrigin ? color : paper) + '" stroke="' + color + '" stroke-width="2"/>',
        text(labelX, labelY, station.id, 'class="esr-station" text-anchor="' + anchor + '" fill="' + color + '"')
      );
    }
    return drawing.join('');
  }

  function svg(plan, title, assignment, observations) {
    const recorded = stations.filter(station => observations[station.key]);
    const rate = globalThis.Survey?.rate || 48000;
    const ms = reading => (reading.sample * 1000 / rate).toFixed(2);
    const label = String(title);
    const wallRows = Object.entries(walls).map(([direction, name], i) => {
      const y = 239 + i * 38;
      const peak = assignment[direction];
      return text(658, y, name + '墙') + text(762, y, 'P' + (peak + 1), 'class="esr-table-mono"')
        + text(899, y, ms(observations.origin[peak]), 'class="esr-table-mono" text-anchor="end"')
        + text(999, y, plan[direction].toFixed(2), 'class="esr-table-mono" text-anchor="end"')
        + line(657, y + 13, 1000, y + 13);
    }).join('');
    const timeCols = [527, 680, 836, 992];
    const timeRows = recorded.map((station, i) => {
      const y = 581 + 40 * i;
      const readings = observations[station.key];
      return text(45, y, station.id, 'class="esr-station" fill="' + (station.key === 'origin' ? rust : teal) + '"')
        + text(74, y, station.label) + text(254, y, '(' + station.dx + ', ' + station.dy + ')', 'class="esr-table-mono"')
        + readings.map((r, j) => text(timeCols[j], y, ms(r), 'class="esr-table-mono" text-anchor="end"')).join('')
        + line(41, y + 13, 1000, y + 13);
    }).join('');
    return `<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${escapeXml(label + ' 回声模拟测绘成果图')}" width="1040" height="736" viewBox="0 0 1040 736" style="display:block;width:100%;height:auto">
<title>${escapeXml(label)} · 回声模拟测绘成果图</title>
<desc>平面尺寸和各站数据均来自虚构房间的合成回波。北向上，东向右。墙标关联原点回波峰，采样表中的各列按各站自己的到达先后排列。</desc>
<style>
.esr-index{font:700 13px ${mono};fill:${rust}}
.esr-section{font-size:18px;font-weight:700;fill:${ink}}
.esr-cap{font-size:13px;fill:${muted}}
.esr-table-mono{font:15px ${mono};fill:${ink}}
.esr-measure{font:600 13px ${mono};fill:${teal}}
.esr-tag{font:600 12px ${sans};fill:${teal}}
.esr-station{font:700 15px ${mono};paint-order:stroke;stroke:${paper};stroke-width:3;stroke-linejoin:round}
</style>
<rect width="1040" height="736" fill="${paper}"/>
<g font-family="${sans}" font-size="15" fill="${ink}">
${line(40, 28, 1000, 28, teal, 2.2)}
${text(40, 55, '听尺  /  ECHO SURVEY', 'font-size="14" letter-spacing="1.4" font-weight="700" fill="' + teal + '"')}
${text(39, 102, label, 'font-family="' + serif + '" font-size="37" font-weight="700"')}
${text(1000, 58, '回声模拟测绘成果图', 'text-anchor="end" font-size="21" font-weight="650"')}
${text(1000, 86, '矩形空间  /  单次墙面反射', 'class="esr-cap" text-anchor="end"')}
${line(40, 124, 1000, 124, ink, 1.2)}
${section(40, 155, '01', '恢复平面')}
<g transform="translate(594 142)" stroke="${teal}" stroke-width="1.3" fill="none"><path d="M0 15V0M-4 7L0 0l4 7"/></g>
${text(606, 154, 'N', 'class="esr-measure"')}
${line(634, 142, 634, 471)}
${planDrawing(plan, assignment, recorded)}
${section(657, 155, '02', '墙面判读')}
<g class="esr-cap">
${text(657, 202, '墙面')}${text(762, 202, '原点峰')}${text(899, 202, '往返 / ms', 'text-anchor="end"')}${text(999, 202, '墙距 / m', 'text-anchor="end"')}
</g>
${line(657, 214, 1000, 214, ink, 1.1)}
${wallRows}
${text(657, 412, '原点至墙面的垂直距离', 'class="esr-cap"')}
${text(657, 444, 'd = c × t / 2', 'font-family="' + serif + '" font-size="26" fill="' + teal + '"')}
${text(657, 467, 't 以秒计，表中往返时间除以 1000 后代入。', 'class="esr-cap"')}
${line(40, 486, 1000, 486, ink, 1.2)}
${section(40, 516, '03', '站点回波记录')}
${text(1000, 516, '合成观测按各站到达时间排列  /  ms', 'class="esr-cap" text-anchor="end"')}
<g class="esr-cap">
${text(44, 550, '测站')}${text(254, 550, '东、北位移 / m')}
${['第 1 峰', '第 2 峰', '第 3 峰', '第 4 峰'].map((v, i) => text(timeCols[i], 550, v, 'text-anchor="end"')).join('')}
</g>
${line(41, 561, 1000, 561, ink, 1.1)}
${timeRows}
${line(40, 694, 1000, 694, teal, 1.4)}
${text(40, 717, '同点发射与接收  ·  声速 343 m/s  ·  采样率 ' + rate / 1000 + ' kHz', 'class="esr-cap"')}
${text(1000, 717, '听尺  /  测绘档案', 'class="esr-cap" text-anchor="end"')}
</g></svg>`;
  }

  globalThis.SurveyReport = { svg };
})();
