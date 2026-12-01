(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const storageKey = 'ring-register.notebook.v1';
  const samples = TreeLab.samples;
  const sampleById = new Map(samples.map(sample => [sample.id, sample]));
  let storage;
  try { storage = window.localStorage; } catch { storage = null; }
  const store = TreeStore.open(samples, storage, storageKey);
  let notebook = store.load();
  let storageOK = store.readable;
  let record = notebook.current();
  let sample = sampleById.get(record.id);
  let lastWoodKey = '';
  let chartOrigin = null;
  let saveNote = notebook.invalidSave ? '旧记录无法读取，已打开新记录。' : store.hasSave ? '已恢复本机记录' : '本机记录';
  const number = value => value.toFixed(2);
  const signed = value => value < 0 ? '−' + Math.abs(value).toFixed(2) : '+' + value.toFixed(2);
  const yearControl = $('startYear');
  const plot = $('plot');
  const overview = $('overview');
  let compactChart = plot.clientWidth < 450;
  const narrowLayout = matchMedia('(max-width:450px)');
  function arrangeControls() {
    const anchor = document.querySelector(narrowLayout.matches ? '.sheet-heading' : '.measures');
    const control = document.querySelector('.placement');
    if (anchor.nextElementSibling !== control) anchor.after(control);
  }
  function redrawPlot() {
    plot.innerHTML = TreeChart.plot(sample, record.start, record.ring, compactChart);
  }

  function storageLabel() {
    $('saveState').textContent = storageOK ? saveNote : '本机存储受限，可导出记录';
    $('saveState').dataset.error = String(!storageOK);
  }
  function save() {
    try {
      notebook = store.write(notebook);
      storageOK = true;
      saveNote = '已存本机';
    } catch {
      storageOK = false;
    }
  }
  function makeButtons() {
    for (const item of samples) {
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.sample = item.id;
      for (const [tag, style, label] of [
        ['span', 'sample-code', item.code], ['strong', 'sample-label', item.name], ['span', 'sample-state', '待定年']
      ]) {
        const el = document.createElement(tag);
        el.className = style;
        el.textContent = label;
        button.appendChild(el);
      }
      button.addEventListener('click', () => {
        if (notebook.select(item.id)) update(true);
      });
      $('samples').appendChild(button);
    }
  }
  function activateSamples() {
    const all = notebook.records();
    $('progress').textContent = all.filter(row => row.solved).length + ' / ' + all.length + ' 份已定年';
    for (const row of all) {
      const tab = $('samples').querySelector('[data-sample="' + row.id + '"]');
      tab.setAttribute('aria-pressed', row.id === record.id);
      tab.querySelector('.sample-state').textContent = row.solved ? '已定年' : '待定年';
      tab.dataset.solved = String(row.solved);
    }
  }

  // The bars span the entire reference. Their height increases for narrow
  // years; the rectangle is the candidate window used by the detailed plot.
  function overviewSVG() {
    const ref = sample.reference, count = ref.length;
    const max = Math.max(...ref), min = Math.min(...ref);
    const x = i => i * 600 / count;
    const w = 600 / count;
    const offset = record.start - sample.firstYear;
    const bars = ref.map((value, i) => {
      const height = 3 + (max - value) / Math.max(.001, max - min) * 21;
      const fill = i >= offset && i < offset + sample.years.length ? '#455e49' : '#9d9c85';
      return '<rect x="' + (x(i)+1).toFixed(2) + '" y="' + (29-height).toFixed(2)
        + '" width="' + Math.max(1,w-2).toFixed(2) + '" height="' + height.toFixed(2) + '" fill="' + fill + '"/>';
    }).join('');
    const left = x(offset), span = x(sample.years.length);
    const chosen = x(offset + record.ring + .5);
    return '<svg viewBox="0 0 600 34" preserveAspectRatio="none" width="100%" height="100%" aria-hidden="true">'
      + '<rect x="' + left + '" y="1" width="' + span + '" height="30" fill="#d9d8b8"/>'
      + bars + '<rect x="' + (left+.8) + '" y="1.4" width="' + (span-1.6) + '" height="29.2" fill="none" stroke="#596c4b" stroke-width="1.4"/>'
      + '<path d="M' + chosen + ' 2v28" stroke="#a64329" stroke-width="2.4"/></svg>';
  }
  function mismatchClue(pairs) {
    let index = -1, strongest = 0;
    for (let i = 1; i < pairs.length; i++) {
      const a = Math.log(pairs[i].sample / pairs[i-1].sample);
      const b = Math.log(pairs[i].reference / pairs[i-1].reference);
      if (Math.sign(a) !== Math.sign(b) && Math.abs(a - b) > strongest) {
        strongest = Math.abs(a - b);
        index = i;
      }
    }
    if (index === -1) return '方向接近，但幅度仍有偏差。试试附近或另一段窄轮序列。';
    function trend(field) {
      const change = pairs[index][field] - pairs[index-1][field];
      return change < 0 ? '变窄' : change > 0 ? '变宽' : '持平';
    }
    return '第 ' + (index+1) + ' 轮样本' + trend('sample') + '，基准却' + trend('reference') + '。再移一段比对。';
  }
  function showFeedback(measurements) {
    const triedHere = record.trials.includes(record.start);
    const aligned = triedHere && record.start === sample.answer;
    const state = aligned ? 'solved' : triedHere ? 'wrong' : 'idle';
    const feedback = $('feedback');
    feedback.dataset.state = state;
    feedback.textContent = aligned ? '定年成立。外缘最后一轮对应 ' + (sample.answer + sample.years.length-1) + ' 年。'
      : triedHere ? '此处未对齐。' + mismatchClue(measurements.pairs)
      : record.solved ? '正在复核其他位置，已登记的定年仍保留。'
      : '移动起年，让两条曲线的窄轮和回升尽量重合。';
    $('submit').querySelector('span').textContent = aligned ? '已登记此起年' : record.solved ? '回到已定起年' : triedHere ? '已试此位置' : '登记此起年';
    $('submit').disabled = aligned || (!record.solved && triedHere);
    $('attempts').textContent = '已试 ' + record.trials.length + ' 个位置';
    const list = $('trialList');
    if (!list) return;
    // Keep the latest three hypotheses available for a direct comparison.
    list.replaceChildren();
    for (const year of record.trials.slice(-3).reverse()) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = String(year);
      button.title = '回看 ' + year + ' 年的判断';
      button.setAttribute('aria-label', button.title);
      button.disabled = year === record.start;
      button.addEventListener('click', () => place(year));
      list.appendChild(button);
    }
  }
  function update(persist = false) {
    if (persist) save();
    record = notebook.current();
    sample = sampleById.get(record.id);
    const last = sample.firstYear + sample.reference.length - sample.years.length;
    const measurements = TreeLab.compare(sample, record.start);
    const pair = measurements.pairs[record.ring];
    $('sampleName').textContent = sample.name;
    $('english').textContent = sample.english;
    $('sampleCode').textContent = sample.code;
    $('sampleDesc').textContent = sample.description;
    $('spanYears').textContent = record.start + ' – ' + (record.start + sample.years.length - 1);
    $('ringIndex').textContent = String(record.ring + 1).padStart(2,'0') + ' / ' + sample.years.length;
    $('ringWidth').textContent = number(pair.sample) + ' mm';
    $('ringYear').textContent = pair.year + ' 年';
    $('ringYearLabel').textContent = record.solved && record.start === sample.answer ? '已定年份' : '候选年份';
    $('woodLabel').textContent = '第 ' + String(record.ring + 1).padStart(2, '0') + ' 轮';
    $('ringPrev').disabled = record.ring === 0;
    $('ringNext').disabled = record.ring === sample.years.length-1;
    $('correlation').textContent = signed(measurements.r);
    $('agreement').textContent = Math.round(measurements.agreement*100) + '%';
    $('rangeMin').textContent = sample.firstYear;
    $('rangeMax').textContent = last;
    $('startValue').textContent = record.start;
    yearControl.min = sample.firstYear;
    yearControl.max = last;
    yearControl.value = record.start;
    yearControl.setAttribute('aria-valuetext', record.start + ' 年');
    $('back').disabled = record.start === sample.firstYear;
    $('next').disabled = record.start === last;
    if (overview) {
      overview.innerHTML = overviewSVG();
      overview.setAttribute('aria-label', '基准全谱 ' + sample.firstYear + ' 到 ' + (sample.firstYear + sample.reference.length-1)
        + ' 年，当前窗口从 ' + record.start + ' 年起，共 ' + sample.years.length + ' 年。');
    }
    redrawPlot();
    $('plotHint').textContent = '点选年轮　·　样本 ' + number(pair.sample) + ' mm　/　基准 ' + number(pair.reference) + ' mm';
    plot.setAttribute('aria-label', '样本与基准轮宽对比，第 ' + (record.ring+1) + ' 轮，' + pair.year
      + ' 年，样本 ' + pair.sample + ' 毫米，基准 ' + pair.reference + ' 毫米。左右方向键逐轮查看。');
    const woodKey = record.id + ':' + record.ring;
    if (woodKey !== lastWoodKey) {
      WoodPlate.draw($('wood'), sample, record.ring);
      lastWoodKey = woodKey;
    }
    $('wood').setAttribute('aria-label', sample.name + '的模拟木材横截面，测点在第 ' + (record.ring+1) + ' 轮，宽 ' + pair.sample + ' 毫米。');
    $('wood').setAttribute('aria-valuenow', record.ring + 1);
    $('wood').setAttribute('aria-valuemax', sample.years.length);
    $('wood').setAttribute('aria-valuetext', '第 ' + (record.ring + 1) + ' 轮，' + number(pair.sample) + ' 毫米');
    activateSamples();
    showFeedback(measurements);
    storageLabel();
  }
  function place(year) {
    if (notebook.place(year)) update(true);
  }
  function inspect(index) {
    if (notebook.inspect(index)) update(true);
  }
  $('back').addEventListener('click', () => place(record.start-1));
  $('next').addEventListener('click', () => place(record.start+1));
  yearControl.addEventListener('input', () => place(Number(yearControl.value)));
  $('ringPrev').addEventListener('click', () => inspect(record.ring-1));
  $('ringNext').addEventListener('click', () => inspect(record.ring+1));
  plot.addEventListener('click', event => {
    const svg = plot.querySelector('svg');
    if (!svg) return;
    const pt = new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse());
    const left = Number(svg.dataset.left), right = Number(svg.dataset.right);
    inspect(Math.round((pt.x - left) / (right - left) * (sample.years.length - 1)));
  });
  const wood = $('wood');
  wood.tabIndex = 0;
  wood.setAttribute('role', 'slider');
  wood.setAttribute('aria-valuemin', '1');
  wood.addEventListener('click', event => {
    const rect = wood.getBoundingClientRect();
    const x = (event.clientX - rect.left) * wood.width / rect.width;
    const y = (event.clientY - rect.top) * wood.height / rect.height;
    const ring = WoodPlate.ringAt(wood, x, y);
    if (ring !== null) inspect(ring);
  });
  function ringKeys(event) {
    if (['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) {
      event.preventDefault();
      inspect(event.key === 'Home' ? 0 : event.key === 'End' ? sample.years.length-1
        : record.ring + (event.key === 'ArrowLeft' ? -1 : 1));
    }
  }
  plot.addEventListener('keydown', ringKeys);
  wood.addEventListener('keydown', ringKeys);
  if (overview) {
    const at = event => {
      const rect = overview.getBoundingClientRect();
      return (event.clientX-rect.left) / rect.width * sample.reference.length + sample.firstYear;
    };
    overview.style.touchAction = 'pan-y';
    overview.addEventListener('pointerdown', e => {
      if (!e.isPrimary || e.button !== 0) return;
      const year = at(e), offset = year-record.start;
      const grab = offset >= 0 && offset < sample.years.length ? offset : sample.years.length / 2;
      chartOrigin = { pointer: e.pointerId, grab, x: e.clientX, y: e.clientY,
        start: record.start, specimen: record.id, direction: null };
      overview.setPointerCapture(e.pointerId);
    });
    overview.addEventListener('pointermove', e => {
      if (chartOrigin?.pointer !== e.pointerId) return;
      const dx = Math.abs(e.clientX - chartOrigin.x), dy = Math.abs(e.clientY - chartOrigin.y);
      if (!chartOrigin.direction && Math.max(dx, dy) > 5) {
        chartOrigin.direction = dx > dy ? 'horizontal' : 'vertical';
      }
      if (chartOrigin.direction === 'horizontal' && notebook.place(Math.round(at(e)-chartOrigin.grab))) update();
    });
    overview.addEventListener('pointerup', e => {
      if (chartOrigin?.pointer !== e.pointerId) return;
      const drag = chartOrigin;
      chartOrigin = null;
      if (drag.specimen !== record.id || drag.direction === 'vertical') return;
      notebook.place(Math.round(at(e)-drag.grab));
      if (notebook.current().start !== drag.start) update(true);
    });
    for (const name of ['pointercancel','lostpointercapture']) overview.addEventListener(name, e => {
      if (chartOrigin?.pointer !== e.pointerId) return;
      const drag = chartOrigin;
      chartOrigin = null;
      if (drag.specimen === record.id && drag.direction === 'horizontal' && notebook.place(drag.start)) update();
    });
  }
  $('submit').addEventListener('click', () => {
    if (record.solved) place(sample.answer);
    else { notebook.submit(); update(true); }
  });
  const dialog = $('helpDialog');
  $('help').addEventListener('click', () => dialog.showModal());
  $('closeHelp').addEventListener('click', () => dialog.close());
  $('export').addEventListener('click', () => {
    try {
      const svg = TreeChart.report(sample,record);
      const url = URL.createObjectURL(new Blob([svg],{type:'image/svg+xml;charset=utf-8'}));
      const download = document.createElement('a');
      download.href=url;
      download.download = '同岁线-' + sample.code + '-' + record.start + '.svg';
      document.body.appendChild(download); download.click(); download.remove();
      setTimeout(() => URL.revokeObjectURL(url),60000);
      $('saveState').textContent = '已导出 ' + sample.code + ' 记录' + (storageOK ? '' : ' · 本机存储受限');
    } catch { $('saveState').textContent = '导出未完成，请再试一次。'; }
  });
  window.addEventListener('storage', event => {
    if (!store.handles(event.key)) return;
    const newer = store.load();
    if (!store.readable || newer.invalidSave || newer.serialize() === notebook.serialize()) return;
    chartOrigin = null;
    notebook = newer;
    saveNote = '已同步本机记录';
    storageOK = true;
    update();
  });
  makeButtons();
  arrangeControls();
  narrowLayout.addEventListener('change', arrangeControls);
  update();
  new ResizeObserver(() => {
    const compact = plot.clientWidth < 450;
    if (compact !== compactChart) { compactChart = compact; redrawPlot(); }
  }).observe(plot);
})();
