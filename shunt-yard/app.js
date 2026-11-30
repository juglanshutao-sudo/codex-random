(() => {
  'use strict';

  const engine = window.YardEngine;
  const drawing = window.YardDrawing;
  const $ = id => document.getElementById(id);
  const letter = track => 'ABC'[track];
  const pad = value => String(value).padStart(2, '0');
  const icon = id => '<svg class="ico" aria-hidden="true"><use href="#i-' + id + '"/></svg>';
  const storageKey = 'switchback.shunt-yard.v1';
  function localDate() {
    const now = new Date();
    return [now.getFullYear(), pad(now.getMonth() + 1), pad(now.getDate())].join('-');
  }
  // Separate records keep a change in one tab from overwriting another shift.
  // The memory copy also supports browsers that disable local file storage.
  const memory = new Map();
  function read(key, fallback) {
    try {
      const value = localStorage.getItem(storageKey + '.' + key);
      if (value !== null) memory.set(key, JSON.parse(value));
    } catch { /* Keep the in-memory record. */ }
    return memory.has(key) ? memory.get(key) : fallback;
  }

  function write(key, value) {
    memory.set(key, value);
    try { localStorage.setItem(storageKey + '.' + key, JSON.stringify(value)); }
    catch { /* The shift remains playable in this tab. */ }
  }

  const activeId = read('active', '');
  const customLevels = new Map();
  function loadTickets() {
    const prefix = storageKey + '.ticket.';
    try {
      for (const key of Object.keys(localStorage)) {
        if (!key.startsWith(prefix)) continue;
        const code = key.slice(prefix.length);
        if (!customLevels.has(code)) {
          const order = engine.redeem(code);
          if (order) customLevels.set(code, order);
        }
      }
    } catch { /* Current-tab tickets remain available. */ }
  }
  loadTickets();
  let daily = engine.getDaily(localDate());
  const catalog = () => [...engine.levels, daily, ...customLevels.values()];
  let level = catalog().find(item => item.id === activeId) ||
    (typeof activeId === 'string' && activeId.startsWith('daily-') ? daily : engine.levels[0]);
  let history = [];
  let tracks;
  let selected = null;
  let hinted = null;
  let notice = '';
  let lastMove = null;
  let sound = read('sound', false) === true;
  let audio;
  const dialog = $('dialog');

  function restore() {
    tracks = level.initial;
    history = [];
    const savedMoves = read('run.' + level.id, []);
    if (Array.isArray(savedMoves)) {
      for (const move of savedMoves) {
        if (engine.won(tracks, level.target)) break;
        const next = engine.apply(tracks, move);
        if (!next) break;
        history.push({tracks, move});
        tracks = next;
      }
    }
    clearSelection();
    notice = '';
    lastMove = null;
  }

  function persistRun() {
    write('run.' + level.id, history.map(entry => entry.move));
    write('active', level.id);
  }

  function clearSelection() { selected = null; hinted = null; }

  function destinations() {
    if (!selected) return [];
    return engine.moves(tracks)
      .filter(move => move.from === selected.from && move.count === selected.count)
      .map(move => move.to);
  }

  function renderTicket() {
    const fixed = engine.levels.indexOf(level);
    const custom = Boolean(level.code);
    const serial = custom ? String([...customLevels.keys()].indexOf(level.code) + 1).padStart(3, '0') : '';
    $('shift-id').textContent = custom ? 'U' + serial : fixed < 0 ? 'DAY' : pad(fixed + 1);
    $('ticket-no').textContent = custom ? 'Nº U' + serial : fixed < 0 ? 'D / ' + level.id.slice(-5).replace('-', '.') : 'Nº ' + String(fixed + 1).padStart(3, '0');
    $('shift-name').textContent = level.title;
    let placed = 0;
    const list = $('ticket-list');
    list.replaceChildren();
    $('punch').replaceChildren();
    level.target.forEach((id, index) => {
      const car = drawing.cars[id];
      const correct = tracks[0][tracks[0].length - 5 + index] === id;
      if (correct) placed++;
      const row = document.createElement('li');
      const tag = document.createElement('span');
      tag.className = 'car-tag';
      tag.textContent = id;
      tag.style.backgroundColor = car.color;
      tag.style.color = car.ink;
      const pos = document.createElement('span');
      pos.className = 'pos';
      pos.textContent = pad(index + 1);
      const name = document.createElement('span');
      name.className = 'car-name';
      name.textContent = car.name;
      const status = document.createElement('span');
      status.className = 'match' + (correct ? ' yes' : '');
      status.setAttribute('role', 'img');
      status.setAttribute('aria-label', correct ? '已就位' : '待调车');
      status.innerHTML = correct ? icon('check') : '';
      row.append(pos, tag, name, status);
      list.append(row);
      const punch = document.createElement('i');
      if (correct) punch.className = 'on';
      $('punch').append(punch);
    });
    $('placed').textContent = placed;
  }

  function renderHistory() {
    const list = $('history');
    $('history-count').textContent = pad(history.length);
    if (list.hidden) return;
    list.replaceChildren();
    if (!history.length) {
      const row = document.createElement('li');
      row.textContent = '本班尚无调车记录。';
      list.append(row);
      return;
    }
    history.forEach(({tracks: previous, move}, index) => {
      const row = document.createElement('li');
      const seq = document.createElement('span');
      seq.className = 'history-index';
      seq.textContent = pad(index + 1);
      const cars = previous[move.from].slice(0, move.count).join('、');
      row.append(seq, letter(move.from) + ' → ' + letter(move.to) + ' 股道　' + cars + ' 号车');
      list.prepend(row);
    });
  }

  function renderSound() {
    $('sound').setAttribute('aria-pressed', String(sound));
    $('sound').innerHTML = icon(sound ? 'sound' : 'mute') + '<span>音效' + (sound ? '开' : '关') + '</span>';
  }

  function render() {
    const won = engine.won(tracks, level.target);
    const possible = destinations();
    drawing.render($('diagram'), {tracks, selected, possible, onCar, onTrack, locked: won, lastMove});
    lastMove = null;
    $('steps').textContent = pad(history.length);
    $('optimum').textContent = level.optimum;
    $('undo').disabled = !history.length;
    $('reset').disabled = !history.length && !selected;
    $('hint').disabled = won;
    const message = won ? '编组完成，A 股道货列已就绪。' :
      notice || (selected ? '已选 ' + selected.count + ' 节。选择调入股道。' : '点选车厢，连同它左侧的车厢一起牵出。');
    $('dispatch-message').textContent = message;
    const container = $('destinations');
    container.replaceChildren();
    for (const to of possible) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'dest';
      button.textContent = letter(to);
      button.dataset.to = to;
      button.dataset.hinted = String(hinted?.to === to);
      button.setAttribute('aria-label', '调入 ' + letter(to) + ' 股道');
      button.addEventListener('click', () => onTrack(to));
      container.append(button);
    }
    renderTicket();
    renderHistory();
    renderSound();
  }

  function select(from, index) {
    const count = index + 1;
    if (count > 3) {
      notice = '机车一次最多牵出左侧 3 节。';
      render();
      return;
    }
    if (selected?.from === from && selected.count === count) {
      clearSelection();
      notice = '';
    } else {
      selected = {from, count};
      hinted = null;
      notice = destinations().length ? '' : '其他股道余位不足。请少选几节，或再点一次取消。';
    }
    render();
  }

  function onCar(track, index) {
    if (engine.won(tracks, level.target)) return;
    if (selected && selected.from !== track) onTrack(track);
    else select(track, index);
  }

  function onTrack(to) {
    if (engine.won(tracks, level.target)) return;
    if (!selected) {
      if (tracks[to].length) select(to, 0);
      else {
        notice = '这条股道为空，请从有车厢的股道选车。';
        render();
      }
      return;
    }
    if (selected.from === to) {
      clearSelection();
      notice = '';
      render();
      return;
    }
    const move = {...selected, to};
    const next = engine.apply(tracks, move);
    if (!next) {
      notice = letter(to) + ' 股道仅余 ' + (engine.capacities[to] - tracks[to].length) + ' 个车位，放不下所选车组。';
      render();
      return;
    }
    lastMove = {...move, ids: tracks[move.from].slice(0, move.count)};
    history.push({tracks, move});
    tracks = next;
    clearSelection();
    notice = '已将 ' + move.count + ' 节车从 ' + letter(move.from) + ' 调入 ' + letter(to) + '。可继续选车。';
    const won = engine.won(tracks, level.target);
    if (won) write('best.' + level.id, Math.min(read('best.' + level.id, Infinity), history.length));
    persistRun();
    render();
    playSound(won ? 'win' : 'move');
    if (won) showWin();
  }

  function playSound(kind) {
    if (!sound) return;
    try {
      audio ||= new (window.AudioContext || window.webkitAudioContext)();
      if (audio.state !== 'running') audio.resume().catch(() => {});
      const notes = kind === 'win' ? [392, 494, 587] : [125, 190];
      notes.forEach((hz, index) => {
        const at = audio.currentTime + index * (kind === 'win' ? .12 : .075);
        const osc = audio.createOscillator();
        const volume = audio.createGain();
        osc.type = kind === 'win' ? 'sine' : 'triangle';
        osc.frequency.setValueAtTime(hz, at);
        volume.gain.setValueAtTime(.0001, at);
        volume.gain.exponentialRampToValueAtTime(.065, at + .008);
        volume.gain.exponentialRampToValueAtTime(.0001, at + .15);
        osc.connect(volume).connect(audio.destination);
        osc.start(at);
        osc.stop(at + .18);
      });
    } catch { /* Audio is optional. */ }
  }

  function undo() {
    if (!history.length) return;
    tracks = history.pop().tracks;
    clearSelection();
    notice = '已撤销上一步，可重新选车。';
    persistRun();
    render();
  }

  function showHint() {
    const move = engine.hint(tracks, level.target);
    if (!move) return;
    selected = {from: move.from, count: move.count};
    hinted = move;
    notice = '最短解提示：' + letter(move.from) + ' 道左侧 ' + move.count + ' 节调入 ' + letter(move.to) + ' 道。';
    render();
  }

  function showDialog(label, title, body) {
    $('dialog-content').innerHTML = '<p class="micro">' + label + '</p><h2 id="dialog-title">' + title + '</h2>' + body;
    if (!dialog.open) dialog.showModal();
    $('close-dialog').focus({preventScroll:true});
  }

  function startLevel(other) {
    level = other;
    restore();
    write('active', level.id);
    if (dialog.open) dialog.close();
    render();
  }

  function showShifts() {
    daily = engine.getDaily(localDate());
    loadTickets();
    const levels = catalog();
    showDialog('SHIFT ROSTER', '选择班次', '<div class="shift-list"></div><p class="daily-note">每个班次单独保存进度。每日班次随本地日期更新。</p>');
    const list = dialog.querySelector('.shift-list');
    levels.forEach((item, index) => {
      const button = document.createElement('button');
      const best = read('best.' + item.id, null);
      const progress = read('run.' + item.id, [])?.length;
      const dailyShift = index === engine.levels.length;
      button.className = 'level-row';
      button.type = 'button';
      button.dataset.level = item.id;
      button.setAttribute('aria-current', String(item.id === level.id));
      const tag = item.code ? 'U' + String(index - engine.levels.length).padStart(3, '0') : dailyShift ? 'DAY' : pad(index + 1);
      const title = item.code ? '自编 · ' + item.target.join('·') : item.title;
      button.innerHTML = '<span class="num">' + tag + '</span><b>' + title +
        '</b><span class="meta"></span>';
      const suffix = best ? '纪录 ' + best + ' 步' : progress ? '进行中' : '最短 ' + item.optimum + ' 步';
      button.querySelector('.meta').textContent = (dailyShift ? item.id.slice(-5) + ' · ' : '') + suffix;
      button.addEventListener('click', () => startLevel(item));
      list.append(button);
    });
  }

  function showWin() {
    const optimal = history.length === level.optimum;
    showDialog('DISPATCH COMPLETE', '编组完成', '<div class="win-mark">' + pad(history.length) +
      ' <small>步</small></div><p>' + level.title + '的货列已编组就绪。' +
      (optimal ? '本次达到最短解。' : '本班最短解为 ' + level.optimum + ' 步。') +
      '</p><div class="dialog-actions"><button class="tool" id="see-yard">查看货场</button><button class="tool primary" id="next-shift">选择班次</button></div>');
    $('see-yard').onclick = () => dialog.close();
    $('next-shift').onclick = showShifts;
  }

  $('manual').onclick = () => showDialog('FIELD MANUAL', '值班手册',
    '<ol class="manual-list"><li><b>核对编组单。</b> A 股道必须停满五节，编号从左侧道岔到右侧车挡，与单上 01 至 05 的顺序一致。</li>' +
    '<li><b>点车厢选组。</b> 点某节车，就会选中同一股道从最左端到它的所有车厢，每次最多三节。再点一次可取消。</li>' +
    '<li><b>点另一条股道调入。</b> 车组整体移到该道左端，顺序保持。A、B、C 三道分别容纳 5、3、3 节。一次转移计一步。</li></ol>' +
    '<p>编组单上的勾表示该车已在最终车位。提示会选中最短解的下一组车，点目标股道即可执行。</p><p>键盘可用 Tab 切换、Enter 或空格操作、Esc 取消选车或关闭手册。</p>');
  $('shifts').onclick = showShifts;
  $('studio').onclick = () => window.YardStudio.open({
    dialog, tracks, cars: drawing.cars, engine,
    onPlay(order) {
      customLevels.set(order.code, order);
      write('ticket.' + order.code, true);
      startLevel(order);
    }
  });
  $('undo').onclick = undo;
  $('hint').onclick = showHint;
  $('reset').onclick = () => {
    showDialog('RESET SHIFT', '从头调度本班？', '<p>本班将回到初始车位，最佳步数仍会保留。</p><div class="dialog-actions"><button class="tool" id="cancel-reset">继续本班</button><button class="tool primary" id="confirm-reset">重新开始</button></div>');
    $('cancel-reset').onclick = () => dialog.close();
    $('confirm-reset').onclick = () => {
      write('run.' + level.id, []);
      startLevel(level);
    };
  };
  $('sound').onclick = () => { sound = !sound; write('sound', sound); renderSound(); if (sound) playSound('move'); };
  $('history-toggle').onclick = () => {
    $('history').hidden = !$('history').hidden;
    $('history-toggle').setAttribute('aria-expanded', String(!$('history').hidden));
    renderHistory();
  };
  $('close-dialog').onclick = () => dialog.close();
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !dialog.open && selected) {
      clearSelection();
      notice = '';
      render();
    }
  });
  window.addEventListener('storage', event => {
    if (event.key === storageKey + '.run.' + level.id) {
      restore();
      render();
    } else if (event.key === storageKey + '.sound') {
      sound = read('sound', false) === true;
      renderSound();
    }
  });
  restore();
  render();
})();
