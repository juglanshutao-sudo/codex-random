(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const base = LoomWeave.presets;
  const palettes = [
    ['#b44e32', '#e9ddc8', '#283b43'],
    ['#333e41', '#d1c7ad', '#86503d'],
    ['#526860', '#e6d6ad', '#ba733d'],
    ['#946b39', '#e2cba7', '#404739'],
  ];
  const descriptions = {
    houndstooth: '深浅各四根纱线交替排列，在两上两下的斜纹里织出鸟足状的折角。',
    herringbone: '经线在半个循环处反转方向，两组错开的斜纹相向交会。',
    diamond: '穿综和踩踏都在折返点换向，斜线在布面合拢成菱形。',
    basket: '相邻两根纱线并作一组，让经纬交错成小方格。',
  };
  const scales = [112, 80, 56, 40, 28],
    key = 'loom-study.workspace.v1';
  const makeSlot = (p, i) => ({ ...p, draft: LoomWeave.makeDraft(p.id), palette: [...palettes[i]] });
  const slots = Object.fromEntries(base.map((p, i) => [p.id, makeSlot(p, i)]));
  let selected = 'houndstooth',
    zoom = window.innerWidth <= 720 ? 2 : 1,
    undo = [],
    prior = '',
    timer = 0;
  let rowCount,
    animation = 0,
    frame = 0,
    saveError = false;
  const item = () => slots[selected];
  const clone = (obj) => JSON.parse(JSON.stringify(obj));
  function notify(message) {
    $('notice').textContent = message;
    clearTimeout(timer);
    timer = setTimeout(() => {
      $('notice').textContent = '';
    }, 4200);
  }
  function save() {
    try {
      localStorage.setItem(key, JSON.stringify({ slots, selected, zoom }));
    } catch {
      if (!saveError) notify('浏览器无法保存进度，可导出 WIF 留存。');
      saveError = true;
    }
  }
  function restore() {
    try {
      const stored = JSON.parse(localStorage.getItem(key));
      if (!stored || !stored.slots) return;
      for (const id of [...base.map((p) => p.id), 'imported']) {
        const s = stored.slots[id];
        if (!s) continue;
        try {
          LoomWeave.exportWIF(s.draft, s.palette);
          if (id === 'imported') {
            slots.imported = { id, zh: String(s.zh || '导入织谱').slice(0, 80), en: 'Imported draft' };
          }
          Object.assign(slots[id], { draft: s.draft, palette: s.palette });
        } catch {
          /* Ignore an unreadable sample while retaining other samples. */
        }
      }
      if (Object.hasOwn(slots, stored.selected)) selected = stored.selected;
      if (Number.isInteger(stored.zoom) && scales[stored.zoom]) zoom = stored.zoom;
    } catch {
      /* Storage is optional in file mode. */
    }
  }
  function draw(canvas, threads, rows) {
    const r = canvas.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const ratio = Math.min(2, window.devicePixelRatio || 1, 1650 / r.width);
    const width = Math.round(r.width * ratio),
      height = Math.round(r.height * ratio);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    LoomTextile.draw(canvas, item().draft, item().palette, { threads, rows });
  }
  function drawMain() {
    draw($('fabric'), scales[zoom], rowCount);
    if ($('preview-dialog').open) draw($('large-fabric'), scales[zoom]);
  }
  function queueDraw() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      drawMain();
    });
  }
  function stop() {
    cancelAnimationFrame(animation);
    animation = 0;
    rowCount = undefined;
    $('replay').setAttribute('aria-pressed', 'false');
    $('replay').querySelector('span').textContent = '逐纬试织';
    $('replay').querySelector('use').setAttribute('href', '#play');
  }
  function replay() {
    if (animation) {
      stop();
      drawMain();
      return;
    }
    const n = Math.ceil(($('fabric').height * scales[zoom]) / $('fabric').width);
    const start = performance.now(),
      perRow = Math.max(40, Math.min(180, 6500 / n));
    $('replay').setAttribute('aria-pressed', 'true');
    $('replay').querySelector('use').setAttribute('href', '#stop');
    function advance(time) {
      const next = Math.min(n, Math.max(0, Math.floor((time - start) / perRow)));
      if (next !== rowCount) {
        rowCount = next;
        $('replay').querySelector('span').textContent = '结束试织 · 第 ' + next + ' 纬';
        drawMain();
      }
      if (next >= n) {
        stop();
        drawMain();
      } else animation = requestAnimationFrame(advance);
    }
    animation = requestAnimationFrame(advance);
  }
  function renderPatterns() {
    const host = $('patterns');
    host.replaceChildren();
    for (const s of Object.values(slots)) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pattern';
      btn.setAttribute('aria-pressed', String(s.id === selected));
      const canvas = document.createElement('canvas');
      canvas.width = 104;
      canvas.height = 88;
      canvas.setAttribute('aria-hidden', 'true');
      LoomTextile.draw(canvas, s.draft, s.palette, { threads: 21 });
      const names = document.createElement('span');
      names.className = 'names';
      const zh = document.createElement('b'),
        en = document.createElement('em');
      zh.textContent = s.zh;
      en.textContent = s.en;
      en.lang = 'en';
      names.append(zh, en);
      const marker = document.createElement('span');
      marker.className = 'marker';
      marker.ariaHidden = 'true';
      btn.append(canvas, names, marker);
      btn.addEventListener('click', () => {
        if (selected === s.id) return;
        selected = s.id;
        stop();
        refresh();
        save();
        host.querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
      });
      host.append(btn);
    }
  }
  function yarns() {
    const host = $('yarns');
    host.replaceChildren();
    item().palette.forEach((color, i) => {
      const label = document.createElement('label');
      label.className = 'yarn';
      const input = document.createElement('input');
      input.type = 'color';
      input.value = color;
      input.setAttribute('aria-label', '调整第 ' + (i + 1) + ' 种纱线颜色');
      const name = document.createElement('span');
      name.textContent = '纱 0' + (i + 1);
      label.title = color;
      label.append(input, name);
      host.append(label);
      input.addEventListener('input', () => {
        item().palette[i] = input.value;
        label.title = input.value;
        stop();
        queueDraw();
      });
      input.addEventListener('change', () => {
        renderPatterns();
        save();
      });
    });
  }
  function updateFloats() {
    const f = LoomWeave.floats(item().draft);
    const format = (n) => (n === 16 ? '∞' : String(n));
    $('floats').textContent = format(f.warp) + ' / ' + format(f.weft);
    $('floats').title = '正面最长浮线，以跨过的纱线根数计。∞ 表示整个循环都未交织。';
  }
  function refresh() {
    const s = item(),
      index = base.findIndex((p) => p.id === selected),
      number = String(index + 1).padStart(2, '0');
    $('title-zh').textContent = s.zh;
    $('title-en').textContent = s.en;
    $('catalog').textContent = index < 0 ? '导入的织物样本' : '织物样本 ' + number + ' / 04';
    $('plate').textContent = index < 0 ? 'LS—WIF' : 'LS—' + number;
    $('description').textContent =
      selected === 'imported'
        ? '这份布样由导入的穿综、系综、踩踏和纱线配色织成。'
        : JSON.stringify(s.draft) === JSON.stringify(LoomWeave.makeDraft(selected))
          ? descriptions[selected]
          : '已按你的织谱重新打样。可逐纬查看经线与纬线的交织顺序。';
    renderPatterns();
    yarns();
    updateFloats();
    updateZoom();
    queueDraw();
  }
  function updateZoom() {
    $('zoom').textContent = +(80 / scales[zoom]).toFixed(1) + '×';
    $('less').disabled = zoom === 0;
    $('more').disabled = zoom === scales.length - 1;
  }
  function scale(step) {
    zoom = Math.max(0, Math.min(scales.length - 1, zoom + step));
    stop();
    updateZoom();
    queueDraw();
    save();
  }
  function showEditor() {
    stop();
    drawMain();
    prior = JSON.stringify(item().draft);
    undo = [];
    $('undo-edit').disabled = true;
    buildEditor();
    $('editor-dialog').showModal();
  }
  function editPreview() {
    LoomTextile.draw($('edit-preview'), item().draft, item().palette, { threads: 20 });
    $('edit-floats').textContent = '经 / 纬浮长　' + $('floats').textContent;
  }
  function recordEdit() {
    undo.push(prior);
    if (undo.length > 100) undo.shift();
    prior = JSON.stringify(item().draft);
    $('undo-edit').disabled = false;
    updateFloats();
    editPreview();
    queueDraw();
    save();
  }
  function buildEditor() {
    $('reset-draft').hidden = selected === 'imported';
    LoomEditor.render($('editor'), item().draft, item().palette, recordEdit);
    editPreview();
  }
  $('reset-draft').addEventListener('click', () => {
    if (selected === 'imported') return;
    const original = LoomWeave.makeDraft(selected);
    if (JSON.stringify(original) === JSON.stringify(item().draft)) return;
    item().draft = original;
    recordEdit();
    buildEditor();
  });
  $('undo-edit').addEventListener('click', () => {
    if (!undo.length) return;
    prior = undo.pop();
    item().draft = JSON.parse(prior);
    $('undo-edit').disabled = !undo.length;
    updateFloats();
    buildEditor();
    queueDraw();
    save();
  });
  function activeSample() {
    return $('case-room').hidden ? item() : LoomRepairUI.current();
  }
  function switchMode(repair) {
    stop();
    $('case-room').hidden = !repair;
    $('studio-room').hidden = repair;
    $('mode-case').setAttribute('aria-pressed', String(repair));
    $('mode-studio').setAttribute('aria-pressed', String(!repair));
    if (repair) LoomRepairUI.refresh();
    else queueDraw();
  }
  $('mode-case').onclick = () => switchMode(true);
  $('mode-studio').onclick = () => switchMode(false);
  function download(blob, ext, sample) {
    const url = URL.createObjectURL(blob),
      a = document.createElement('a');
    a.href = url;
    a.download =
      (sample.zh.replace(/[<>:"/\\|?*\u0000-\u001F]/g, '_').slice(0, 64) || '织物样本') + '.' + ext;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  $('export-wif').addEventListener('click', () => {
    const sample = activeSample();
    const data = LoomWeave.exportWIF(sample.draft, sample.palette, sample.zh);
    download(new Blob([data], { type: 'text/plain;charset=utf-8' }), 'wif', sample);
    $('export-dialog').close();
    notify('织谱文件已生成。');
  });
  $('export-png').addEventListener('click', async () => {
    const sample = activeSample();
    const btn = $('export-png');
    btn.disabled = true;
    try {
      await new Promise((resolve) => setTimeout(resolve, 30));
      const canvas = document.createElement('canvas');
      canvas.width = 2048;
      canvas.height = 1536;
      LoomTextile.draw(canvas, sample.draft, sample.palette, {
        threads: $('case-room').hidden ? scales[zoom] : 56,
      });
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
      if (!blob) throw Error('浏览器未能生成图像。');
      download(blob, 'png', sample);
      $('export-dialog').close();
      notify('2048 × 1536 布样已生成。');
    } catch (error) {
      $('export-dialog').close();
      notify(error.message);
    } finally {
      btn.disabled = false;
    }
  });
  $('file').addEventListener('change', async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    try {
      if (file.size > 262144) throw Error('织谱超过 256 KB，请使用单循环 WIF。');
      const { draft, palette, name } = LoomWeave.importWIF(await file.text());
      slots.imported = {
        id: 'imported',
        zh: String(name || file.name).slice(0, 80),
        en: 'Imported draft',
        draft: clone(draft),
        palette: [...palette],
      };
      selected = 'imported';
      switchMode(false);
      refresh();
      save();
      notify('织谱已载入。');
    } catch (error) {
      notify('导入失败。' + error.message);
    }
    event.target.value = '';
  });
  $('edit').onclick = showEditor;
  $('mobile-edit').onclick = showEditor;
  $('editor-dialog').addEventListener('close', refresh);
  $('export-open').onclick = () => $('export-dialog').showModal();
  $('import-open').onclick = () => $('file').click();
  $('expand-view').onclick = () => {
    stop();
    $('preview-name').textContent = item().zh;
    $('preview-dialog').showModal();
    drawMain();
  };
  $('less').onclick = () => scale(-1);
  $('more').onclick = () => scale(1);
  $('replay').onclick = replay;
  for (const btn of document.querySelectorAll('[data-close]'))
    btn.onclick = () => btn.closest('dialog').close();
  window.addEventListener('resize', () => {
    stop();
    queueDraw();
  });
  restore();
  LoomRepairUI.start();
  refresh();
  stop();
})();
