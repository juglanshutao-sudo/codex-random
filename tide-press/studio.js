(() => {
  'use strict';

  const press = globalThis.TidePress;
  const art = globalThis.TideArt;
  const byId = id => document.getElementById(id);
  const names = {
    swell: ['I.', '涌潮', 'The Swell'],
    shoal: ['II.', '浅滩', 'The Shoal'],
    storm: ['III.', '风暴', 'The Storm']
  };
  const canvas = byId('art');
  const presetButtons = Array.from(document.querySelectorAll('[data-preset]'));
  const paletteButtons = Array.from(document.querySelectorAll('[data-palette]'));
  let state = press.stateFromHash() || press.normalize(press.defaults);
  let pendingFrame = 0;
  let noticeTimer;

  function say(message) {
    byId('notice').textContent = message;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { byId('notice').textContent = ''; }, 2800);
  }

  function paint(target, value, limit = 1800) {
    const width = Math.max(1, Math.min(limit, Math.round(target.clientWidth * (window.devicePixelRatio || 1))));
    const height = Math.round(width / 1.68);
    if (target.width !== width || target.height !== height) {
      target.width = width;
      target.height = height;
    }
    art.draw(target.getContext('2d'), width, height, value);
  }

  function syncSunGuide() {
    const area = canvas.parentElement;
    canvas.setAttribute('aria-label', '交互版画，' + names[state.preset][1] + '。太阳横向 ' + Math.round(state.sunX * 100) + '%，纵向 ' + Math.round(state.sunY * 100) + '%。点击、拖动或用方向键移日。');
    area.style.setProperty('--sun-x', state.sunX * 100 + '%');
    area.style.setProperty('--sun-y', state.sunY * 100 + '%');
    area.style.setProperty('--sun-size', state.preset === 'storm' ? '11%' : '13.5%');
  }

  // Sample the already-rendered proof so a mobile preview never carves the plate twice.
  const live = byId('liveProof');
  const mini = byId('miniArt');
  function syncMini() {
    if (live.hidden || mini.hidden) return;
    mini.width = 224;
    mini.height = Math.round(224 / 1.68);
    mini.getContext('2d').drawImage(canvas, 0, 0, mini.width, mini.height);
  }
  function positionMini() {
    const bounds = canvas.getBoundingClientRect();
    const show = matchMedia('(max-width:760px)').matches && bounds.bottom < Math.max(140, bounds.height * .72);
    if (live.hidden === !show) return;
    live.hidden = !show;
    if (show) syncMini();
  }
  window.addEventListener('scroll', positionMini, {passive:true});
  window.addEventListener('resize', positionMini);
  byId('foldProof').addEventListener('click', event => {
    mini.hidden = !mini.hidden;
    event.currentTarget.textContent = mini.hidden ? '展开试印' : '收起';
    event.currentTarget.setAttribute('aria-expanded', !mini.hidden);
    syncMini();
  });
  byId('returnProof').addEventListener('click', () => {
    canvas.scrollIntoView({block:'center'});
    canvas.focus({preventScroll:true});
  });

  function schedulePaint() {
    if (pendingFrame) return;
    pendingFrame = requestAnimationFrame(() => {
      pendingFrame = 0;
      syncSunGuide();
      paint(canvas, state);
      syncMini();
      if (byId('zoomDialog').open) paint(byId('largeArt'), state, 2400);
    });
  }

  function updateControls() {
    const [number, title, en] = names[state.preset];
    byId('plateNumeral').textContent = number;
    byId('artTitle').textContent = title;
    byId('englishTitle').textContent = en;
    byId('seed').textContent = String(state.seed).padStart(6, '0');
    document.querySelector('.ink-signature').className = 'ink-signature ' + state.palette;
    for (const btn of presetButtons) btn.setAttribute('aria-pressed', btn.dataset.preset === state.preset);
    for (const btn of paletteButtons) btn.setAttribute('aria-pressed', btn.dataset.palette === state.palette);
    for (const key of ['height', 'density']) {
      const input = byId(key);
      input.value = state[key];
      input.style.setProperty('--progress', state[key] + '%');
      byId(key + 'Value').value = state[key];
    }
  }

  function change(patch) {
    state = press.normalize({ ...state, ...patch });
    updateControls();
    schedulePaint();
  }

  for (const btn of presetButtons) btn.addEventListener('click', () => change({preset: btn.dataset.preset}));
  for (const btn of paletteButtons) btn.addEventListener('click', () => change({palette: btn.dataset.palette}));
  for (const key of ['height', 'density']) {
    byId(key).addEventListener('input', event => change({[key]: event.target.value}));
  }
  byId('shuffle').addEventListener('click', () => {
    let seed = press.randomSeed();
    if (seed === state.seed) seed = seed % 999999 + 1;
    change({seed});
  });
  byId('reset').addEventListener('click', () => {
    change(press.defaults);
    say('已恢复初始版样');
  });

  function placeSun(event) {
    const box = canvas.getBoundingClientRect();
    const precision = n => Math.round(n * 1000) / 1000;
    state = press.normalize({
      ...state,
      sunX: precision((event.clientX - box.left) / box.width),
      sunY: precision((event.clientY - box.top) / box.height)
    });
    schedulePaint();
  }
  canvas.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    canvas.parentElement.classList.add('guiding');
    canvas.setPointerCapture(event.pointerId);
    placeSun(event);
  });
  canvas.addEventListener('pointermove', event => {
    if (canvas.hasPointerCapture(event.pointerId)) {
      placeSun(event);
    } else {
      const box = canvas.getBoundingClientRect();
      const dx = event.clientX - box.left - state.sunX * box.width;
      const dy = event.clientY - box.top - state.sunY * box.height;
      canvas.parentElement.classList.toggle('guiding', Math.hypot(dx,dy) < box.width * .08);
    }
  });
  for (const event of ['pointerleave', 'lostpointercapture']) {
    canvas.addEventListener(event, () => canvas.parentElement.classList.remove('guiding'));
  }
  canvas.addEventListener('keydown', event => {
    const step = event.shiftKey ? .05 : .01;
    const delta = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[event.key];
    if (!delta) return;
    event.preventDefault();
    change({sunX: +(state.sunX + delta[0]).toFixed(3), sunY: +(state.sunY + delta[1]).toFixed(3)});
    byId('positionStatus').textContent = '太阳位置，横向 ' + Math.round(state.sunX * 100) + '%，纵向 ' + Math.round(state.sunY * 100) + '%';
  });

  for (const dialog of document.querySelectorAll('dialog')) {
    dialog.querySelector('.close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    });
  }
  byId('help').addEventListener('click', () => byId('helpDialog').showModal());
  byId('zoom').addEventListener('click', () => {
    byId('zoomDialog').showModal();
    paint(byId('largeArt'), state, 2400);
  });

  byId('recipe').addEventListener('click', () => {
    byId('recipeText').value = new URL(press.shareURL(state)).hash;
    byId('recipeError').textContent = '';
    byId('recipeDialog').showModal();
  });
  byId('copyRecipe').addEventListener('click', async () => {
    const input = byId('recipeText');
    try {
      await navigator.clipboard.writeText(input.value);
    } catch {
      input.focus();
      input.select();
      if (!document.execCommand('copy')) {
        byId('recipeError').textContent = '已选中版式码，请使用系统复制功能。';
        return;
      }
    }
    byId('recipeError').textContent = '版式码已复制。';
  });
  byId('applyRecipe').addEventListener('click', () => {
    const text = byId('recipeText').value.trim();
    const restored = press.stateFromHash(text.includes('#') ? text.slice(text.indexOf('#')) : text);
    if (!restored) {
      byId('recipeError').textContent = '未识别这个版式码，请粘贴完整参数。';
      byId('recipeText').focus();
      return;
    }
    change(restored);
    byId('recipeDialog').close();
    say('已套用版式');
  });
  window.addEventListener('hashchange', () => {
    const value = press.stateFromHash();
    if (value) change(value);
  });

  byId('export').addEventListener('click', async () => {
    const btn = byId('export');
    const label = btn.querySelector('span');
    const snapshot = {...state};
    btn.disabled = true;
    label.textContent = '正在拓印…';
    try {
      await new Promise(resolve => setTimeout(resolve, 35));
      await press.exportPNG(snapshot);
      say('版画已生成，请查看浏览器下载');
    } catch (error) {
      say(error.message || '拓印失败，请再试一次');
    } finally {
      btn.disabled = false;
      label.textContent = '拓印 PNG';
    }
  });

  const archive = byId('archiveDialog');
  const palettes = {indigo:'海青', moss:'苔绿', umber:'赭石'};
  let archiveFrame = 0;
  function paintArchive(queue) {
    cancelAnimationFrame(archiveFrame);
    let index = 0;
    function next() {
      if (!archive.open || index >= queue.length) return;
      const [thumb, value] = queue[index++];
      paint(thumb, value, 320);
      archiveFrame = requestAnimationFrame(next);
    }
    archiveFrame = requestAnimationFrame(next);
  }
  function countRecords() { byId('count').textContent = press.load().length; }
  function renderArchive() {
    const list = byId('records');
    list.replaceChildren();
    const records = press.load();
    byId('count').textContent = records.length;
    if (!records.length) {
      const empty = document.createElement('p');
      empty.className = 'empty';
      empty.textContent = '藏版夹还是空的。在试印台选「收入藏版夹」留下一版。';
      list.append(empty);
      return;
    }
    const previews = [];
    for (const record of records) {
      const tile = document.createElement('div');
      tile.className = 'record';
      const open = document.createElement('button');
      open.dataset.open = record.id;
      const title = names[record.state.preset][1];
      const number = String(record.state.seed).padStart(6, '0');
      const description = title + '，' + palettes[record.state.palette] + '，版种 ' + number
        + '，浪高 ' + record.state.height + '，刻线 ' + record.state.density
        + '，太阳 ' + Math.round(record.state.sunX * 100) + '% / ' + Math.round(record.state.sunY * 100) + '%';
      open.setAttribute('aria-label', '打开' + description);
      open.title = description;
      const thumb = document.createElement('canvas');
      thumb.setAttribute('aria-hidden', 'true');
      const caption = document.createElement('div');
      caption.className = 'record-title';
      const name = document.createElement('strong');
      name.textContent = title;
      const seed = document.createElement('small');
      seed.textContent = number;
      caption.append(name, seed);
      open.append(thumb, caption);
      open.addEventListener('click', () => {
        change(record.state);
        archive.close();
        say('已取出藏版');
      });
      const remove = document.createElement('button');
      remove.dataset.remove = record.id;
      remove.className = 'bare';
      remove.textContent = '移除';
      remove.setAttribute('aria-label', '移除' + description);
      remove.addEventListener('click', () => {
        if (remove.textContent === '移除') {
          remove.textContent = '确认移除';
          remove.setAttribute('aria-label', '确认移除' + description);
          return;
        }
        try {
          press.remove(record.id);
          renderArchive();
          (list.querySelector('button') || archive.querySelector('.close')).focus();
        } catch (error) { remove.textContent = error.message; }
      });
      remove.addEventListener('blur', () => {
        remove.textContent = '移除';
        remove.setAttribute('aria-label', '移除' + description);
      });
      tile.append(open, remove);
      list.append(tile);
      previews.push([thumb, record.state]);
    }
    paintArchive(previews);
  }
  byId('archive').addEventListener('click', () => {
    archive.showModal();
    renderArchive();
  });
  byId('save').addEventListener('click', () => {
    try {
      const before = press.load().length;
      press.save(state);
      countRecords();
      say(press.load().length > before ? '已收入藏版夹' : '这一版已在藏版夹中');
    } catch (error) { say(error.message); }
  });
  window.addEventListener('storage', () => { if (archive.open) renderArchive(); else countRecords(); });
  if (window.ResizeObserver) new ResizeObserver(schedulePaint).observe(canvas.parentElement);
  window.addEventListener('resize', schedulePaint);
  countRecords();
  updateControls();
  schedulePaint();
})();
