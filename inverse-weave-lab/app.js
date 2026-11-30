(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const shapes = {
    book: '<path d="M3 5.5c3-.9 5.5-.4 8 1.3v13c-2.5-1.9-5-2.2-8-1.5zM21 5.5c-3-.9-5.5-.4-8 1.3v13c2.5-1.9 5-2.2 8-1.5z"/>',
    download: '<path d="M12 3v11m-4-4 4 4 4-4M4 15v5h16v-5"/>',
    upload: '<path d="M12 16V5m-4 4 4-4 4 4M4 16v4h16v-4"/>',
    fabric: '<path d="m4 9 5-5m-5 11L15 4M5 20 20 5M11 20l9-9m-3 9 3-3M4 5l15 15M4 12l8 8M11 4l9 9"/>',
    grid: '<rect x="3.5" y="3.5" width="17" height="17" rx="1"/><path d="M9 4v16m6-16v16M4 9h16M4 15h16"/>',
    minus: '<path d="M5 12h14"/>', plus: '<path d="M5 12h14M12 5v14"/>',
    undo: '<path d="M8 5 3 10l5 5m-4.5-5H14a6 6 0 0 1 0 12" transform="translate(0 -2)"/>',
    redo: '<path d="m16 5 5 5-5 5m4.5-5H10a6 6 0 0 0 0 12" transform="translate(0 -2)"/>',
    swap: '<path d="M3 8h17m-4-4 4 4-4 4M21 16H4m4-4-4 4 4 4"/>',
    x: '<path d="m6 6 12 12m0-12L6 18"/>',
    check: '<path d="m5 12 4 4 10-10"/>',
    inverse: '<rect x="2" y="3" width="13" height="13" rx="1"/><path d="M6.5 3v13m4-13v13M2 7.5h13M2 12h13M10 20h10m-4-4 4 4-4 3"/>',
    file: '<path d="M5 3h9l5 5v13H5zM14 3v6h5M8 13h8m-8 4h6"/>'
  };
  function icon(name) {
    return '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + shapes[name] + '</svg>';
  }
  document.querySelectorAll('[data-i]').forEach(node => { node.outerHTML = icon(node.dataset.i); });
  const storeKey = 'shuttle-loom.draft.v1';
  const first = Loom.presets[0];
  let state = { source: first.id, draft: Loom.clone(first.draft) };
  const undoStack = [];
  const redoStack = [];
  let zoomIndex = 0;
  let diagram = false;
  let probe = null;
  let saveNotice = '';
  let noticeTimer;
  const zooms = [1, 1.5, 2];
  const cloth = byId('cloth');
  const sampleViews = [];
  const editor = DraftEditor.mount(byId('draft-editor'), draft => commit({ ...state, draft }));
  const inverse = InverseEditor.mount(byId('inverse-dialog'), draft => commit({ source: 'inverse', draft }));
  byId('inverse-open').onclick = byId('mobile-inverse-open').onclick = () => inverse.open(state.draft);
  try {
    const raw = localStorage.getItem(storeKey);
    if (raw) {
      const saved = JSON.parse(raw);
      if (saved && Loom.validate(saved.draft)) {
        state = { source: (saved.source === 'inverse' || Loom.presets.some(p => p.id === saved.source)) ? saved.source : null, draft: saved.draft };
        saveNotice = '已恢复本机织谱';
      } else { saveNotice = '已载入默认织样'; }
    }
  } catch { saveNotice = '可导出 WIF 留存'; }

  function announce(message) {
    byId('toast').textContent = message;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { byId('toast').textContent = ''; }, 3800);
  }
  function save() {
    try {
      localStorage.setItem(storeKey, JSON.stringify(state));
      saveNotice = '已保存到此浏览器';
    } catch {
      saveNotice = '本机保存不可用，请导出 WIF';
    }
  }
  function commit(next) {
    if (!Loom.validate(next.draft) || JSON.stringify(next) === JSON.stringify(state)) return;
    undoStack.push(state);
    if (undoStack.length > 100) undoStack.shift();
    redoStack.length = 0;
    state = next;
    probe = null;
    save();
    update();
  }
  function travel(from, to) {
    if (!from.length) return;
    to.push(state);
    state = from.pop();
    probe = null;
    save();
    update();
  }
  function editFields(fields) {
    commit({ ...state, draft: { ...state.draft, ...fields } });
  }
  function sizeToElement(canvas) {
    const box = canvas.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(box.width * ratio);
    const h = Math.round(box.height * ratio);
    if (!w || !h) return false;
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    return true;
  }
  let paintRequest = 0;
  function paint() {
    paintRequest = 0;
    if (sizeToElement(cloth)) {
      Fabric.drawSample(cloth, state.draft, { zoom: zooms[zoomIndex], diagram });
      if (diagram && probe) markProbe();
    }
    for (const view of sampleViews) {
      if (!sizeToElement(view.canvas)) continue;
      const key = view.canvas.width + 'x' + view.canvas.height;
      if (view.size === key) continue;
      Fabric.drawSample(view.canvas, view.preset.draft, { thumbnail: true });
      view.size = key;
    }
  }
  function requestPaint() {
    if (!paintRequest) paintRequest = requestAnimationFrame(paint);
  }
  for (const [i, preset] of Loom.presets.entries()) {
    const button = document.createElement('button');
    const seq = String(i + 1).padStart(2, '0');
    button.className = 'sample';
    button.setAttribute('aria-label', '载入' + preset.draft.name);
    button.innerHTML = '<span class="sample-art"><canvas aria-hidden="true"></canvas><span class="sample-check">' +
      icon('check') + '</span></span><span class="sample-caption"><span class="sample-num">' + seq + '</span><span></span></span>';
    button.querySelector('.sample-caption > span:last-child').textContent = preset.draft.name;
    button.addEventListener('click', () => {
      commit({ source: preset.id, draft: Loom.clone(preset.draft) });
      if (cloth.getBoundingClientRect().bottom < 0) byId('workbench').scrollIntoView({ block: 'start' });
    });
    byId('samples').append(button);
    sampleViews.push({ preset, canvas: button.querySelector('canvas'), button });
  }
  function floatText(value) { return Number.isFinite(value) ? value + ' 格' : '无交织'; }
  function update() {
    const draft = state.draft;
    const index = Loom.presets.findIndex(preset => preset.id === state.source);
    const preset = Loom.presets[index];
    const modified = preset && JSON.stringify(preset.draft) !== JSON.stringify(draft);
    byId('sheet-code').textContent = preset
      ? '织样 ' + String(index + 1).padStart(2, '0') + ' / ' + String(Loom.presets.length).padStart(2, '0') + (modified ? ' · 已调整' : '')
      : state.source === 'inverse' ? '反推织样 · 四综织谱' : '导入织样 · WIF';
    byId('draft-name').textContent = draft.name;
    byId('draft-en').textContent = preset?.english || (state.source === 'inverse' ? 'Inverse Draft' : '');
    byId('undo').disabled = !undoStack.length;
    byId('redo').disabled = !redoStack.length;
    byId('repeat-value').textContent = draft.threading.length + ' 经 × ' + draft.treadling.length + ' 纬';
    const stats = Loom.analyze(draft);
    byId('warp-float').textContent = floatText(stats.warpFloat);
    byId('weft-float').textContent = floatText(stats.weftFloat);
    byId('warp-share').textContent = Math.round(stats.warpShare * 100) + '%';
    for (const role of ['warp', 'weft']) {
      byId(role).value = draft[role];
      byId(role + '-hex').textContent = draft[role].toUpperCase();
      byId(role + '-chip').style.backgroundColor = draft[role];
    }
    for (const view of sampleViews) view.button.setAttribute('aria-pressed', String(view.preset.id === state.source));
    byId('save-state').textContent = saveNotice;
    editor.render(draft);
    updateView();
  }
  function updateView() {
    byId('cloth-mode').setAttribute('aria-pressed', String(!diagram));
    byId('grid-mode').setAttribute('aria-pressed', String(diagram));
    byId('zoom-value').textContent = Math.round(100 * zooms[zoomIndex]) + '%';
    byId('zoom-out').disabled = zoomIndex === 0;
    byId('zoom-in').disabled = zoomIndex === zooms.length - 1;
    cloth.setAttribute('aria-label', state.draft.name + (diagram ? '的经纬组织图' : '的模拟布样'));
    cloth.classList.toggle('probe', diagram);
    cloth.tabIndex = diagram ? 0 : -1;
    cloth.setAttribute('role', diagram ? 'button' : 'img');
    byId('probe-note').hidden = !diagram;
    if (diagram) cloth.setAttribute('aria-describedby', 'probe-hint');
    else cloth.removeAttribute('aria-describedby');
    showProbeText();
    requestPaint();
  }
  function showProbeText() {
    const d = state.draft;
    if (!diagram || !probe) {
      byId('probe-result').textContent = '';
      return;
    }
    const end = probe.x % d.threading.length;
    const pick = probe.y % d.treadling.length;
    const face = Loom.warpOnTop(d, end, pick) ? '经线在上' : '纬线在上';
    byId('probe-result').textContent = '循环内经 ' + (end + 1) + ' × 纬 ' + (pick + 1) + ' · ' + face
      + ' · 踏板 ' + (d.treadling[pick] + 1) + ' / 综框 ' + (d.threading[end] + 1);
  }
  function markProbe() {
    const g = Fabric.diagramLayout(cloth, state.draft, zooms[zoomIndex]);
    if (probe.x >= g.columns || probe.y >= g.rows) return;
    const ctx = cloth.getContext('2d');
    const w = g.width / g.columns;
    const h = g.height / g.rows;
    const x = g.x + probe.x * w;
    const y = g.y + probe.y * h;
    ctx.save();
    ctx.strokeStyle = '#fffaf2';
    ctx.lineWidth = Math.min(w / 3, 5);
    ctx.strokeRect(x, y, w, h);
    ctx.strokeStyle = '#963c18';
    ctx.lineWidth = Math.min(w / 5, 2.5);
    ctx.strokeRect(x, y, w, h);
    ctx.restore();
  }
  function revealProbe() {
    const d = state.draft;
    editor.revealTie(d.treadling[probe.y % d.treadling.length], d.threading[probe.x % d.threading.length]);
    showProbeText();
    requestPaint();
  }
  cloth.addEventListener('click', event => {
    if (!diagram) return;
    const g = Fabric.diagramLayout(cloth, state.draft, zooms[zoomIndex]);
    const r = cloth.getBoundingClientRect();
    const px = (event.clientX - r.left) * cloth.width / r.width;
    const py = (event.clientY - r.top) * cloth.height / r.height;
    const x = Math.floor((px - g.x) / g.width * g.columns);
    const y = Math.floor((py - g.y) / g.height * g.rows);
    if (x < 0 || x >= g.columns || y < 0 || y >= g.rows) return;
    probe = { x, y };
    revealProbe();
  });
  cloth.addEventListener('keydown', event => {
    if (!diagram) return;
    const moves = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if (!Object.hasOwn(moves, event.key) && event.key !== 'Enter' && event.key !== ' ') return;
    event.preventDefault();
    const g = Fabric.diagramLayout(cloth, state.draft, zooms[zoomIndex]);
    const cw = g.width / g.columns;
    const ch = g.height / g.rows;
    // Keep keyboard-selected cell centres inside the canvas at macro zoom.
    const left = Math.max(0, Math.ceil(-g.x / cw - .5));
    const right = Math.min(g.columns - 1, Math.floor((cloth.width - g.x) / cw - .5));
    const top = Math.max(0, Math.ceil(-g.y / ch - .5));
    const bottom = Math.min(g.rows - 1, Math.floor((cloth.height - g.y) / ch - .5));
    const [dx, dy] = moves[event.key] || [0, 0];
    probe = {
      x: Math.max(left, Math.min(right, (probe?.x ?? left) + dx)),
      y: Math.max(top, Math.min(bottom, (probe?.y ?? top) + dy))
    };
    if (event.key === 'Enter' || event.key === ' ') revealProbe();
    else { showProbeText(); requestPaint(); }
  });
  byId('cloth-mode').onclick = () => { diagram = false; probe = null; updateView(); };
  byId('grid-mode').onclick = () => { diagram = true; updateView(); };
  byId('zoom-out').onclick = () => { zoomIndex = Math.max(0, zoomIndex - 1); probe = null; updateView(); };
  byId('zoom-in').onclick = () => { zoomIndex = Math.min(zooms.length - 1, zoomIndex + 1); probe = null; updateView(); };
  byId('swap').onclick = () => editFields({ warp: state.draft.weft, weft: state.draft.warp });
  for (const role of ['warp', 'weft']) byId(role).onchange = event => editFields({ [role]: event.target.value });
  byId('undo').onclick = () => travel(undoStack, redoStack);
  byId('redo').onclick = () => travel(redoStack, undoStack);
  document.addEventListener('keydown', event => {
    if (!(event.metaKey || event.ctrlKey) || event.altKey || document.querySelector('dialog[open]') || event.target.matches('input, textarea, [contenteditable]')) return;
    const key = event.key.toLowerCase();
    if (key === 'z' || key === 'y') {
      event.preventDefault();
      if (key === 'y' || event.shiftKey) travel(redoStack, undoStack);
      else travel(undoStack, redoStack);
    }
  });
  const guide = byId('guide-dialog');
  const exporting = byId('export-dialog');
  byId('guide-open').onclick = () => guide.showModal();
  byId('export-open').onclick = () => {
    byId('export-name').value = state.draft.name;
    byId('export-name').setCustomValidity('');
    exporting.showModal();
  };
  for (const modal of [guide, exporting]) {
    modal.querySelector('.close').onclick = () => modal.close();
    modal.addEventListener('click', event => {
      const r = modal.getBoundingClientRect();
      if (event.target === modal && (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom)) modal.close();
    });
  }
  function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  byId('export-name').oninput = event => event.target.setCustomValidity('');
  async function exportDraft(type) {
    const field = byId('export-name');
    const name = field.value.trim();
    const draft = { ...state.draft, name };
    if (!Loom.validate(draft)) {
      field.setCustomValidity('请输入 1 至 40 个可显示的字符。');
      field.reportValidity();
      return;
    }
    const filename = name.replace(/[<>:"/\\|?*]/g, '_').replace(/[. ]+$/, '') || '织样';
    try {
      if (type === 'wif') {
        download(new Blob([Wif.stringify(draft)], { type: 'text/plain;charset=utf-8' }), filename + '.wif');
      } else {
        const canvas = document.createElement('canvas');
        const cols = draft.threading.length;
        const rows = draft.treadling.length;
        const cell = Math.min(72, Math.max(12, Math.floor(1400 / Math.max(cols, rows))));
        canvas.width = type === 'diagram' ? cols * cell : 1536;
        canvas.height = type === 'diagram' ? rows * cell : 1536;
        Fabric.drawTile(canvas, draft, { diagram: type === 'diagram' });
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
        if (!blob) throw new Error('浏览器未能编码 PNG，请再试一次。');
        download(blob, filename + (type === 'diagram' ? '-组织图.png' : '-布样.png'));
      }
      exporting.close();
      announce('已生成' + (type === 'wif' ? '可编辑织谱' : ' PNG 图像'));
    } catch (error) {
      field.setCustomValidity(error.message || '导出失败，请再试一次。');
      field.reportValidity();
    }
  }
  document.querySelectorAll('[data-export]').forEach(button => { button.onclick = () => exportDraft(button.dataset.export); });
  const fileInput = byId('import-file');
  byId('import-open').onclick = () => fileInput.click();
  fileInput.onchange = async () => {
    const file = fileInput.files[0];
    if (!file) return;
    try {
      if (file.size > 1024 * 1024) throw new Error('文件超过 1 MiB，请导入单个循环的短织谱。');
      const draft = Wif.parse(await file.text());
      commit({ source: null, draft });
      announce('已载入「' + draft.name + '」');
      byId('workbench').scrollIntoView({ block: 'start' });
    } catch (error) {
      announce(error.message || '无法读取织谱文件。');
    } finally {
      fileInput.value = '';
    }
  };
  update();
  if (typeof ResizeObserver !== 'undefined') {
    const observer = new ResizeObserver(requestPaint);
    observer.observe(cloth);
    for (const item of sampleViews) observer.observe(item.canvas);
  }
  window.addEventListener('resize', requestPaint);
})();
