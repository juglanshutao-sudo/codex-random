(() => {
  'use strict';

  const { ROWS, PRESETS, newScore, validate, createHistory } = window.PianolaScore;
  const { createPlayer, makeMidi, makeStrip, makeWav } = window.PianolaInstrument;
  const byId = id => document.getElementById(id);
  const grid = byId('grid');
  const title = byId('score-title');
  const bpm = byId('bpm');
  const play = byId('play');
  const crank = byId('crank');
  const loop = byId('loop');
  const storageKey = 'paper-pianola.score.v1';
  const stepsPerBar = 8;
  const narrowScreen = window.matchMedia('(max-width: 600px)');
  let pageSize = narrowScreen.matches ? stepsPerBar : 2 * stepsPerBar;
  const pad = value => String(value).padStart(2, '0');
  const presets = new Map(PRESETS.map(({ id }) => [id, newScore(id)]));
  let initial = presets.get('night-train');
  let loadMessage = '';
  let sessionOnly = false;
  let saved;
  try {
    saved = localStorage.getItem(storageKey);
  } catch {
    sessionOnly = true;
    loadMessage = '此浏览器无法保存到本机，可导出纸带以保留作品。';
  }
  if (saved) {
    try { initial = validate(JSON.parse(saved)); }
    catch { loadMessage = '本机存档无法读取，已打开示例纸带。'; }
  }
  const history = createHistory(initial);
  const stepCount = initial.steps.length;
  function pageCount() { return Math.ceil(stepCount / pageSize); }
  let page = 0;
  let focusRow = 7;
  let focusStep = 0;
  let cursor = -1;
  let showHead = false;
  let turns = 0;
  let playing = false;
  let followPlayback = true;
  let timer;
  let lastBeat;
  let transportGeneration = 0;
  let player;
  let toastTimer;

  function toast(message) {
    clearTimeout(toastTimer);
    const status = byId('status');
    status.textContent = message;
    status.classList.add('visible');
    toastTimer = setTimeout(() => {
      status.classList.remove('visible');
      status.textContent = '';
    }, 3600);
  }

  function save() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(history.score));
      byId('save-state').textContent = '已存至本机';
    } catch {
      byId('save-state').textContent = '仅存于本次会话';
    }
  }

  function updateHead() {
    const current = showHead ? cursor : -1;
    for (const cell of grid.querySelectorAll('[data-step]')) {
      cell.classList.toggle('playing', Number(cell.dataset.step) === current);
    }
    byId('transport-position').textContent = pad(Math.max(0, cursor) + 1) + ' / ' + pad(stepCount);
    crank.style.setProperty('--turn', turns + 'deg');
  }

  function buildGrid() {
    const hadFocus = grid.contains(document.activeElement);
    const start = page * pageSize;
    const { steps } = history.score;
    const fragment = document.createDocumentFragment();
    function append(tag, className, label) {
      const node = document.createElement(tag);
      node.className = className;
      node.textContent = label;
      fragment.append(node);
      return node;
    }
    function markColumn(node, step) {
      node.dataset.step = step;
      if (step % 2 === 0) node.classList.add('beat-start');
      if (step % 4 === 0) node.classList.add('group-start');
      if (step % stepsPerBar === 0) node.classList.add('bar-start');
    }
    append('span', 'grid-corner', '');
    for (let step = start; step < start + pageSize; step++) {
      markColumn(append('span', 'step-label', pad(step + 1)), step);
    }
    for (let row = ROWS.length - 1; row >= 0; row--) {
      append('span', 'row-label', ROWS[row]);
      for (let step = start; step < start + pageSize; step++) {
        const cell = append('button', 'grid-cell', '');
        const punched = steps[step].includes(row);
        cell.type = 'button';
        markColumn(cell, step);
        cell.dataset.row = row;
        cell.classList.toggle('punched', punched);
        cell.setAttribute('aria-pressed', String(punched));
        cell.setAttribute('aria-label', '第 ' + (step + 1) + ' 步，' + ROWS[row]);
        cell.tabIndex = step === focusStep && row === focusRow ? 0 : -1;
      }
    }
    grid.style.setProperty('--columns', String(pageSize));
    grid.replaceChildren(fragment);
    const firstBar = start / stepsPerBar + 1;
    const lastBar = (start + pageSize) / stepsPerBar;
    const barRange = firstBar === lastBar ? firstBar : firstBar + '–' + lastBar;
    byId('page-index').textContent = pad(page + 1) + ' / ' + pad(pageCount());
    byId('measure-range').textContent = '第 ' + barRange + ' 小节';
    byId('page-prev').disabled = page === 0;
    byId('page-next').disabled = page === pageCount() - 1;
    updateHead();
    if (hadFocus) grid.querySelector('[tabindex="0"]').focus({ preventScroll: true });
  }

  function turnPage(nextPage, automatic = false) {
    if (nextPage === page || nextPage < 0 || nextPage >= pageCount()) return;
    if (playing && !automatic) followPlayback = false;
    page = nextPage;
    focusStep = page * pageSize + focusStep % pageSize;
    buildGrid();
  }

  narrowScreen.addEventListener('change', event => {
    const headOnPage = showHead && Math.floor(cursor / pageSize) === page;
    const keepHead = headOnPage && followPlayback && !grid.contains(document.activeElement);
    const anchor = keepHead ? cursor : focusStep;
    pageSize = event.matches ? stepsPerBar : 2 * stepsPerBar;
    page = Math.floor(anchor / pageSize);
    if (Math.floor(focusStep / pageSize) !== page) focusStep = anchor;
    if (playing && showHead && Math.floor(cursor / pageSize) !== page) followPlayback = false;
    buildGrid();
  });

  function refresh() {
    const score = history.score;
    if (document.activeElement !== title) title.value = score.title;
    bpm.value = score.bpm;
    byId('bpm-value').textContent = score.bpm;
    const count = score.steps.reduce((total, chord) => total + chord.length, 0);
    byId('count').textContent = count;
    byId('clear').disabled = count === 0;
    byId('undo').disabled = !history.canUndo;
    byId('redo').disabled = !history.canRedo;
    const saved = JSON.stringify(score);
    for (const button of byId('presets').querySelectorAll('[data-preset]')) {
      const selected = JSON.stringify(presets.get(button.dataset.preset)) === saved;
      button.classList.toggle('selected', selected);
      button.setAttribute('aria-pressed', String(selected));
    }
  }

  function changed(rebuild = true) {
    if (rebuild) buildGrid();
    refresh();
    save();
  }

  function changeFocus(cell) {
    const previous = grid.querySelector('[tabindex="0"]');
    if (previous) previous.tabIndex = -1;
    cell.tabIndex = 0;
    focusStep = Number(cell.dataset.step);
    focusRow = Number(cell.dataset.row);
  }
  grid.addEventListener('focusin', event => {
    if (event.target.matches('.grid-cell')) changeFocus(event.target);
  });
  grid.addEventListener('keydown', event => {
    if (!event.target.matches('.grid-cell')) return;
    let step = focusStep;
    let row = focusRow;
    switch (event.key) {
      case 'ArrowLeft': step--; break;
      case 'ArrowRight': step++; break;
      case 'ArrowUp': row++; break;
      case 'ArrowDown': row--; break;
      case 'Home': step = event.ctrlKey || event.metaKey ? 0 : page * pageSize; break;
      case 'End': step = event.ctrlKey || event.metaKey ? stepCount - 1 : (page + 1) * pageSize - 1; break;
      default: return;
    }
    event.preventDefault();
    step = Math.max(0, Math.min(stepCount - 1, step));
    row = Math.max(0, Math.min(ROWS.length - 1, row));
    turnPage(Math.floor(step / pageSize));
    const cell = grid.querySelector('.grid-cell[data-step="' + step + '"][data-row="' + row + '"]');
    cell.focus();
  });

  async function unlockSound() {
    try {
      if (!player) player = createPlayer();
      await player.resume();
      return true;
    } catch {
      toast('浏览器未能开启声音。你仍可以编辑纸带或导出音频。');
      return false;
    }
  }

  async function preview(chord) {
    const generation = transportGeneration;
    if (chord.length && await unlockSound() && generation === transportGeneration) player.play(chord);
  }

  grid.addEventListener('click', event => {
    const cell = event.target.closest('.grid-cell');
    if (!cell) return;
    changeFocus(cell);
    history.toggle(focusStep, focusRow);
    const punched = history.score.steps[focusStep].includes(focusRow);
    cell.classList.toggle('punched', punched);
    cell.setAttribute('aria-pressed', String(punched));
    if (punched && !playing) preview([focusRow]);
    changed(false);
  });
  byId('page-prev').addEventListener('click', () => turnPage(page - 1));
  byId('page-next').addEventListener('click', () => turnPage(page + 1));

  function playState(value) {
    playing = value;
    play.classList.toggle('is-playing', value);
    play.setAttribute('aria-pressed', String(value));
    play.querySelector('.play-text').textContent = value ? '暂停' : '播放';
  }

  function pause(letNotesRing = false) {
    clearTimeout(timer);
    lastBeat = undefined;
    transportGeneration++;
    playState(false);
    if (player && !letNotesRing) player.stop();
  }

  function moveHead(step, direction) {
    cursor = step;
    showHead = true;
    turns += direction * 22.5;
    if ((!playing || followPlayback) && Math.floor(step / pageSize) !== page) {
      turnPage(Math.floor(step / pageSize), true);
    }
    else updateHead();
  }

  function advance(direction = 1) {
    if (cursor === -1) return direction > 0 ? 0 : stepCount - 1;
    return (cursor + direction + stepCount) % stepCount;
  }

  // Each of the 32 columns is an eighth note, two columns per beat.
  function stepLength() { return 30000 / Number(bpm.value); }

  function scheduleTick() {
    clearTimeout(timer);
    if (!playing || lastBeat === undefined) return;
    const due = lastBeat + stepLength();
    timer = setTimeout(() => tick(due), Math.max(0, due - performance.now()));
  }

  function tick(time) {
    if (!playing) return;
    if (cursor === stepCount - 1 && loop.getAttribute('aria-pressed') === 'false' && lastBeat !== undefined) {
      pause(true);
      return;
    }
    const next = advance();
    moveHead(next, 1);
    const chord = history.score.steps[next];
    if (chord.length) player.play(chord);
    // Keep time against the beat clock, but avoid bursts after a suspended tab.
    lastBeat = Math.max(time, performance.now() - stepLength() / 2);
    scheduleTick();
  }

  async function togglePlayback() {
    if (playing) { pause(); return; }
    const generation = ++transportGeneration;
    followPlayback = true;
    playState(true);
    const ready = await unlockSound();
    if (generation !== transportGeneration) return;
    if (ready) tick(performance.now());
    else pause();
  }

  play.addEventListener('click', togglePlayback);
  loop.setAttribute('aria-pressed', 'true');
  loop.addEventListener('click', () => {
    loop.setAttribute('aria-pressed', String(loop.getAttribute('aria-pressed') !== 'true'));
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && playing) pause();
  });

  function crankStep(direction) {
    if (playing) pause();
    moveHead(advance(direction), direction);
    preview(history.score.steps[cursor]);
  }

  let gesture;
  let suppressClick = false;
  function pointerAngle(event) {
    const rect = crank.getBoundingClientRect();
    return Math.atan2(event.clientY - rect.top - rect.height / 2, event.clientX - rect.left - rect.width / 2) * 180 / Math.PI;
  }
  crank.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    suppressClick = false;
    gesture = { id: event.pointerId, angle: pointerAngle(event), x: event.clientX, y: event.clientY, delta: 0 };
    crank.setPointerCapture(event.pointerId);
  });
  crank.addEventListener('pointermove', event => {
    if (gesture?.id !== event.pointerId) return;
    const angle = pointerAngle(event);
    gesture.delta += (angle - gesture.angle + 540) % 360 - 180;
    gesture.angle = angle;
    if (Math.hypot(event.clientX - gesture.x, event.clientY - gesture.y) < 6 && !suppressClick) return;
    suppressClick = true;
    while (Math.abs(gesture.delta) >= 22.5) {
      const direction = Math.sign(gesture.delta);
      crankStep(direction);
      gesture.delta -= direction * 22.5;
    }
  });
  crank.addEventListener('lostpointercapture', () => { gesture = undefined; });
  crank.addEventListener('click', event => {
    if (!suppressClick || event.detail === 0) crankStep(1);
    suppressClick = false;
  });
  let wheelTime = -Infinity;
  crank.addEventListener('wheel', event => {
    event.preventDefault();
    const delta = event.deltaY || event.deltaX;
    if (delta && performance.now() - wheelTime >= 70) {
      crankStep(Math.sign(delta));
      wheelTime = performance.now();
    }
  }, { passive: false });
  crank.addEventListener('keydown', event => {
    if (!['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown'].includes(event.key)) return;
    event.preventDefault();
    crankStep(['ArrowLeft', 'ArrowDown'].includes(event.key) ? -1 : 1);
  });

  function commitTitle() {
    const name = title.value.trim() || '未命名纸带';
    title.value = name;
    if (history.replace({ ...history.score, title: name })) changed(false);
  }
  title.addEventListener('change', commitTitle);
  window.addEventListener('pagehide', () => {
    if (document.activeElement === title) commitTitle();
  });
  title.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) title.blur();
  });
  bpm.addEventListener('input', () => {
    byId('bpm-value').textContent = bpm.value;
    scheduleTick();
  });
  bpm.addEventListener('change', () => {
    if (history.replace({ ...history.score, bpm: Number(bpm.value) })) changed(false);
  });
  function rewind() {
    pause();
    cursor = -1;
    showHead = false;
    page = 0;
    focusStep %= pageSize;
    turns = 0;
  }

  function replaceScore(score) {
    if (history.replace(score)) {
      rewind();
      changed();
    }
  }
  byId('presets').addEventListener('click', event => {
    const button = event.target.closest('[data-preset]');
    if (button && presets.has(button.dataset.preset)) replaceScore(presets.get(button.dataset.preset));
  });
  byId('clear').addEventListener('click', () => {
    const score = history.score;
    replaceScore({ ...score, steps: score.steps.map(() => []) });
    toast('已清空音符，可撤销。');
  });
  function restore(action) {
    if (history[action]()) { pause(); changed(); }
  }
  byId('undo').addEventListener('click', () => restore('undo'));
  byId('redo').addEventListener('click', () => restore('redo'));
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.isComposing || document.querySelector('dialog[open]')) return;
    if (event.target.closest('input, textarea, select, [contenteditable="true"]')) return;
    const key = event.key.toLowerCase();
    if ((event.ctrlKey || event.metaKey) && !event.altKey && (key === 'z' || key === 'y')) {
      event.preventDefault();
      restore(key === 'y' || event.shiftKey ? 'redo' : 'undo');
    } else if (event.code === 'Space' && !event.repeat && !event.target.closest('button, a, [role="button"]')) {
      event.preventDefault();
      togglePlayback();
    }
  });

  const formats = {
    wav: ['wav', makeWav],
    midi: ['mid', makeMidi],
    strip: ['svg', makeStrip],
    json: ['json', score => new Blob([JSON.stringify(score, null, 2)], { type: 'application/json' })]
  };
  for (const name of ['export', 'help']) {
    const dialog = byId(name + '-dialog');
    byId(name).addEventListener('click', () => dialog.showModal());
    byId(name + '-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
    });
  }
  byId('export-dialog').addEventListener('click', event => {
    const button = event.target.closest('[data-format]');
    if (!button) return;
    const score = history.score;
    try {
      const [extension, encode] = formats[button.dataset.format];
      const url = URL.createObjectURL(encode(score));
      const link = document.createElement('a');
      link.href = url;
      link.download = score.title.replace(/[\\/:*?"<>|]/g, '_') + '.' + extension;
      link.hidden = true;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      byId('export-dialog').close();
      toast('已导出 ' + link.download);
    } catch {
      toast('导出失败，请重试。');
    }
  });
  const fileInput = byId('import-file');
  byId('load').addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0];
    fileInput.value = '';
    if (!file) return;
    try {
      if (file.size > 1000000) throw new Error('oversized');
      const score = validate(JSON.parse(await file.text()));
      replaceScore(score);
      toast('已载入「' + score.title + '」。');
    } catch {
      toast('无法载入此文件，请选择有效的纸带 JSON 文件。');
    }
  });

  buildGrid();
  refresh();
  playState(false);
  if (loadMessage) {
    toast(loadMessage);
    byId('save-state').textContent = sessionOnly ? '仅存于本次会话' : '已打开示例纸带';
  } else save();
})();
