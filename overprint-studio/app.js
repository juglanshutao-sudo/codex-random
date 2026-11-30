(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const motifs = { koi: '锦鲤洄游', ridge: '月下山脊', ginkgo: '银杏标本' };
  const palettes = {
    original: { names: ['金黄', '朱红', '靛蓝'], colors: ['#e7b342', '#ed5638', '#233b57'] },
    tide: { names: ['浅沙', '海青', '深海'], colors: ['#ddb774', '#41a69b', '#233f66'] },
    orchid: { names: ['蜜桃', '洋红', '紫墨'], colors: ['#f0a067', '#c34e79', '#503d76'] }
  };
  const draftKey = 'overprint-studio.draft.v1';
  const galleryKey = 'overprint-studio.gallery.v1';
  const initial = () => ({
    motif: 'koi', seed: 327, grain: 42,
    inks: palettes.original.colors.map((color, i) => ({ color, x: i === 1 ? 2 : 0, y: i === 1 ? -1 : 0, visible: true }))
  });
  function validState(data) {
    const integer = (v, min, max) => Number.isInteger(v) && v >= min && v <= max;
    return data && Object.hasOwn(motifs, data.motif) && integer(data.seed, 1, 9999)
      && integer(data.grain, 0, 100) && Array.isArray(data.inks) && data.inks.length === 3
      && data.inks.every(ink => ink && /^#[a-f\d]{6}$/i.test(ink.color)
        && integer(ink.x, -12, 12) && integer(ink.y, -12, 12) && typeof ink.visible === 'boolean');
  }
  function readLocal(key) {
    try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
  }
  function writeLocal(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; }
  }
  const loaded = readLocal(draftKey);
  let state = validState(loaded) ? loaded : initial();
  let activePlate = 1;
  let gallery = readGallery();
  let queuedFrame = 0, noticeTimer = 0, persistTimer = 0, queuedGallery = 0;
  const serial = seed => String(seed).padStart(4, '0');
  const clone = value => JSON.parse(JSON.stringify(value));
  function readGallery() {
    const records = readLocal(galleryKey);
    return Array.isArray(records) ? records.filter(r => r && typeof r.id === 'string' && validState(r.proof)) : [];
  }
  function announce(message) {
    clearTimeout(noticeTimer);
    $('notice').textContent = message;
    $('notice').classList.add('show');
    noticeTimer = setTimeout(() => $('notice').classList.remove('show'), 2800);
  }
  function currentPalette() {
    return Object.keys(palettes).find(key => palettes[key].colors.every((color,i) => color === state.inks[i].color)) || 'custom';
  }
  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function queueProof() {
    if (queuedFrame) return;
    queuedFrame = requestAnimationFrame(() => {
      queuedFrame = 0;
      const canvas = $('proof');
      const target = Math.round(canvas.getBoundingClientRect().width * Math.min(2, window.devicePixelRatio || 1));
      PrintPress.render(canvas, state, Math.max(600, Math.min(1200, target)));
      canvas.setAttribute('aria-label', motifs[state.motif] + ' · ' + $('print-mode').textContent);
      const mini = $('mini-proof').querySelector('canvas');
      mini.getContext('2d').drawImage(canvas, 0, 0, mini.width, mini.height);
      $('mini-label').textContent = motifs[state.motif] + ' · #' + serial(state.seed);
    });
  }
  function makeControls() {
    for (const [key, name] of Object.entries(motifs)) {
      const btn = element('button', 'motif');
      btn.type = 'button';
      btn.dataset.motif = key;
      const art = element('div', 'motif-art');
      const sample = element('canvas');
      sample.setAttribute('aria-hidden', 'true');
      art.append(sample);
      btn.append(art, element('b', '', name));
      btn.addEventListener('click', () => { state.motif = key; update(); });
      $('motifs').append(btn);
      // A crop of the actual original gives a readable thumbnail of each engraving.
      const sheet = element('canvas');
      PrintPress.render(sheet, { ...initial(), motif: key }, 240);
      sample.width = 240; sample.height = 141;
      sample.getContext('2d').drawImage(sheet, 10, 54, 220, 130, 0, 0, 240, 141);
    }
    state.inks.forEach((_, i) => {
      const btn = element('button', 'plate');
      btn.type = 'button';
      btn.innerHTML = '<span class="swatch"></span><span class="plate-info"><strong></strong><span class="plate-no"></span></span>';
      btn.querySelector('.plate-no').textContent = '0' + (i + 1);
      btn.addEventListener('click', () => { activePlate = i; syncControls(); });
      $('plates').append(btn);
    });
  }
  function syncControls() {
    const key = currentPalette(), names = palettes[key]?.names || ['一号墨', '二号墨', '三号墨'];
    $('palette').value = key;
    const plate = state.inks[activePlate];
    [...$('motifs').children].forEach(btn => btn.setAttribute('aria-pressed', btn.dataset.motif === state.motif));
    [...$('plates').children].forEach((btn, i) => {
      const ink = state.inks[i];
      btn.style.setProperty('--swatch', ink.color);
      btn.querySelector('strong').textContent = names[i];
      btn.setAttribute('aria-label', '调节第' + (i+1) + '色版，' + names[i] + (ink.visible ? '' : '，已隐藏'));
      btn.setAttribute('aria-pressed', i === activePlate);
      btn.classList.toggle('off', !ink.visible);
      const dot = document.querySelectorAll('.ink-dots i')[i];
      dot.style.background = ink.color; dot.style.opacity = ink.visible ? '1' : '.18';
    });
    $('ink-color').value = plate.color;
    $('ink-value').textContent = plate.color.toUpperCase();
    $('visible').setAttribute('aria-pressed', plate.visible);
    $('visible').querySelector('use').setAttribute('href', plate.visible ? '#i-eye' : '#i-eye-off');
    $('visible').querySelector('span').textContent = plate.visible ? '色版可见' : '色版已隐藏';
    $('visible').title = plate.visible ? '隐藏当前色版' : '显示当前色版';
    for (const axis of ['x','y']) {
      $('offset-' + axis).value = plate[axis];
      $(axis + '-value').value = (plate[axis] > 0 ? '+' : '') + plate[axis] + ' px';
    }
    $('grain').value = state.grain;
    $('grain-value').value = state.grain + '%';
    $('serial').textContent = serial(state.seed);
    const visible = state.inks.filter(ink => ink.visible).length;
    $('print-mode').textContent = ['空白纸样','单色印样','双色叠印','三色叠印'][visible];
    $('gallery-count').textContent = gallery.length;
  }
  let pendingDraft = false;
  function savePendingDraft() {
    if (pendingDraft && writeLocal(draftKey, state)) pendingDraft = false;
  }
  function update() {
    syncControls();
    queueProof();
    clearTimeout(persistTimer);
    pendingDraft = true;
    persistTimer = setTimeout(savePendingDraft, 160);
  }
  function openDialog(kind, title) {
    cancelAnimationFrame(queuedGallery);
    const dialog = $('dialog');
    dialog.className = kind === 'zoom' ? 'zoom-dialog' : '';
    $('dialog-title').textContent = title;
    $('dialog-body').replaceChildren();
    if (!dialog.open) dialog.showModal();
    $('close-dialog').focus();
    return $('dialog-body');
  }
  $('close-dialog').onclick = () => $('dialog').close();
  $('dialog').addEventListener('click', ev => {
    if (ev.target !== $('dialog')) return;
    const r = $('dialog').getBoundingClientRect();
    if (ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom) $('dialog').close();
  });
  $('dialog').addEventListener('close', () => cancelAnimationFrame(queuedGallery));
  $('open-manual').onclick = () => {
    const body = openDialog('manual', '印刷手册');
    const list = element('ol', 'manual');
    [
      ['挑一张原稿', '三张原稿各由三块独立的色版组成。「换一稿」会生成同一主题的新纹样，保留当前油墨。'],
      ['拆开油墨看', '点选一块色版，再点眼睛就能单独隐藏它。点击色号旁的小方块可以自调油墨，油墨交叠处会混出更深的颜色。'],
      ['试试错版', '水平和垂直滑杆只移动选中的色版。先把朱红横移六格，看看鱼鳍边缘露出的另一层颜色。'],
      ['收下印样', '「保存印样」会把配方收入本浏览器的印样册，可再载入调整。「导出 PNG」会下载一张 2400 × 3040 像素的成品。「导出黑白分色版」会打包全部三块版，每张都带有对位标和墨色号。']
    ].forEach(([title, text]) => {
      const li = element('li'); li.append(element('strong','', title), document.createTextNode(text)); list.append(li);
    });
    body.append(list);
  };
  function showGallery() {
    const body = openDialog('gallery', '印样册');
    if (!gallery.length) {
      const blank = element('p','blank-gallery');
      blank.append(element('b','','印样册还是空的'),document.createTextNode('在工作台点击「保存印样」，就能在这里重新打开配方。'));
      body.append(blank); return;
    }
    const grid = element('div','gallery-grid');
    body.append(grid);
    const previews = [];
    for (const record of gallery) {
      const item = element('article','gallery-item');
      const btn = element('button','gallery-open');
      const title = motifs[record.proof.motif];
      btn.setAttribute('aria-label','载入' + title + ' ' + serial(record.proof.seed));
      const image = element('canvas'); image.width=200; image.height=253; image.setAttribute('aria-hidden','true');
      btn.append(image,element('strong','',title),element('small','','#' + serial(record.proof.seed)));
      btn.onclick = () => {
        state = clone(record.proof); activePlate = 1;
        update(); $('dialog').close(); announce('已载入印样');
      };
      const remove = element('button','remove','移出印样册');
      remove.onclick = () => {
        const stored = readLocal(galleryKey);
        if (Array.isArray(stored)) gallery = readGallery();
        const next = gallery.filter(r => r.id !== record.id);
        if (!writeLocal(galleryKey,next)) { announce('浏览器未能保存更改'); return; }
        gallery = next; syncControls(); showGallery();
      };
      item.append(btn,remove); grid.append(item); previews.push([image,record.proof]);
    }
    let cursor=0;
    function renderNext() {
      if (!$('dialog').open || cursor >= previews.length) return;
      const [canvas, proof] = previews[cursor++];
      PrintPress.render(canvas, proof, 220);
      queuedGallery = requestAnimationFrame(renderNext);
    }
    queuedGallery = requestAnimationFrame(renderNext);
  }
  $('open-gallery').onclick = showGallery;
  $('save-proof').onclick = () => {
    const saved = readLocal(galleryKey);
    if (Array.isArray(saved)) gallery = readGallery();
    if (gallery.some(r => JSON.stringify(r.proof) === JSON.stringify(state))) { announce('这张印样已经在册'); return; }
    const next = [{id: Date.now().toString(36) + Math.random().toString(36).slice(2,7), proof:clone(state)}, ...gallery];
    if (!writeLocal(galleryKey, next)) { announce('浏览器存储不可用，可以导出 PNG 收藏'); return; }
    gallery = next; syncControls(); announce('已收入印样册');
  };
  $('palette').onchange = e => {
    const palette = palettes[e.target.value];
    if (!palette) return;
    state.inks.forEach((ink,i) => { ink.color = palette.colors[i]; });
    update();
  };
  $('ink-color').oninput = e => { state.inks[activePlate].color = e.target.value.toLowerCase(); update(); };
  $('visible').onclick = () => { state.inks[activePlate].visible = !state.inks[activePlate].visible; update(); };
  for (const axis of ['x','y']) {
    $('offset-' + axis).oninput = e => { state.inks[activePlate][axis] = Number(e.target.value); update(); };
  }
  $('grain').oninput = e => { state.grain = Number(e.target.value); update(); };
  $('reset-offset').onclick = () => { Object.assign(state.inks[activePlate], {x:0,y:0}); update(); };
  $('new-seed').onclick = () => {
    state.seed = ((state.seed - 1 + 1 + Math.floor(Math.random() * 9998)) % 9999) + 1;
    update(); announce('新原稿 #' + serial(state.seed));
  };
  $('zoom').onclick = () => {
    const body = openDialog('zoom', motifs[state.motif] + ' · ' + serial(state.seed));
    const canvas = element('canvas','zoom-canvas');
    canvas.setAttribute('role','img'); canvas.setAttribute('aria-label',motifs[state.motif] + '放大印样');
    body.append(canvas); PrintPress.render(canvas,state,1200);
  };
  $('export').onclick = async () => {
    const btn = $('export'), label = btn.querySelector('span'), proof = clone(state);
    btn.disabled = true; label.textContent = '出印中…';
    try {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const canvas = element('canvas');
      PrintPress.render(canvas,proof,2400);
      const blob = await new Promise((resolve,reject) => canvas.toBlob(value => value ? resolve(value) : reject(new Error('empty PNG')), 'image/png'));
      const url = URL.createObjectURL(blob), link = element('a');
      link.href = url; link.download = motifs[proof.motif] + '-' + serial(proof.seed) + '.png';
      document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      announce('已生成高清 PNG');
    } catch { announce('导出失败，请再试一次'); }
    finally { btn.disabled = false; label.textContent = '导出 PNG'; }
  };
  $('separations').onclick = async () => {
    const button = $('separations'), title = button.querySelector('strong');
    button.disabled = true; title.textContent = '正在导出三块版…';
    try { await window.downloadSeparations(clone(state)); announce('三张分色版已打包'); }
    catch { announce('分色版导出失败，请再试一次'); }
    finally { button.disabled = false; title.textContent = '导出黑白分色版'; }
  };
  const miniButton = $('mini-proof');
  miniButton.onclick = () => $('zoom').click();
  const previewPanel = document.querySelector('.paper');
  function showMobileProof() {
    const rect = previewPanel.getBoundingClientRect();
    miniButton.hidden = innerWidth > 700 || rect.bottom > rect.height * 0.6;
  }
  const previewObserver = new IntersectionObserver(showMobileProof, {threshold: [0, 0.59, 0.6, 1]});
  previewObserver.observe(previewPanel);
  window.addEventListener('resize', showMobileProof);
  window.addEventListener('pagehide', savePendingDraft);
  window.addEventListener('storage', event => {
    if (event.key === galleryKey || event.key === null) {
      gallery = readGallery(); syncControls();
      if ($('dialog').open && $('dialog-title').textContent === '印样册') showGallery();
    }
  });
  makeControls(); syncControls(); queueProof();
  new ResizeObserver(queueProof).observe(document.querySelector('.paper'));
})();
