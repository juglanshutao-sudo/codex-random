(() => {
  'use strict';

  const $ = selector => document.querySelector(selector);
  const buttons = selector => [...document.querySelectorAll(selector)];
  const pad = pin => String(pin + 1).padStart(3, '0');
  const key = 'threadform.work.v1';
  const pinOptions = [96, 144, 192];
  const budgets = [400, 900, 1800];
  const samples = {
    pearl:  { title: '戴珍珠耳环的少女', credit: '维米尔 · 约 1665 年' },
    marble: { title: '安东尼努斯·皮乌斯胸像', credit: '古罗马 · 公元 2 世纪' },
    wave:   { title: '神奈川冲浪里', credit: '葛饰北斋 · 约 1830–1832 年' }
  };
  const defaults = {source: 'pearl', pinCount: 144, budget: 1800};
  let target = {...defaults};
  let path = [0], step = 0, ready = false;
  let issued = [0], revision = null, closures = [];
  let generation = 0, worker, timer = 0, saving = 0, showPhoto = false;
  let lastGood = null;
  let decodedSrc = '', gray;
  let uploadTicket = 0;
  const photo = $('#photo');
  const scrub = $('#scrub');
  const board = $('#board');
  const live = $('#live');

  function announce(text, error = false) {
    live.textContent = text;
    live.classList.toggle('error', error);
  }

  function readWork() {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return null;
      const s = JSON.parse(raw);
      if (s?.version !== 1 || !pinOptions.includes(s.pinCount) || !budgets.includes(s.budget) ||
          !Number.isInteger(s.step) || s.step < 0 || s.step > s.budget) throw Error();
      const repair = s.repair;
      if (repair && !(Number.isInteger(repair.lock) && repair.lock >= 0 && repair.lock <= s.budget &&
                      Number.isInteger(repair.center) && repair.center >= 0 && repair.center < s.pinCount)) throw Error();
      if (s.source === 'custom') {
        if (typeof s.image !== 'string' || s.image.length > 500000 || !/^data:image\/jpeg;base64,[a-z0-9+/=]+$/i.test(s.image) ||
            typeof s.title !== 'string' || s.title.length > 100) throw Error();
        return {source: 'custom', title: s.title, image: s.image, pinCount: s.pinCount, budget: s.budget, step: s.step, repair};
      }
      if (!Object.hasOwn(samples, s.source)) throw Error();
      return {source: s.source, pinCount: s.pinCount, budget: s.budget, step: s.step, repair};
    } catch {
      return {fallback: '本机记录无法读取，已打开初始图样。'};
    }
  }

  function persist() {
    clearTimeout(saving);
    if (!ready) return;
    const work = {...target, step};
    if (revision) work.repair = {lock: revision.lock, center: revision.center};
    lastGood = {target: work, step};
    try {
      localStorage.setItem(key, JSON.stringify({...work, version: 1}));
      $('#save-state').textContent = '已存于本机';
    } catch {
      $('#save-state').textContent = '仅本次打开有效';
    }
  }

  function saveSoon() {
    clearTimeout(saving);
    saving = setTimeout(persist, 200);
  }

  function sourceInfo() {
    return target.source === 'custom' ? {title: target.title, credit: '本机图片 · 灰度裁切', src: target.image} :
      {...samples[target.source], src: $(`[data-sample="${target.source}"] img`).getAttribute('src')};
  }

  function chooseButtons(selector, attribute, value) {
    buttons(selector).forEach(b => b.setAttribute('aria-pressed', String(b.dataset[attribute]) === String(value)));
  }

  function switchView(toPhoto) {
    showPhoto = toPhoto;
    if (toPhoto) pause();
    photo.hidden = !toPhoto;
    board.style.visibility = toPhoto ? 'hidden' : 'visible';
    $('#view-thread').setAttribute('aria-pressed', String(!toPhoto));
    $('#view-photo').setAttribute('aria-pressed', String(toPhoto));
    updateTransport();
  }

  function updatePlayLabel() {
    const total = path.length - 1;
    const playButton = $('#play');
    const atEnd = total > 0 && step === total;
    playButton.dataset.replay = String(atEnd && !timer);
    if (!timer) {
      const label = atEnd ? '从头回放' : '播放绕线';
      playButton.setAttribute('aria-label', label);
      playButton.title = label;
    }
  }

  function updateTransport() {
    const total = path.length - 1;
    const playable = ready && !showPhoto && total > 0;
    $('#play').disabled = !playable;
    updatePlayLabel();
    $('#prev').disabled = !playable || step === 0;
    $('#next').disabled = !playable || step >= total;
    scrub.disabled = !playable;
    $('#export').disabled = !ready || (!revision && step === 0);
    $('#export span').textContent = revision ? '导出修订谱' : '导出线谱';
    if (revision) {
      const changes = revision.changed;
      $('#repair-prev').disabled = !changes.length || step <= changes[0];
      $('#repair-next').disabled = !changes.length || step >= changes[changes.length - 1];
      const altered = step > 0 && (issued[step] !== path[step] || issued[step - 1] !== path[step - 1]);
      let summary = changes.length ? `保留前 ${revision.lock} 段，替换 ${changes.length} 个落钉。` :
        '余下线谱没有落在封区里的钉位，可照原谱继续。';
      if (altered) {
        summary += `\n第 ${step} 段 · 原虚线 ${pad(issued[step - 1])} → ${pad(issued[step])}，铜线 ${pad(path[step - 1])} → ${pad(path[step])}。`;
      }
      if ($('#repair-summary').textContent !== summary) $('#repair-summary').textContent = summary;
    }
    $('#view-photo').disabled = !ready;
    scrub.max = String(total);
    scrub.value = String(step);
    scrub.style.setProperty('--progress', (total ? step / total * 100 : 0) + '%');
    $('#current').textContent = String(step);
    $('#total').textContent = String(total);
    scrub.setAttribute('aria-valuetext', `第 ${step} 段，共 ${total} 段`);
    $('#from').textContent = step ? pad(path[step - 1]) : '—';
    $('#to').textContent = step ? pad(path[step]) : pad(0);
    $('#length').textContent = ThreadPlate.length(path, target.pinCount, step).toFixed(2);
  }

  function repaint() {
    ThreadPlate.draw(board, {path, pinCount: target.pinCount, step, blocked: closures,
      original: revision ? issued : undefined, lock: revision?.lock, mark: ready && step > 0 && step < path.length - 1});
  }

  function refreshClosures() {
    const count = target.pinCount;
    const input = $('#closed-center');
    const center = input.valueAsNumber - 1;
    const valid = Number.isInteger(center) && center >= 0 && center < count;
    closures = ready && issued.length > 1 && valid
      ? [-2, -1, 0, 1, 2].map(offset => (center + offset + count) % count) : [];
    $('#closed-range').textContent = closures.length ? closures.map(pad).join(' · ') : '—';
    repaint();
  }

  function prepareRepair(lock, center) {
    const total = issued.length - 1;
    $('#lock-step').max = String(total);
    $('#lock-step').value = String(lock);
    $('#closed-center').max = String(target.pinCount);
    $('#closed-center').value = String(center + 1);
    const canRepair = ready && total > 0;
    for (const id of ['lock-step', 'closed-center', 'repair-go']) {
      $('#' + id).disabled = !canRepair || Boolean(revision);
    }
    $('#repair-go').hidden = Boolean(revision);
    $('#repair-actions').hidden = !revision;
    $('#repair-summary').textContent = canRepair ? '' : (ready ? '空白工单没有可修订的线段。' : '');
    refreshClosures();
  }

  function applyRepair(lock, center, destination) {
    const result = ThreadRepair.repair(issued, target.pinCount, lock, center);
    pause();
    revision = {...result, lock, center};
    path = result.path;
    prepareRepair(lock, center);
    switchView(false);
    seek(destination ?? result.changed[0] ?? (path.length - 1), false);
    persist();
  }

  function jumpToChange(direction) {
    if (!revision) return;
    const dest = direction === 1 ? revision.changed.find(n => n > step) : revision.changed.findLast(n => n < step);
    if (dest === undefined) return;
    pause();
    switchView(false);
    seek(dest);
  }

  function seek(to, remember = true) {
    step = Math.min(path.length - 1, Math.max(0, Math.round(to)));
    updateTransport();
    repaint();
    if (remember) saveSoon();
  }

  function pause() {
    if (timer) clearInterval(timer);
    timer = 0;
    $('#play').dataset.playing = 'false';
    updatePlayLabel();
  }

  function play() {
    if (!ready || showPhoto || path.length <= 1) return;
    if (timer) { pause(); persist(); return; }
    if (step === path.length - 1) seek(0);
    $('#play').dataset.playing = 'true';
    $('#play').setAttribute('aria-label', '暂停绕线');
    $('#play').title = '暂停绕线';
    const stride = Math.max(1, Math.ceil((path.length - 1) / 180));
    timer = setInterval(() => {
      seek(step + stride);
      if (step === path.length - 1) { pause(); persist(); }
    }, 75);
  }

  async function imageFrom(src) {
    const img = new Image();
    img.src = src;
    await img.decode();
    return img;
  }

  function squareCanvas(img, size) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = size;
    const ctx = canvas.getContext('2d');
    const side = Math.min(img.naturalWidth, img.naturalHeight);
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, size, size);
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, size, size);
    return canvas;
  }

  function luminance(data, i) {
    return Math.round(.2126 * data[i] + .7152 * data[i + 1] + .0722 * data[i + 2]);
  }

  function raster(img) {
    const size = ThreadSolver.SIZE;
    const pixels = squareCanvas(img, size).getContext('2d').getImageData(0, 0, size, size).data;
    return Uint8Array.from({length: size * size}, (_, p) => luminance(pixels, p * 4));
  }

  // The worker and the fallback execute exactly the same solver, including when opened via file://.
  let workerUrl;
  function compute(pixels, count, budget, onResult, onFailure) {
    try {
      if (!workerUrl) {
        const code = $('#solver-source').textContent + '\nself.onmessage = ({data}) => self.postMessage(ThreadSolver.solve(data.gray, data.count, data.budget).path);';
        workerUrl = URL.createObjectURL(new Blob([code], {type: 'text/javascript'}));
      }
      const job = new Worker(workerUrl);
      worker = job;
      job.onmessage = event => { job.terminate(); if (worker === job) worker = null; onResult(event.data); };
      job.onerror = event => { event.preventDefault(); job.terminate(); if (worker === job) worker = null; fallback(); };
      job.postMessage({gray: pixels, count, budget});
    } catch { fallback(); }
    function fallback() {
      setTimeout(() => {
        try { onResult(ThreadSolver.solve(pixels, count, budget).path); }
        catch { onFailure(); }
      }, 0);
    }
  }

  async function regenerate(next, restoreStep = null, note = '') {
    if (ready) persist();
    const version = ++generation;
    ++uploadTicket;
    pause();
    clearTimeout(saving);
    worker?.terminate();
    worker = null;
    target = {...next};
    delete target.step;
    const restoreRepair = target.repair;
    delete target.repair;
    revision = null;
    issued = [0];
    ready = false;
    path = [0]; step = 0;
    const info = sourceInfo();
    $('#art-title').textContent = info.title;
    $('#art-credit').textContent = info.credit;
    photo.src = info.src;
    photo.alt = info.title + '的灰度底图';
    chooseButtons('[data-sample]', 'sample', target.source);
    chooseButtons('[data-pins]', 'pins', target.pinCount);
    chooseButtons('[data-budget]', 'budget', target.budget);
    $('#save-state').textContent = '正在计算';
    prepareRepair(0, 0);
    switchView(false);
    announce('正在计算连续线序…');
    const fail = () => {
      if (version !== generation) return;
      if (lastGood) {
        const old = lastGood;
        lastGood = null;
        regenerate(old.target, old.step, '这次计算失败，已恢复上一张线谱。');
      } else if (target.source !== 'pearl') {
        regenerate(defaults, null, '底图无法读取，已恢复初始图样。');
      } else {
        announce('底图或线序读取失败，请重选底图。', true);
        $('#save-state').textContent = '计算中断';
      }
    };
    try {
      if (decodedSrc !== info.src) {
        const img = await imageFrom(info.src);
        if (version !== generation) return;
        gray = raster(img);
        decodedSrc = info.src;
      }
      compute(gray, target.pinCount, target.budget, result => {
        if (version !== generation) return;
        issued = path = result;
        ready = true;
        const end = result.length - 1;
        const middle = Math.floor(end / 2);
        prepareRepair(middle, result[Math.min(middle + 1, end)]);
        if (restoreRepair && end && restoreRepair.lock <= end) {
          applyRepair(restoreRepair.lock, restoreRepair.center, restoreStep ?? end);
        } else {
          seek(restoreStep ?? end, false);
        }
        announce(note || (path.length === 1 ? '这张底图无需绕线，试试明暗更明显的照片。' : ''), Boolean(note));
        persist();
      }, fail);
    } catch { fail(); }
  }

  async function upload(file) {
    if (!file) return;
    const ticket = ++uploadTicket;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 12 * 1024 * 1024) {
      announce('请选择 12 MB 以内的 JPG、PNG 或 WebP 图片。', true);
      return;
    }
    const url = URL.createObjectURL(file);
    try {
      const img = await imageFrom(url);
      if (ticket !== uploadTicket) return;
      const size = 400, canvas = squareCanvas(img, size), ctx = canvas.getContext('2d');
      const pixels = ctx.getImageData(0, 0, size, size);
      for (let i = 0; i < pixels.data.length; i += 4) {
        const g = luminance(pixels.data, i);
        pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = g;
      }
      ctx.putImageData(pixels, 0, 0);
      regenerate({source: 'custom', title: file.name.replace(/\.[^.]+$/, '').slice(0, 90) || '自选图像',
        image: canvas.toDataURL('image/jpeg', .85), pinCount: target.pinCount, budget: target.budget});
    } catch {
      if (ticket === uploadTicket) announce('无法解码这张图片，原线谱已保留。', true);
    } finally { URL.revokeObjectURL(url); }
  }

  function download(format) {
    const exported = revision ? path.length - 1 : step;
    if (!ready || !exported) return;
    const title = sourceInfo().title;
    const data = {path, pinCount: target.pinCount, step: exported, title,
      original: revision ? issued : undefined, blocked: revision?.blocked, lock: revision?.lock};
    const text = format === 'csv' ? '\uFEFF' + ThreadPlate.csv(data) : ThreadPlate.svg(data);
    const blob = new Blob([text], {type: format === 'csv' ? 'text/csv;charset=utf-8' : 'image/svg+xml;charset=utf-8'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = '弦像-' + title.replace(/[\\/:*?"<>|\x00-\x1f]/g, '_') + (revision ? '-修订-' : '-') + exported + '段.' + format;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    $('#export-dialog').close();
    announce('已生成 ' + format.toUpperCase() + ' 文件，共 ' + exported + ' 段。');
  }

  buttons('[data-sample]').forEach(b => b.onclick = () => regenerate({source: b.dataset.sample, pinCount: target.pinCount, budget: target.budget}));
  buttons('[data-pins]').forEach(b => b.onclick = () => { if (+b.dataset.pins !== target.pinCount) regenerate({...target, pinCount: +b.dataset.pins}); });
  buttons('[data-budget]').forEach(b => b.onclick = () => { if (+b.dataset.budget !== target.budget) regenerate({...target, budget: +b.dataset.budget}); });
  $('#closed-center').oninput = refreshClosures;
  $('#repair-go').onclick = () => {
    if (!ready || revision || issued.length < 2) return;
    const lock = $('#lock-step'), center = $('#closed-center');
    if (!lock.reportValidity() || !center.reportValidity()) return;
    applyRepair(lock.valueAsNumber, center.valueAsNumber - 1);
    announce('');
  };
  $('#repair-prev').onclick = () => jumpToChange(-1);
  $('#repair-next').onclick = () => jumpToChange(1);
  $('#repair-undo').onclick = () => {
    if (!revision) return;
    const {lock, center} = revision;
    pause();
    revision = null;
    path = issued;
    prepareRepair(lock, center);
    seek(path.length - 1, false);
    announce('已恢复原谱。');
    persist();
  };
  $('#view-thread').onclick = () => switchView(false);
  $('#view-photo').onclick = () => switchView(true);
  $('#prev').onclick = () => { pause(); seek(step - 1); };
  $('#next').onclick = () => { pause(); seek(step + 1); };
  $('#play').onclick = play;
  scrub.oninput = () => { pause(); seek(+scrub.value); };
  buttons('#upload, #upload-top').forEach(b => b.onclick = () => $('#file').click());
  $('#file').onchange = event => { upload(event.target.files[0]); event.target.value = ''; };
  $('#help').onclick = () => { pause(); $('#help-dialog').showModal(); };
  $('#export').onclick = () => {
    pause();
    $('.export-intro').textContent = revision
      ? `导出全部 ${path.length - 1} 段修订线谱。CSV 同时列出原钉号、替代钉号和修订状态。`
      : '导出到当前回放位置。要保存完整原谱，可先把进度条拖到末尾。';
    $('#export-dialog').showModal();
  };
  buttons('[data-close]').forEach(b => b.onclick = () => b.closest('dialog').close());
  $('#download-svg').onclick = () => download('svg');
  $('#download-csv').onclick = () => download('csv');
  document.addEventListener('visibilitychange', () => { if (document.hidden) { pause(); persist(); } });
  window.addEventListener('pagehide', persist);
  new ResizeObserver(repaint).observe(board);
  const previous = readWork();
  regenerate(previous && !previous.fallback ? previous : defaults, previous?.step ?? null, previous?.fallback);
})();
