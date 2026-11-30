(() => {
  'use strict';

  const {presets, clone, validate, isWarpUp, stats, toWIF} = window.LoomEngine;
  const $ = selector => document.querySelector(selector);
  const all = selector => [...document.querySelectorAll(selector)];
  const byId = id => presets.find(preset => preset.id === id);
  const workKey = 'shuttle-works.work.v1';
  const bookPrefix = 'shuttle-works.sample.v1.';
  let noticeTimer;
  let drawFrame;
  let deleting = null;
  let pendingEntry = null;
  let currentView = 'studio';

  function notify(message) {
    clearTimeout(noticeTimer);
    $('#notice').textContent = message;
    noticeTimer = setTimeout(() => { $('#notice').textContent = ''; }, 4400);
  }

  function read(key) {
    try { return JSON.parse(localStorage.getItem(key)); }
    catch { return null; }
  }

  function write(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; }
    catch { return false; }
  }

  function sampleNumber(preset) {
    return String(presets.indexOf(preset) + 1).padStart(2, '0');
  }

  function getRecord(preset) {
    const item = read(workKey + '.' + preset.id);
    if (item && validate(item.draft) && typeof item.name === 'string') {
      return {name: item.name.trim().slice(0, 40) || preset.name, draft: clone(item.draft)};
    }
    return {name: preset.name, draft: clone(preset.draft)};
  }

  const savedWork = read(workKey);
  const workspace = {};
  const baseline = {};
  for (const preset of presets) {
    workspace[preset.id] = getRecord(preset);
    baseline[preset.id] = JSON.stringify(workspace[preset.id]);
  }
  let active = byId(savedWork?.active) || presets[0];
  let reverse = savedWork?.reverse === true;
  let zoom = [1, 2, 4].includes(savedWork?.zoom) ? savedWork.zoom : 1;
  const work = () => workspace[active.id];

  function readBook() {
    const entries = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (!key?.startsWith(bookPrefix)) continue;
        const item = read(key);
        if (item && key === bookPrefix + item.id && typeof item.name === 'string' &&
            typeof item.date === 'string' && byId(item.presetId) && validate(item.draft)) entries.push(item);
      }
    } catch { /* Reading files in a privacy-restricted browser can disable storage. */ }
    return entries.sort((a, b) => b.date.localeCompare(a.date));
  }
  let book = readBook();

  function saveWork(draftChanged = false) {
    if (draftChanged) {
      const disk = getRecord(active);
      const diskVersion = JSON.stringify(disk);
      const localVersion = JSON.stringify(work());
      if (diskVersion !== baseline[active.id] && diskVersion !== localVersion) {
        if (!archive(disk.name + ' · 另一窗口', active.id, disk.draft)) {
          notify('另一窗口也修改了这块样布。请导出当前图纸，两个版本均已保留在各自窗口。');
          return;
        }
        notify('另一窗口的版本已收入样布册。');
      }
      if (write(workKey + '.' + active.id, work())) baseline[active.id] = localVersion;
      else return notify('当前浏览器无法保存工作稿，可导出 WIF 留存图纸。');
    }
    if (!write(workKey, {active: active.id, reverse, zoom})) {
      notify('当前浏览器无法保存进度，可导出 WIF 留存图纸。');
    }
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function sizeCanvas(canvas, maxWidth = 1500) {
    // The specimen is tilted. Layout dimensions preserve its unrotated aspect ratio.
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return false;
    const ratio = Math.min(window.devicePixelRatio || 1, 2, maxWidth / w);
    const width = Math.max(1, Math.round(w * ratio)), height = Math.max(1, Math.round(h * ratio));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    return true;
  }

  function paint(canvas, draft, options = {}, maxWidth) {
    if (sizeCanvas(canvas, maxWidth)) window.LoomCloth.render(canvas, draft, options);
  }

  function paintStructure() {
    const canvas = $('#structure');
    const ctx = canvas.getContext('2d');
    const cell = 12;
    for (let y = 0; y < canvas.height / cell; y++) {
      for (let x = 0; x < canvas.width / cell; x++) {
        ctx.fillStyle = isWarpUp(work().draft, x, y) ? '#42473c' : '#eee9d9';
        ctx.fillRect(x * cell, y * cell, cell, cell);
        ctx.fillStyle = '#c8c4b6';
        ctx.fillRect(x * cell, y * cell, 1, cell);
        ctx.fillRect(x * cell, y * cell, cell, 1);
      }
    }
  }

  const visibleThumbnails = new Set();
  const thumbnailDrafts = new WeakMap();
  const thumbnailObserver = new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (isIntersecting) visibleThumbnails.add(target);
      else {
        visibleThumbnails.delete(target);
        target.width = target.height = 1;
      }
    }
    if (currentView === 'library') paintView();
  }, {rootMargin: '100px'});

  function paintView() {
    cancelAnimationFrame(drawFrame);
    drawFrame = requestAnimationFrame(() => {
      if (currentView === 'studio') {
        paint($('#cloth'), work().draft, {zoom, reverse});
        for (const canvas of all('#presets canvas')) {
          paint(canvas, workspace[canvas.dataset.preset].draft, {edge: false}, 200);
        }
      } else if (currentView === 'library') {
        for (const canvas of visibleThumbnails) {
          paint(canvas, thumbnailDrafts.get(canvas), {edge: false}, 600);
        }
      }
    });
  }

  function setDraft(draft) {
    if (!validate(draft)) return;
    work().draft = clone(draft);
    saveWork(true);
    syncStudio();
  }

  function buildPresets() {
    for (const preset of presets) {
      const button = element('button', 'preset');
      button.dataset.preset = preset.id;
      const frame = element('span', 'thumb-frame');
      const canvas = element('canvas');
      canvas.dataset.preset = preset.id;
      canvas.setAttribute('aria-hidden', 'true');
      frame.append(canvas);
      button.append(frame, element('span', '', preset.name));
      button.addEventListener('click', () => {
        active = preset;
        saveWork();
        syncStudio();
      });
      $('#presets').append(button);
    }
  }

  function buildColors() {
    for (const [axis, label, en] of [['warp', '经纱', 'WARP'], ['weft', '纬纱', 'WEFT']]) {
      const row = element('div', 'yarn-row');
      row.append(element('span', '', label));
      for (let i = 0; i < 4; i++) {
        const chip = element('label');
        const input = element('input');
        input.type = 'color';
        input.dataset.axis = axis;
        input.dataset.color = i;
        const accessible = label + ' ' + 'ABCD'[i];
        input.setAttribute('aria-label', accessible);
        chip.title = accessible;
        function updateColor() {
          work().draft[axis + 'Colors'][i] = input.value;
          chip.style.backgroundColor = input.value;
          paintView();
        }
        input.addEventListener('input', updateColor);
        input.addEventListener('change', () => { updateColor(); saveWork(true); syncStudio(); });
        chip.append(input);
        row.append(chip);
      }
      row.append(element('small', '', en));
      $('#yarn-colors').append(row);
    }
  }

  function syncStudio() {
    const number = sampleNumber(active);
    $('#spec-num').textContent = 'SPECIMEN  /  ' + number;
    $('#tag-number').textContent = 'S.' + number;
    $('#sample-title').textContent = work().name;
    $('#sample-english').textContent = active.english;
    $('#reset-work').hidden = work().name === active.name && JSON.stringify(work().draft) === JSON.stringify(active.draft);
    $('#cloth').setAttribute('aria-label', work().name + '，' + (reverse ? '反面' : '正面') + '，' + zoom + ' 倍预览');
    for (const b of all('#presets button')) b.setAttribute('aria-pressed', String(b.dataset.preset === active.id));
    for (const b of all('[data-face]')) b.setAttribute('aria-pressed', String((b.dataset.face === 'back') === reverse));
    for (const b of all('[data-zoom]')) b.setAttribute('aria-pressed', String(Number(b.dataset.zoom) === zoom));
    for (const input of all('#yarn-colors input')) {
      const hex = work().draft[input.dataset.axis + 'Colors'][Number(input.dataset.color)];
      input.value = hex;
      input.parentElement.style.backgroundColor = hex;
    }
    const info = stats(work().draft);
    $('#warp-repeat').textContent = info.warpPeriod;
    $('#weft-repeat').textContent = info.weftPeriod;
    const float = n => Number.isFinite(n) ? String(n) : '∞';
    $('#float-length').textContent = '经 ' + float(info.maxWarpFloat) + ' · 纬 ' + float(info.maxWeftFloat);
    paintStructure();
    paintView();
  }

  function archive(name, presetId, draft) {
    const entry = {
      id: globalThis.crypto?.randomUUID?.() || Date.now() + '-' + Math.random().toString(36).slice(2),
      name, date: new Date().toISOString(), presetId, draft: clone(draft)
    };
    if (!write(bookPrefix + entry.id, entry)) return false;
    book = readBook();
    buildBook();
    return true;
  }

  function loadEntry(entry) {
    active = byId(entry.presetId);
    workspace[active.id] = {name: entry.name, draft: clone(entry.draft)};
    saveWork(true);
    navigate('studio', true);
    notify('已调入「' + entry.name + '」');
  }

  function buildBook() {
    $('#book-count').textContent = String(book.length).padStart(2, '0');
    const library = $('#library');
    thumbnailObserver.disconnect();
    visibleThumbnails.clear();
    library.replaceChildren();
    if (currentView !== 'library') return;
    if (!book.length) {
      const panel = element('div', 'blank-library');
      const back = element('button', 'btn', '去织一块布');
      back.onclick = () => navigate('studio', true);
      panel.append(element('h2', '', '第一块样布，留给你'), element('p', '', '在织造台点「存入样布册」，就能在这里重新打开图纸。'), back);
      library.append(panel);
    }
    for (const entry of book) {
      const item = element('article', 'book-item');
      const thumb = element('canvas');
      thumb.width = thumb.height = 1;
      thumbnailDrafts.set(thumb, entry.draft);
      thumbnailObserver.observe(thumb);
      thumb.setAttribute('aria-hidden', 'true');
      const buttons = element('div', 'book-actions');
      const open = element('button', 'btn', '调入织造台');
      open.onclick = () => {
        const preset = byId(entry.presetId);
        const draft = JSON.stringify(workspace[preset.id].draft);
        const archived = readBook().some(item => item.presetId === preset.id && JSON.stringify(item.draft) === draft);
        if (draft !== JSON.stringify(preset.draft) && draft !== JSON.stringify(entry.draft) && !archived) {
          pendingEntry = entry;
          $('#load-text').textContent = '「' + workspace[preset.id].name + '」有改动尚未存入样布册。可以先收藏这份工作稿，再调入「' + entry.name + '」。';
          $('#load-dialog').showModal();
        } else {
          loadEntry(entry);
        }
      };
      const remove = element('button', 'text-link', '移除');
      remove.onclick = () => {
        deleting = entry.id;
        $('#delete-text').textContent = '从本机样布册移除「' + entry.name + '」？';
        $('#delete-dialog').showModal();
        $('#cancel-delete').focus();
      };
      buttons.append(open, remove);
      item.append(thumb, element('h2', '', entry.name), element('p', '', byId(entry.presetId).name + ' · ' + entry.date.slice(0, 10)), buttons);
      library.append(item);
    }
  }

  const routes = {inspection: 'inspection', studio: 'studio', library: 'book'};

  function navigate(view, focus = false, push = true) {
    currentView = view;
    for (const destination of Object.keys(routes)) {
      const selected = destination === view;
      $('#' + destination + '-view').hidden = !selected;
      const button = $('#nav-' + destination);
      if (selected) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    }
    if (push && location.hash !== '#' + routes[view]) {
      location.hash = routes[view];
    }
    if (view === 'inspection') {
      window.LoomInspection.show($('#inspection-view'));
    } else if (view === 'studio') {
      syncStudio();
    } else {
      book = readBook(); buildBook(); paintView();
    }
    if (focus) {
      const heading = $('#' + view + '-view h1');
      if (heading) {
        heading.tabIndex = -1;
        heading.focus({preventScroll: true});
      }
      window.scrollTo(0, 0);
    }
  }

  function routeFromHash() {
    return Object.keys(routes).find(key => '#' + routes[key] === location.hash) || 'inspection';
  }

  window.addEventListener('hashchange', () => {
    const next = routeFromHash();
    if (next !== currentView) navigate(next, true, false);
  });
  window.addEventListener('shuttle:studio', () => navigate('studio', true));

  function offerDownload(blob, extension, title = work().name) {
    const name = title.replace(/[\\/:*?"<>|\x00-\x1f]/g, '-').replace(/^\.+|\.+$/g, '').slice(0, 40) || '梭间样布';
    const url = URL.createObjectURL(blob);
    const link = element('a');
    link.href = url;
    link.download = name + extension;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }

  all('[data-face]').forEach(button => button.onclick = () => {
    reverse = button.dataset.face === 'back';
    saveWork(); syncStudio();
  });
  all('[data-zoom]').forEach(button => button.onclick = () => {
    zoom = Number(button.dataset.zoom);
    saveWork(); syncStudio();
  });
  $('#home').onclick = $('#nav-inspection').onclick = () => navigate('inspection', true);
  $('#nav-studio').onclick = $('#back-studio').onclick = () => navigate('studio', true);
  $('#nav-library').onclick = () => navigate('library', true);
  $('#guide').onclick = () => $('#guide-dialog').showModal();
  $('#play').onclick = () => window.LoomPlayback.open($('#play-dialog'), work().draft);
  $('#edit-yarns').onclick = () => window.LoomYarns.open($('#yarn-dialog'), work().draft, setDraft);
  $('#edit-draft').onclick = () => window.LoomEditor.open($('#draft-dialog'), work().draft, setDraft);
  $('#save-button').onclick = () => {
    $('#sample-name').value = work().name;
    $('#sample-name').setCustomValidity('');
    $('#save-dialog').showModal();
    $('#sample-name').select();
  };
  $('#sample-name').oninput = () => $('#sample-name').setCustomValidity('');
  $('#save-form').onsubmit = event => {
    event.preventDefault();
    const name = $('#sample-name').value.trim();
    if (!name) {
      $('#sample-name').setCustomValidity('请输入样布名称。');
      $('#sample-name').reportValidity();
      return;
    }
    if (!archive(name, active.id, work().draft)) {
      $('#save-dialog').close();
      notify('浏览器未能写入样布册，请导出 WIF 保存这份设计。');
      return;
    }
    work().name = name;
    saveWork(true);
    $('#save-dialog').close();
    syncStudio();
    notify('「' + name + '」已存入样布册');
  };
  $('#cancel-delete').onclick = () => $('#delete-dialog').close();
  $('#confirm-delete').onclick = () => {
    $('#delete-dialog').close();
    try { localStorage.removeItem(bookPrefix + deleting); }
    catch { return notify('浏览器未能移除这块样布。'); }
    book = readBook();
    buildBook(); paintView();
    $('#nav-library').focus();
    notify('样布已移除');
  };
  $('#cancel-load').onclick = () => $('#load-dialog').close();
  $('#confirm-load').onclick = () => {
    const entry = pendingEntry;
    const old = workspace[entry.presetId];
    $('#load-dialog').close();
    if (!archive(old.name, entry.presetId, old.draft)) return notify('浏览器未能保存工作稿，已保留当前版本。');
    loadEntry(entry);
  };
  $('#load-dialog').addEventListener('close', () => { pendingEntry = null; });
  $('#reset-work').onclick = () => {
    $('#reset-dialog').showModal();
    $('#cancel-reset').focus();
  };
  $('#cancel-reset').onclick = () => $('#reset-dialog').close();
  $('#confirm-reset').onclick = () => {
    workspace[active.id] = {name: active.name, draft: clone(active.draft)};
    saveWork(true);
    $('#reset-dialog').close();
    syncStudio();
    $('#presets button[aria-pressed="true"]').focus();
    notify('已还原「' + active.name + '」');
  };
  $('#export-button').onclick = () => $('#export-dialog').showModal();
  $('#export-wif').onclick = () => {
    offerDownload(new Blob([toWIF(work().draft, work().name)], {type: 'text/plain;charset=utf-8'}), '.wif');
    $('#export-dialog').close();
  };
  $('#export-png').onclick = () => {
    const canvas = element('canvas');
    canvas.width = canvas.height = 1600;
    const title = work().name;
    window.LoomCloth.render(canvas, work().draft, {zoom, reverse, edge: false, referenceWidth: $('#cloth').clientWidth});
    $('#export-dialog').close();
    canvas.toBlob(blob => {
      if (blob) offerDownload(blob, '.png', title);
      else notify('图像生成失败，请重试。');
    }, 'image/png');
  };
  all('.paper-dialog').forEach(dialog => {
    dialog.querySelector('.close').onclick = () => dialog.close();
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
    });
    dialog.setAttribute('aria-label', dialog.querySelector('h2').textContent);
  });
  const pendingRefresh = new Set();
  function refreshRecord(preset) {
    const record = getRecord(preset);
    const version = JSON.stringify(record);
    if (version === baseline[preset.id]) return;
    if (JSON.stringify(workspace[preset.id]) !== baseline[preset.id]) return;
    workspace[preset.id] = record;
    baseline[preset.id] = version;
    if (currentView === 'studio') syncStudio();
  }
  window.addEventListener('storage', event => {
    if (!event.key || event.key.startsWith(bookPrefix)) {
      book = readBook(); buildBook(); if (currentView === 'library') paintView();
    }
    for (const preset of presets) {
      if (event.key && event.key !== workKey + '.' + preset.id) continue;
      if (preset === active && document.querySelector('dialog[open]')) pendingRefresh.add(preset);
      else refreshRecord(preset);
    }
  });
  for (const dialog of all('dialog')) dialog.addEventListener('close', () => {
    for (const preset of pendingRefresh) refreshRecord(preset);
    pendingRefresh.clear();
  });

  buildPresets(); buildColors(); buildBook(); navigate(routeFromHash(), false, false);
  new ResizeObserver(paintView).observe(document.querySelector('.workbench'));
  window.addEventListener('resize', paintView);
})();
