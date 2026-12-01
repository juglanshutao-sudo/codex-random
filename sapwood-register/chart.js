(function () {
  'use strict';

  const paper = '#f5f1e3', ink = '#283d34', green = '#245641', rust = '#984a32';
  const muted = '#59655a', grid = '#c9c8b6';
  const sans = 'system-ui, sans-serif';
  const serif = "'Songti SC', 'Noto Serif CJK SC', SimSun, serif";
  const mono = 'ui-monospace, Consolas, monospace';

  function escape(value) {
    return String(value).replace(/[&<>"']/g, c =>
      ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' })[c]);
  }

  function label(x, y, size, value, attrs = '') {
    return `<text x="${x}" y="${y}" font-size="${size}" ${attrs}>${escape(value)}</text>`;
  }

  function line(x1, y1, x2, y2, stroke, attrs = '') {
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" ${attrs}/>`;
  }

  function selectedIndex(count, ring) {
    return Math.min(count - 1, Math.max(0, Number.isInteger(ring) ? ring : 0));
  }

  function triangle(x, y, r, attrs) {
    return `<path d="M${x} ${(y - r).toFixed(2)} l${r} ${1.65 * r} h${-2 * r} Z" ${attrs}/>`;
  }

  const desktop = { width: 660, height: 238, left: 48, right: 636, top: 43, bottom: 179 };
  const phone = { width: 360, height: 218, left: 41, right: 334, top: 42, bottom: 161 };

  function drawPlot(pairs, index, layout = desktop) {
    const { width, left, right, top, bottom } = layout;
    const compact = layout === phone;
    if (!pairs.length) return label(width / 2, 124, 20, '暂无轮宽观测', 'text-anchor="middle"');
    const n = pairs.length;
    const mean = field => pairs.reduce((sum, p) => sum + p[field], 0) / n;
    const sampleMean = mean('sample'), referenceMean = mean('reference');
    const sample = pairs.map(p => p.sample / sampleMean);
    const reference = pairs.map(p => p.reference / referenceMean);
    // Keep the scale constant across placements in this collection. Extend it
    // for wider ranges if a future specimen needs more room.
    const low = Math.min(.25, Math.floor(Math.min(...sample, ...reference) * 4) / 4);
    const high = Math.max(1.75, Math.ceil(Math.max(...sample, ...reference) * 4) / 4);
    const xAt = i => +(left + (right - left) * i / Math.max(1, n - 1)).toFixed(2);
    const yAt = v => +(bottom - (v - low) / (high - low) * (bottom - top)).toFixed(2);
    const referenceKey = compact ? 175 : 449;
    const sampleKey = compact ? 264 : 549;
    const tickSize = compact ? 16 : 15;
    const yearY = bottom + 23;
    const parts = [
      label(8, 24, 16, '宽度 / 段内均值'),
      line(referenceKey, 18, referenceKey + 29, 18, green, 'stroke-width="2.5"'),
      `<circle cx="${referenceKey + 15}" cy="18" r="3" fill="${green}"/>`,
      label(referenceKey + 36, 24, 16, '基准'),
      line(sampleKey, 18, sampleKey + 29, 18, rust, 'stroke-width="2" stroke-dasharray="6 4"'),
      triangle(sampleKey + 14, 18, 3.6, `fill="${rust}"`),
      label(sampleKey + 36, 24, 16, '样本'),
    ];
    const selectedX = xAt(index);
    parts.push(`<rect x="${selectedX - 9}" y="${top}" width="18" height="${bottom - top}" fill="#e3e1cb"/>`);
    const step = Math.max(.5, Math.ceil((high - low) / 4 * 2) / 2);
    for (let tick = Math.ceil(low / step) * step; tick <= high; tick += step) {
      const y = yAt(tick);
      parts.push(line(left, y, right, y, tick === 1 ? '#a4ac99' : grid,
        tick === 1 ? 'stroke-dasharray="4 4"' : 'stroke-dasharray="2 5"'));
      parts.push(label(left - 10, y + 5, tickSize, tick.toFixed(1), `text-anchor="end" fill="${muted}" font-family="${mono}"`));
    }
    parts.push(line(left, top, left, bottom, grid), line(left, bottom, right, bottom, muted));
    for (let i = 0; i < n; i++) parts.push(line(xAt(i), bottom, xAt(i), bottom + 4, muted));

    const ticks = compact ? new Set([0, n - 1]) :
      new Set([0, Math.round((n - 1) / 3), Math.round(2 * (n - 1) / 3), n - 1]);
    for (const i of ticks) {
      if (i === index) continue;
      const closeToCursor = Math.abs(xAt(i) - selectedX) <= 52;
      if (!compact && closeToCursor) continue;
      // On a phone, a nearby endpoint takes the next line so both dates stay visible.
      const y = compact && closeToCursor ? 210 : yearY;
      parts.push(label(xAt(i), y, tickSize, pairs[i].year, `text-anchor="middle" fill="${muted}" font-family="${mono}"`));
    }
    parts.push(label(compact ? width / 2 : right, compact ? 210 : 230, tickSize, '候选年份',
      `fill="${muted}" text-anchor="${compact ? 'middle' : 'end'}"`));
    parts.push(`<rect x="${selectedX - 23}" y="${yearY - 16}" width="46" height="22" rx="2" fill="${green}"/>`);
    parts.push(label(selectedX, yearY, tickSize, pairs[index].year, `text-anchor="middle" fill="#fff9e9" font-family="${mono}"`));
    parts.push(line(selectedX, top, selectedX, bottom, green, 'stroke-width="1" stroke-dasharray="3 3"'));

    function series(values, attrs) {
      const points = values.map((v, i) => xAt(i) + ',' + yAt(v)).join(' ');
      return `<polyline points="${points}" fill="none" stroke-linejoin="round" stroke-linecap="round" ${attrs}/>`;
    }
    parts.push(series(sample, `data-series="sample" stroke="${rust}" stroke-width="2" stroke-dasharray="6 4"`));
    parts.push(series(reference, `data-series="reference" stroke="${green}" stroke-width="2.6"`));
    for (let i = 0; i < n; i++) {
      if (i === index) continue;
      parts.push(triangle(xAt(i), yAt(sample[i]), 3.1, `fill="${rust}"`));
      parts.push(`<circle cx="${xAt(i)}" cy="${yAt(reference[i])}" r="2.8" fill="${green}"/>`);
    }
    parts.push(triangle(selectedX, yAt(sample[index]), 8,
      `data-selected="sample" fill="${paper}" stroke="${rust}" stroke-width="2.4"`));
    parts.push(`<circle data-selected="reference" cx="${selectedX}" cy="${yAt(reference[index])}" r="4.8" fill="${green}" stroke="${paper}" stroke-width="1.5"/>`);
    return parts.join('');
  }

  function plot(sample, start, ring, compact = false) {
    const layout = compact ? phone : desktop;
    const { pairs } = globalThis.TreeLab.compare(sample, start);
    const index = selectedIndex(pairs.length, ring);
    const description = pairs.length
      ? `选中第 ${index + 1} 轮，候选年份 ${pairs[index].year}，样本 ${pairs[index].sample.toFixed(2)} 毫米，基准 ${pairs[index].reference.toFixed(2)} 毫米。`
      : '当前样本没有轮宽观测。';
    return `<svg xmlns="http://www.w3.org/2000/svg" data-tree-plot="" data-ring-index="${index}" data-left="${layout.left}" data-right="${layout.right}" viewBox="0 0 ${layout.width} ${layout.height}" width="100%" style="display:block;height:auto" role="img" aria-label="${escape('年轮宽度比对。' + description)}" font-family="${sans}" fill="${ink}">
      <title>年轮宽度比对</title><desc>${description}</desc>
      <rect width="${layout.width}" height="${layout.height}" fill="${paper}"/>${drawPlot(pairs, index, layout)}</svg>`;
  }

  function measurementTable(pairs, index) {
    const split = Math.ceil(pairs.length / 2);
    const content = [];
    for (let col = 0; col < 2; col++) {
      const x = col === 0 ? 48 : 410;
      const slice = pairs.slice(col * split, (col + 1) * split);
      if (!slice.length) continue;
      content.push(`<g transform="translate(${x} 0)">`);
      for (const [pos, title] of [[10, '轮序'], [94, '年份'], [205, '样本'], [320, '基准']]) {
        content.push(label(pos, 0, 14, title, pos === 10 ? '' : 'text-anchor="end"'));
      }
      content.push(line(0, 10, 334, 10, muted));
      slice.forEach((p, i) => {
        const ring = col * split + i;
        const y = 31 + i * 24;
        content.push(`<g data-ring-index="${ring}" data-year="${p.year}" data-sample-mm="${p.sample}" data-reference-mm="${p.reference}" font-family="${mono}">`);
        if (ring === index) content.push(`<rect x="0" y="${y - 17}" width="334" height="23" fill="#dedfc9"/>`);
        content.push(label(10, y, 14, String(ring + 1).padStart(2, '0')),
          label(94, y, 15, p.year, 'text-anchor="end"'),
          label(205, y, 15, p.sample.toFixed(2), `text-anchor="end" fill="${rust}"`),
          label(320, y, 15, p.reference.toFixed(2), `text-anchor="end" fill="${green}"`),
          line(0, y + 7, 334, y + 7, grid), '</g>');
      });
      content.push('</g>');
    }
    return content.join('');
  }

  function report(sample, record) {
    if (record.id !== sample.id) throw new RangeError('观测记录与样本不符');
    const { pairs, r, agreement } = globalThis.TreeLab.compare(sample, record.start);
    const index = selectedIndex(pairs.length, record.ring);
    const hasData = pairs.length > 0;
    const confirmed = hasData && record.solved && record.start === sample.answer;
    const checked = record.trials.includes(record.start);
    const status = confirmed ? 'confirmed' : (hasData && checked ? 'mismatch' : 'unconfirmed');
    const statusText = { confirmed: '已确认定年', mismatch: '已核验 · 年代不符', unconfirmed: '候选年代 · 待核验' }[status];
    const rows = Math.ceil(pairs.length / 2);
    const footerY = 662 + rows * 24;
    const height = footerY + 82;
    const body = [
      `<rect width="792" height="${height}" fill="${paper}"/>`, line(48, 35, 744, 35, green, 'stroke-width="3"'),
      label(48, 68, 17, '树轮交叉定年 / 观测记录', `fill="${muted}"`),
      label(744, 68, 17, sample.code, `font-family="${mono}" text-anchor="end"`),
      label(47, 126, 42, sample.name, `font-family="${serif}" font-weight="bold"`),
      label(744, 118, 19, statusText, `text-anchor="end" fill="${confirmed ? green : rust}"`),
      line(48, 148, 744, 148, grid),
      label(48, 174, 15, '候选区间'), label(298, 174, 15, '变化相关 r'), label(458, 174, 15, '变化同向率'), label(622, 174, 15, '已核验起年数'),
      label(48, 206, 26, hasData ? `${pairs[0].year}–${pairs.at(-1).year}` : '—', `font-family="${mono}"`),
      label(298, 206, 26, pairs.length >= 3 ? r.toFixed(3) : '—', `font-family="${mono}"`),
      label(458, 206, 26, pairs.length >= 2 ? `${(agreement * 100).toFixed(1)}%` : '—', `font-family="${mono}"`),
      label(622, 206, 26, record.trials.length, `font-family="${mono}"`),
      line(48, 225, 744, 225, grid),
      `<g transform="translate(47 243) scale(1.055)">${drawPlot(pairs, index)}</g>`,
      line(48, 503, 744, 503, grid),
    ];
    if (hasData) {
      const p = pairs[index];
      body.push(label(48, 535, 18,
        `选中第 ${index + 1} 轮　·　${p.year} 年　　 样本 ${p.sample.toFixed(2)} mm　 /　 基准 ${p.reference.toFixed(2)} mm`));
    }
    body.push(label(48, 588, 27, '逐年测量', `font-family="${serif}" font-weight="bold"`),
      label(744, 585, 15, '原始轮宽 / mm', 'text-anchor="end"'),
      `<g transform="translate(0 624)">${measurementTable(pairs, index)}</g>`,
      line(48, footerY, 744, footerY, green),
      label(48, footerY + 29, 15, '本记录使用模拟树轮数据。图中两条曲线分别除以各自在候选区间的均值。'),
      label(48, footerY + 53, 15, '相关系数取相邻年轮宽对数差的 Pearson 相关，以减弱平稳生长趋势的影响。'));
    return `<svg xmlns="http://www.w3.org/2000/svg" xml:lang="zh-CN" role="img" aria-label="${escape(sample.name + '树轮观测记录')}" data-tree-report="" data-status="${status}" data-start="${record.start}" data-ring-index="${index}" width="792" height="${height}" viewBox="0 0 792 ${height}" font-family="${sans}" fill="${ink}">
      <title>${escape(sample.name)} · 树轮观测记录</title>${body.join('')}</svg>`;
  }

  globalThis.TreeChart = Object.freeze({ plot, report });
}());
