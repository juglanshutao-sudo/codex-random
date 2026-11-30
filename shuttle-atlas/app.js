(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const storageKey = 'shuttle-atlas:studio:v1';
  const copy = value => JSON.parse(JSON.stringify(value));
  const indexText = index => String(index + 1).padStart(2, '0');
  const presets = Loom.PRESETS;
  const entries = presets.map(preset => ({...preset, draft: copy(preset.draft)}));
  const undoStacks = new Map();
  let current = entries[0];
  let mode = 'cloth';
  const zooms = [0.75, 1, 1.5, 2, 3];
  let zoom = 1;
  let saveText = '本机草稿';
  let timer;
  let frame;
  let initialMessage = '';

  function notice(message) {
    el('toast').textContent = message;
    clearTimeout(timer);
    timer = setTimeout(() => { el('toast').textContent = ''; }, 4000);
  }

  function load() {
    try {
      const raw = localStorage.getItem(storageKey);
      if (!raw) return;
      const data = JSON.parse(raw);
      if (data.version !== 1 || !Array.isArray(data.samples)) return;
      mergeSamples(data.samples);
      current = entries.find(entry => entry.id === data.active) || current;
      saveText = '已存于本机';
    } catch (_) {
      saveText = '仅此会话';
      initialMessage = '未能读取本机工作区。可用 WIF 备份当前设计。';
    }
  }

  function mergeSamples(samples) {
    let changed = false;
    for (const sample of samples) {
      if (!sample || !Loom.validateDraft(sample.draft)) continue;
      const entry = entries.find(item => item.id === sample.id);
      if (entry && JSON.stringify(entry.draft) !== JSON.stringify(sample.draft)) {
        entry.draft = sample.draft;
        undoStacks.delete(entry.id);
        changed = true;
      } else if (!entry && typeof sample.id === 'string' && /^import-[a-z0-9-]+$/.test(sample.id) && typeof sample.title === 'string') {
        entries.push(imported(sample.id, sample.title, sample.draft));
        changed = true;
      }
    }
    return changed;
  }

  function save(edited = false) {
    try {
      const raw = localStorage.getItem(storageKey);
      let previous;
      try { previous = JSON.parse(raw); } catch (_) { /* Recover by saving a fresh workspace. */ }
      const saved = new Map();
      if (previous?.version === 1 && Array.isArray(previous.samples)) {
        for (const sample of previous.samples) {
          if (sample && typeof sample.id === 'string' && Loom.validateDraft(sample.draft)) saved.set(sample.id,sample);
        }
      }
      for (const {id,title,draft} of entries) {
        if (!saved.has(id) || (edited && id === current.id)) saved.set(id,{id,title,draft});
      }
      localStorage.setItem(storageKey,JSON.stringify({version:1, active:current.id, samples:[...saved.values()]}));
      saveText = '已存于本机';
    } catch (_) {
      saveText = '仅此会话';
      notice('浏览器未能保存本次修改。请导出 WIF 备份织谱。');
    }
    el('save-state').textContent = saveText;
  }

  function imported(id, title, draft) {
    return {id, title: title.trim().slice(0,100) || '导入样布', english:'Imported draft', draft,
      description:'这块样布来自导入的 WIF。穿综、踩踏顺序和纱线色彩均取自织谱。'};
  }

  function history() {
    if (!undoStacks.has(current.id)) undoStacks.set(current.id,{back:[], forward:[]});
    return undoStacks.get(current.id);
  }

  function paintMini(canvas, draft, columns) {
    Cloth.paint(canvas,draft,{columns,mode:'cloth',fringe:false});
  }

  function refreshTile(entry) {
    const button = document.getElementById('tile-' + entry.id);
    paintMini(button.querySelector('canvas'),entry.draft,24);
  }

  function buildLibrary() {
    const catalog = el('catalog');
    catalog.replaceChildren();
    catalog.classList.toggle('extended',entries.length > presets.length);
    entries.forEach((entry,index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.id = 'tile-' + entry.id;
      button.className = 'catalog-item';
      button.setAttribute('aria-label','选择' + entry.title);
      // All variable labels from imported files are assigned as text.
      button.innerHTML = '<span class="item-no"></span><canvas width="96" height="72" aria-hidden="true"></canvas><span class="item-text"><b class="item-title"></b><span class="item-en" lang="en"></span></span><svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg>';
      button.querySelector('.item-no').textContent = indexText(index);
      button.querySelector('.item-title').textContent = entry.title;
      button.querySelector('.item-en').textContent = entry.english;
      button.addEventListener('click',() => select(entry));
      catalog.append(button);
      refreshTile(entry);
    });
    el('catalog-count').textContent = '01 — ' + indexText(entries.length - 1);
  }

  function select(entry) {
    if (entry === current) return;
    current = entry;
    save();
    render();
  }

  function paintPreview() {
    const canvas = el('fabric');
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const backingRatio = Math.min(devicePixelRatio || 1, 1.65, 1320 / w);
    canvas.width = Math.round(w * backingRatio);
    canvas.height = Math.round(h * backingRatio);
    const columns = Math.round(64 / zooms[zoom]);
    Cloth.paint(canvas,current.draft,{columns,mode,fringe:mode === 'cloth'});
    // Scale the eight-end rule to the yarn pitch of the same drawdown.
    const margin = mode === 'cloth' ? Math.min(w * .042, h * .056, w / columns * 1.85) : 0;
    el('ruler-ticks').style.width = (w - 2 * margin) * 8 / columns + 'px';
    el('ruler-title').textContent = '8 根经线';
  }

  function schedulePreview() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(paintPreview);
  }

  function renderViewer() {
    const cloth = mode === 'cloth';
    el('board').classList.toggle('diagram',!cloth);
    el('cloth-mode').setAttribute('aria-pressed',String(cloth));
    el('structure-mode').setAttribute('aria-pressed',String(!cloth));
    el('structure-key').hidden = cloth;
    el('face-label').textContent = cloth ? '织物正面' : '组织意匠图';
    el('fabric').setAttribute('aria-label',current.title + (cloth ? '，纱线交织预览' : '，深色经面和浅色纬面的交织图'));
    el('zoom-label').textContent = zooms[zoom] + '×';
    el('zoom-in').disabled = zoom === zooms.length - 1;
    el('zoom-out').disabled = zoom === 0;
    schedulePreview();
  }

  function render() {
    const index = entries.indexOf(current);
    const draft = current.draft;
    el('folio-id').textContent = '样布 ' + indexText(index);
    el('sample-name').textContent = current.title;
    el('sample-en').textContent = current.english;
    for (const entry of entries) el('tile-' + entry.id).setAttribute('aria-pressed',String(entry === current));
    const base = presets.find(preset => preset.id === current.id);
    const changed = base && JSON.stringify(base.draft) !== JSON.stringify(draft);
    el('restore').hidden = !changed;
    el('description').textContent = (changed ? '原样说明：' : '') + current.description;
    el('repeat').textContent = draft.threading.length + ' 经 × ' + draft.treadling.length + ' 纬';
    const stats = Loom.stats(draft);
    const floatText = (n,unit) => n === Infinity ? '∞ · 整个循环' : n + ' ' + unit;
    el('warp-float').textContent = floatText(stats.warpFloat,'纬');
    el('weft-float').textContent = floatText(stats.weftFloat,'经');
    el('undo').disabled = !history().back.length;
    el('redo').disabled = !history().forward.length;
    el('save-state').textContent = saveText;
    editor.render(draft);
    paintMini(el('editor-swatch'),draft,26);
    renderViewer();
  }

  function applyDraft(draft) {
    current.draft = draft;
    refreshTile(current);
    save(true);
    render();
  }

  function edit(draft) {
    if (!Loom.validateDraft(draft)) return;
    const {back,forward} = history();
    back.push(current.draft);
    if (back.length > 100) back.shift();
    forward.length = 0;
    applyDraft(draft);
  }

  function travel(redo) {
    const {back,forward} = history();
    const source = redo ? forward : back;
    if (!source.length) return;
    (redo ? back : forward).push(current.draft);
    applyDraft(source.pop());
  }

  function download(blob, extension, title = current.title) {
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.href = url;
    link.download = (title.replace(/[\\/:*?"<>|\x00-\x1f]/g,'_') || '样布') + '.' + extension;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url),30000);
    el('exporter').close();
  }

  async function importFile(file) {
    if (!file) return;
    try {
      if (file.size > 1024 * 1024) throw new Error('请选择小于 1 MB 的 WIF 织谱。');
      const {draft,title} = Loom.fromWIF(await file.text());
      const entry = imported('import-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2,8),title,draft);
      entries.push(entry);
      buildLibrary();
      select(entry);
      el('tile-' + entry.id).scrollIntoView({block:'nearest'});
      notice('已导入「' + entry.title + '」。');
    } catch (error) {
      notice(error.message || '读取织谱失败，请检查 WIF 文件。');
    }
  }

  const editor = DraftEditor.mount(el('editor'),{onChange:edit,onNotice:notice});
  el('detail-open').onclick = () => {
    el('detail-name').textContent = current.title + ' · 织物细节';
    Cloth.paint(el('detail-fabric'),current.draft,{columns:28,mode:'cloth',fringe:false});
    el('detail').showModal();
  };
  el('restore').onclick = () => {
    const base = presets.find(preset => preset.id === current.id);
    if (base) { edit(copy(base.draft)); el('undo').focus({preventScroll:true}); notice('已恢复原样，可撤销。'); }
  };
  el('cloth-mode').onclick = () => { mode = 'cloth'; renderViewer(); };
  el('structure-mode').onclick = () => { mode = 'structure'; renderViewer(); };
  el('zoom-in').onclick = () => { zoom++; renderViewer(); };
  el('zoom-out').onclick = () => { zoom--; renderViewer(); };
  el('undo').onclick = () => travel(false);
  el('redo').onclick = () => travel(true);
  document.addEventListener('keydown',event => {
    if (event.defaultPrevented || document.querySelector('dialog[open]') || event.target.matches('input,textarea,[contenteditable=true]')) return;
    if (!event.ctrlKey && !event.metaKey) return;
    const key = event.key.toLowerCase();
    if (key === 'z' || key === 'y') {
      event.preventDefault();
      travel(key === 'y' || event.shiftKey);
    }
  });

  for (const dialog of document.querySelectorAll('dialog')) {
    dialog.querySelector('.x').onclick = () => dialog.close();
    dialog.addEventListener('click',event => {
      if (event.target !== dialog) return;
      const box = dialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
    });
  }
  el('guide-open').onclick = () => el('guide').showModal();
  el('export-open').onclick = () => {
    el('export-caption').textContent = current.title + ' · ' + el('repeat').textContent;
    el('exporter').showModal();
  };
  el('import-open').onclick = () => el('wif-file').click();
  el('wif-file').onchange = event => {
    const file = event.target.files[0];
    event.target.value = '';
    importFile(file);
  };
  el('wif').onclick = () => download(new Blob([Loom.toWIF(current.draft,current.title)],{type:'text/plain;charset=utf-8'}),'wif');
  el('png').onclick = async () => {
    const {title,draft} = current;
    const columns = Math.round(64 / zooms[zoom]);
    const button = el('png');
    button.disabled = true;
    try {
      await new Promise(resolve => setTimeout(resolve,30));
      const canvas = document.createElement('canvas');
      canvas.width = 1600; canvas.height = 1200;
      Cloth.paint(canvas,draft,{columns,mode:'cloth',fringe:false});
      const blob = await new Promise(resolve => canvas.toBlob(resolve,'image/png'));
      if (!blob) throw new Error('PNG 编码失败。');
      download(blob,'png',title);
    } catch (error) {
      el('exporter').close();
      notice(error.message || '导出 PNG 失败。');
    } finally {
      button.disabled = false;
    }
  };

  window.addEventListener('storage',event => {
    if (event.key !== storageKey || !event.newValue) return;
    try {
      const data = JSON.parse(event.newValue);
      if (data.version === 1 && Array.isArray(data.samples) && mergeSamples(data.samples)) {
        buildLibrary();
        render();
      }
    } catch (_) { /* Keep the current session if another tab wrote invalid data. */ }
  });

  load();
  buildLibrary();
  render();
  new ResizeObserver(schedulePreview).observe(el('fabric'));
  if (initialMessage) notice(initialMessage);
})();
