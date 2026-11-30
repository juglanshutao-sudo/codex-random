(() => {
  'use strict';

  const { levels, CAPS, HEAD_CAP, legalMoves, apply, solve, won } = YardEngine;
  const $ = id => document.getElementById(id);
  const letters = ['A', 'B', 'C'];
  const pad = n => String(n).padStart(2, '0');
  const key = 'switchback-rail.night-switchyard.v1';
  const icons = {
    book:'<path d="M2 4q4-2 8 1 4-3 8-1v12q-4-2-8 1-4-3-8-1zM10 5v12"/>',
    mute:'<path d="M2 8h3l4-4v12l-4-4H2zM13 7l5 6m0-6-5 6"/>',
    sound:'<path d="M2 8h3l4-4v12l-4-4H2zM12 7q3 3 0 6m2-9q6 6 0 12"/>',
    grid:'<path d="M2.5 3.5h5v5h-5zM12 3.5h5v5h-5zM2.5 12h5v5h-5zM12 12h5v5h-5z"/>',
    down:'<path d="m5 8 5 5 5-5"/>',
    switch:'<path d="M2 15h5l7-9h4M2 10h5l4-5M11 15h7"/>',
    right:'<path d="M3 10h14m-5-5 5 5-5 5"/>', left:'<path d="M17 10H3m5-5-5 5 5 5"/>',
    engine:'<path d="M2 13V6h6l2 4h5l3 3v2H2zM5 8h2M2 16h16"/><circle cx="5" cy="16" r="1.1"/><circle cx="14" cy="16" r="1.1"/>',
    bulb:'<path d="M7 13c0-2-2.5-2.5-2.5-6a5.5 5.5 0 0 1 11 0c0 3.5-2.5 4-2.5 6zM7.5 16h5m-4 2h3"/>',
    undo:'<path d="m7 4-5 5 5 5M2 9h9c5 0 6 2 6 6"/>',
    reset:'<path d="M3 9a7 7 0 1 1 .5 5M3 3v6h6"/>',
    close:'<path d="m4 4 12 12m0-12L4 16"/>',
    film:'<path d="M2 4h16v12H2zM2 7h16M6 4v3m4-3v3m4-3v3m-6 3 4 2-4 2z"/>',
    download:'<path d="M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4"/>',
    ticket:'<path d="M2 5h16v3a2 2 0 0 0 0 4v3H2v-3a2 2 0 0 0 0-4zM12 6v2m0 2v2m0 2v1"/>'
  };

  function drawIcon(el) {
    const shape = icons[el.dataset.icon];
    if (shape) el.innerHTML = '<svg viewBox="0 0 20 20" aria-hidden="true">' + shape + '</svg>';
  }
  document.querySelectorAll('i[data-icon]').forEach(drawIcon);

  function readSave() {
    try { return JSON.parse(localStorage.getItem(key)) || {}; } catch { return {}; }
  }
  const loaded = readSave();
  const records = {};
  const scores = {};
  function restore(level, saved) {
    const list = saved?.moves?.[level.id];
    let current = level.start;
    const history = [];
    if (Array.isArray(list)) {
      for (const move of list) {
        if (won(current, level.target)) break;
        const next = apply(current, move);
        if (!next) break;
        history.push({ state: current, move });
        current = next;
      }
    }
    records[level.id] = { state:current, history };
    const best = saved?.best?.[level.id];
    if (Number.isSafeInteger(best) && best > 0) scores[level.id] = best;
    else delete scores[level.id];
  }
  for (const entry of levels) restore(entry, loaded);
  let level = levels.find(item => item.id === loaded?.active) || levels[0];
  let track = 0;
  let count = 1;
  let hint = null;
  let frame = 0;
  let motion = null;
  let tableView = false;
  let storageWorks = true;
  const optimums = new Map();
  const record = () => records[level.id];
  const state = () => record().state;
  const isWon = () => won(state(), level.target);
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

  function persist(activeOnly=false) {
    try {
      // Read the other shifts again so a second tab can keep its own active game.
      const latest = readSave();
      const moves = { ...latest?.moves };
      if (!activeOnly) moves[level.id] = record().history.map(step => step.move);
      const best = { ...latest?.best };
      if (scores[level.id]) best[level.id] = Math.min(scores[level.id], best[level.id] || Infinity);
      localStorage.setItem(key, JSON.stringify({ active:level.id, moves, best }));
      storageWorks = true;
    } catch { storageWorks = false; }
  }

  function optimum() {
    if (!optimums.has(level.id)) optimums.set(level.id, solve(level.start, level.target).length);
    return optimums.get(level.id);
  }
  function carTags(cars, mini=false) {
    return cars.map(id => '<span class="' + (mini ? 'mini-car' : 'car-tag') + '" style="--car:' + YardArt.colors[id] + '">' + pad(id) + '</span>').join('');
  }
  function compareOrder(row, target) {
    const width = Math.max(row.length, target.length);
    const blanks = n => '<span class="empty-slot" aria-hidden="true"></span>'.repeat(n);
    let matched = 0;
    while (matched < Math.min(row.length, target.length) && row.at(-1-matched) === target.at(-1-matched)) matched++;
    $('target').innerHTML = blanks(width-target.length) + carTags(target);
    $('current-order').innerHTML = blanks(width-row.length) + carTags(row);
    $('current-order').setAttribute('aria-label', 'A 股道当前车序：' + (row.map(pad).join('、') || '空线'));
    $('aligned').textContent = '车尾已对齐 ' + matched + '/' + target.length;
  }
  function listRows() {
    return [state().head, ...state().tracks].map((cars, i) => {
      const title = i ? letters[i-1] + ' 股道' : '牵出线';
      return '<div class="line-row"><b>' + title + '</b><span class="list-cars">' + (carTags(cars, true) || '空线') + '</span><small>' + cars.length + ' / ' + (i ? CAPS[i-1] : HEAD_CAP) + '</small></div>';
    }).join('');
  }
  function drawScene() {
    if (!tableView) YardArt.draw($('yard'), state(), { track, phase:0, motion });
  }
  function cancelMotion() {
    cancelAnimationFrame(frame);
    motion = null;
  }
  function open(id) {
    const dlg = $(id);
    if (!dlg.open) dlg.showModal();
  }

  function render(message) {
    const index = levels.indexOf(level);
    const current = state();
    const finished = isWon();
    $('shift-index').textContent = pad(index+1) + ' / ' + pad(levels.length);
    $('serial').textContent = 'NS–' + pad(index+1);
    $('shift-name').textContent = '第 ' + pad(index+1) + ' 班 · ' + level.name;
    compareOrder(current.tracks[0], level.target);
    $('move-total').textContent = pad(record().history.length);
    $('optimum').textContent = pad(optimum());
    $('head-cars').innerHTML = carTags(current.head, true) || '空线';
    $('head-cap').textContent = current.head.length + ' / ' + HEAD_CAP + ' 节';
    $('track-list').innerHTML = listRows();
    $('yard').setAttribute('aria-label', '西编组场。' + current.tracks.map((row,i) => letters[i] + ' 股道从左到右 ' + (row.map(pad).join('、') || '空线')).join('。'));
    for (const el of $('track-buttons').children) {
      const i = +el.dataset.track;
      el.setAttribute('aria-pressed', i === track);
      el.setAttribute('aria-label', letters[i] + ' 股道，' + current.tracks[i].length + ' 节，最多 ' + CAPS[i] + ' 节');
      el.querySelector('small').textContent = current.tracks[i].length + '/' + CAPS[i];
    }
    for (const el of $('count-buttons').children) el.setAttribute('aria-pressed', +el.dataset.count === count);
    const allowed = legalMoves(current).filter(move => move.track === track && move.count === count);
    for (const dir of ['pull','push']) {
      $(dir).disabled = Boolean(motion) || finished || !allowed.some(move => move.dir === dir);
      $(dir).classList.toggle('suggested', Boolean(hint && hint.dir === dir));
    }
    $('undo').disabled = !record().history.length || Boolean(motion);
    $('hint').disabled = Boolean(motion);
    $('hint').childNodes[1].textContent = finished ? '查看发车单' : '给我提示';
    const reason = '这个节数超过了可移动车厢或空位，请减少节数或换一条股道。';
    const status = message || (finished ? 'A 股道已编组完成。' : !allowed.length ? reason : !record().history.length ? level.brief : letters[track] + ' 股道已接通，当前选择 ' + count + ' 节。');
    $('game-status').textContent = status + (storageWorks ? '' : ' 当前浏览器未能保存进度。');
    drawScene();
  }

  function winSlip() {
    const used = record().history.length;
    $('win-order').innerHTML = carTags(level.target);
    $('win-copy').textContent = '第 ' + pad(levels.indexOf(level)+1) + ' 班「' + level.name + '」已在 A 股道编好。共用 ' + used + ' 步，' +
      (used === optimum() ? '正好是最短解。' : '最短解为 ' + optimum() + ' 步。');
    $('next').firstChild.textContent = levels.indexOf(level) === levels.length-1 ? '查看班次' : '下一班';
    open('win-modal');
  }
  function execute(dir) {
    if (motion || isWon()) return;
    const move = { track, count, dir };
    const previous = state();
    const next = apply(previous, move);
    if (!next) return;
    const cars = dir === 'pull' ? previous.tracks[track].slice(0,count) : previous.head.slice(-count);
    const report = (dir === 'pull' ? '从 ' + letters[track] + ' 股道拉出 ' : '向 ' + letters[track] + ' 股道推入 ') + cars.map(pad).join('、') + ' 号车。';
    record().history.push({ state:previous, move });
    record().state = next;
    hint = null;
    const finished = isWon();
    if (finished) scores[level.id] = Math.min(scores[level.id] || Infinity, record().history.length);
    persist();
    YardAudio.play(dir);
    const endMove = () => {
      motion = null;
      const firstCoupling = level === levels[0] && record().history.length === 1 && next.head.join() === '1,2';
      if (firstCoupling) { track = 0; count = 2; }
      render(finished ? '编组完成，A 股道准予发车。' : firstCoupling ? '01、02 已接上。A 道已接通，点「推入」挂到 03 前面。' : report);
      if (finished) {
        YardAudio.play('complete');
        if (!document.querySelector('dialog[open]')) winSlip();
      }
    };
    if (reduce.matches || tableView) { endMove(); return; }
    motion = { from:previous, to:next, move, progress:0 };
    render(report);
    const started = performance.now();
    function animate(now) {
      if (!motion) return;
      motion.progress = Math.min(1, (now-started)/650);
      if (motion.progress === 1) endMove();
      else { drawScene(); frame = requestAnimationFrame(animate); }
    }
    frame = requestAnimationFrame(animate);
  }

  function choose(newTrack, newCount) {
    if (motion) return;
    track = newTrack;
    count = newCount;
    hint = null;
    YardAudio.play('select');
    render();
  }

  function showLevels() {
    $('levels-list').innerHTML = levels.map((entry,i) => {
      const progress = records[entry.id].history.length;
      const best = scores[entry.id];
      const note = best ? '最佳 ' + best + ' 步' : progress ? '已走 ' + progress + ' 步' : entry === level ? '当前班次' : '待调车';
      return '<button class="level-item" data-level="' + i + '"><strong>' + pad(i+1) + '</strong><b>' + entry.name + '</b><span>' + note + '</span></button>';
    }).join('');
    open('levels-modal');
  }
  function selectLevel(index) {
    cancelMotion();
    level = levels[index];
    if (storageWorks) restore(level, readSave());
    initialSelection();
    hint = null;
    persist(true);
    render();
  }
  function changeView(table) {
    tableView = table;
    $('scene-view').setAttribute('aria-pressed', !table);
    $('list-view').setAttribute('aria-pressed', table);
    $('yard').hidden = table;
    $('track-list').hidden = !table;
    drawScene();
  }

  const trackGroup = $('track-buttons'), countGroup = $('count-buttons');
  for (const [i, letter] of letters.entries()) {
    const button = document.createElement('button');
    button.dataset.track = i;
    button.innerHTML = '<b>' + letter + '</b><small></small>';
    button.onclick = () => choose(i, count);
    trackGroup.append(button);
  }
  for (const n of [1,2,3]) {
    const button = document.createElement('button');
    button.dataset.count = n;
    button.textContent = n;
    button.setAttribute('aria-label', n + ' 节车厢');
    button.onclick = () => choose(track, n);
    countGroup.append(button);
  }

  $('scene-view').onclick = () => changeView(false);
  $('list-view').onclick = () => changeView(true);
  $('yard').onclick = event => {
    const i = YardArt.trackAt($('yard'),event);
    if (i >= 0 && i < 3) choose(i, count);
  };
  $('manual-open').onclick = () => open('manual-modal');
  $('level-open').onclick = showLevels;
  for (const button of document.querySelectorAll('[data-close]')) button.onclick = () => button.closest('dialog').close();
  $('levels-list').onclick = event => {
    const button = event.target.closest('[data-level]');
    if (!button) return;
    $('levels-modal').close();
    selectLevel(+button.dataset.level);
  };
  $('audio').onclick = () => {
    const enabled = YardAudio.setEnabled(!YardAudio.enabled);
    $('audio').setAttribute('aria-pressed', enabled);
    $('audio').title = enabled ? '关闭声音' : '开启声音';
    $('audio').querySelector('span').textContent = enabled ? '声音开' : '声音关';
    const icon = $('audio').querySelector('i');
    icon.dataset.icon = enabled ? 'sound' : 'mute';
    drawIcon(icon);
    if (enabled) YardAudio.play('select');
    else if (!('AudioContext' in window || 'webkitAudioContext' in window)) render('此浏览器不支持合成音效。');
  };
  $('pull').onclick = () => execute('pull');
  $('push').onclick = () => execute('push');
  $('hint').onclick = () => {
    if (motion) return;
    if (isWon()) { winSlip(); return; }
    const route = solve(state(), level.target);
    if (!route?.length) { render('未找到路线，可以撤销一步再试。'); return; }
    hint = route[0];
    track = hint.track;
    count = hint.count;
    const dir = hint.dir === 'pull' ? '拉出' : '推入';
    render('提示：' + letters[track] + ' 股道，' + dir + ' ' + count + ' 节。由此处最少还需 ' + route.length + ' 步。');
  };
  $('undo').onclick = () => {
    if (motion) return;
    const step = record().history.pop();
    if (!step) return;
    record().state = step.state;
    hint = null; track = step.move.track; count = step.move.count;
    persist();
    YardAudio.play('undo');
    render('已撤销上一步调车。');
  };
  $('reset').onclick = () => open('reset-modal');
  $('reset-confirm').onclick = () => {
    $('reset-modal').close();
    cancelMotion();
    records[level.id] = { state:level.start, history:[] };
    persist();
    selectLevel(levels.indexOf(level));
  };
  $('next').onclick = () => {
    $('win-modal').close();
    const index = levels.indexOf(level) + 1;
    if (index < levels.length) selectLevel(index); else showLevels();
  };

  let replay = null;
  let replayFrame = 0;
  let playing = false;
  let exporting = false;
  function stopReplay() {
    cancelAnimationFrame(replayFrame);
    playing = false;
    $('replay-play').textContent = '播放';
  }
  function drawReplay(index, animation=null) {
    const end = replay.history.length;
    const snapshot = index < end ? replay.history[index].state : replay.endState;
    const last = index > 0 ? replay.history[index-1].move : null;
    const line = animation?.move.track ?? last?.track ?? 0;
    YardArt.draw($('replay-yard'), snapshot, { track:line, phase:0, motion:animation });
    $('replay-seek').value = index;
    $('replay-position').textContent = pad(index) + ' / ' + pad(end);
    $('replay-caption').textContent = last
      ? '第 ' + index + ' 步 · ' + letters[last.track] + ' 道' + (last.dir === 'pull' ? '拉出 ' : '推入 ') + last.count + ' 节' + (index === end ? ' · 准予发车' : '')
      : replay.level.name + ' · 调车前';
  }
  $('replay-open').onclick = () => {
    $('win-modal').close();
    replay = { level, history:record().history.slice(), endState:state() };
    $('replay-seek').max = replay.history.length;
    if (!exporting) $('replay-status').textContent = '';
    open('replay-modal');
    drawReplay(0);
  };
  $('replay-modal').addEventListener('close', stopReplay);
  $('replay-seek').oninput = () => { stopReplay(); drawReplay(+$('replay-seek').value); };
  $('replay-play').onclick = () => {
    if (playing) { stopReplay(); drawReplay(+$('replay-seek').value); return; }
    let index = +$('replay-seek').value;
    const end = replay.history.length;
    if (index === end) index = 0;
    drawReplay(index);
    playing = true;
    $('replay-play').textContent = '暂停';
    let started = performance.now();
    function advance(now) {
      if (!playing) return;
      const elapsed = now-started;
      if (elapsed >= 950) {
        drawReplay(++index);
        if (index === end) { stopReplay(); return; }
        started = now;
      } else if (elapsed < 700 && !reduce.matches) {
        const step = replay.history[index];
        const to = index+1 === end ? replay.endState : replay.history[index+1].state;
        drawReplay(index, { from:step.state, to, move:step.move, progress:elapsed/700 });
      } else if (elapsed >= 700) drawReplay(index+1);
      replayFrame = requestAnimationFrame(advance);
    }
    replayFrame = requestAnimationFrame(advance);
  };
  $('gif-export').onclick = async () => {
    if (exporting || !replay) return;
    const shipment = replay;
    exporting = true;
    $('gif-export').disabled = true;
    $('replay-status').textContent = '正在生成 GIF…';
    try {
      const blob = await YardReplay.exportGif({ ...shipment, onProgress:fraction => {
        $('replay-status').textContent = '正在生成 ' + Math.round(fraction*100) + '%';
      }});
      const url = URL.createObjectURL(blob);
      const download = document.createElement('a');
      download.href = url;
      download.download = 'Night-Switchyard-' + shipment.level.id + '-' + shipment.history.length + '.gif';
      document.body.append(download);
      download.click();
      download.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      $('replay-status').textContent = 'GIF 已生成 · ' + (blob.size/1024).toFixed(0) + ' KB';
    } catch (error) {
      $('replay-status').textContent = error?.message || '导出失败，请重试。';
    } finally {
      exporting = false;
      $('gif-export').disabled = false;
    }
  };

  function initialSelection() {
    // Preselect the introductory coupling so the first action teaches how to pull.
    const first = level === levels[0];
    const coupled = first && state().head.join() === '1,2' && state().tracks[0].join() === '3';
    track = first && !record().history.length ? 1 : 0;
    count = first && (!record().history.length || coupled) ? 2 : 1;
  }
  window.addEventListener('storage', event => {
    if (event.key !== key && event.key !== null) return;
    const data = readSave();
    const old = record();
    for (const item of levels) restore(item, data);
    if (JSON.stringify(old.state) !== JSON.stringify(state()) || old.history.length !== record().history.length) {
      cancelMotion();
      hint = null;
      $('win-modal').close();
      render('已同步本浏览器另一窗口的调车进度。');
    }
    if ($('levels-modal').open) showLevels();
  });
  if (window.ResizeObserver) {
    new ResizeObserver(drawScene).observe($('yard'));
    const desk = document.querySelector('.desk');
    new ResizeObserver(() => {
      document.documentElement.style.setProperty('--desk-height', desk.offsetHeight + 'px');
    }).observe(desk);
  }
  initialSelection();
  render();
})();
