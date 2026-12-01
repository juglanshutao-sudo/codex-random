(() => {
  'use strict';
  const M = window.ApexModel;
  const $ = id => document.getElementById(id);
  const key = 'apex-line.draft.v1';
  const original = [7, 2, 5, -5, -3, 4, -4, 2];
  const baseline = M.solve(M.zero);
  let offsets = [...original];
  let selected = 1;
  let storageMessage = '草案保存在本机';
  let notice = '';
  try {
    const raw = localStorage.getItem(key);
    if (raw !== null) {
      const saved = JSON.parse(raw);
      if (saved?.v !== 1 || !Array.isArray(saved.offsets) || saved.offsets.length !== M.gates.length ||
          !saved.offsets.every(v => Number.isInteger(v) && Math.abs(v) <= M.maxOffset) ||
          !Number.isInteger(saved.selected) || saved.selected < 0 || saved.selected >= M.gates.length) {
        throw new TypeError('invalid draft');
      }
      offsets = saved.offsets;
      selected = saved.selected;
    }
  } catch (error) {
    if (error instanceof SyntaxError || error instanceof TypeError) {
      notice = '旧草案无法读取，已载入起始走线。';
    } else {
      storageMessage = '本机存储不可用';
    }
  }

  const history = [];
  let gesture = null;
  let run = M.solve(offsets);
  let elapsed = 0;
  let playback = 'edit';
  let frame = 0;
  let lastTick = null;
  let cardUrl;
  const texts = {
    edit: ['走线编辑', '双车回放'],
    playing: ['双车回放', '暂停回放'],
    paused: ['回放暂停', '继续回放'],
    finished: ['双车已冲线', '重新回放']
  };
  const duration = () => Math.max(run.lap, baseline.lap);
  const same = (a, b) => a.every((v, i) => v === b[i]);
  function clock(seconds) {
    const ms = Math.round(seconds * 1000);
    return String(Math.floor(ms / 60000)).padStart(2, '0') + ':' +
      String(Math.floor(ms / 1000) % 60).padStart(2, '0') + '.' + String(ms % 1000).padStart(3, '0');
  }
  const signed = value => (value > 0 ? '+' : value < 0 ? '−' : '') + Math.abs(value);
  function save() {
    try {
      localStorage.setItem(key, JSON.stringify({v: 1, offsets, selected}));
      storageMessage = '草案已保存在本机';
    } catch {
      storageMessage = '本机存储不可用 · 可导出圈速卡';
    }
    $('storage').textContent = storageMessage;
  }
  function say(message) {
    $('status').textContent = message;
  }
  function remember(previous) {
    if (!history.length || !same(history[history.length - 1].offsets, previous.offsets) ||
        previous.selected !== history[history.length - 1].selected) {
      history.push(previous);
      if (history.length > 60) history.shift();
    }
    $('undo').disabled = !history.length;
  }
  const snapshot = () => ({offsets: [...offsets], selected});
  function beginEdit() {
    if (!gesture) gesture = snapshot();
  }
  function endEdit() {
    if (gesture && !same(gesture.offsets, offsets)) remember(gesture);
    gesture = null;
  }
  function select(i) {
    if (!Number.isInteger(i) || i < 0 || i >= M.gates.length || selected === i) return;
    selected = i;
    render();
    save();
  }
  function setOffset(i, value) {
    const v = Math.min(M.maxOffset, Math.max(-M.maxOffset, Math.round(value)));
    if (!Number.isFinite(v) || offsets[i] === v) return;
    if (!gesture) remember(snapshot());
    selected = i;
    offsets[i] = v;
    run = M.solve(offsets);
    stopReplay();
    render();
    save();
    say('');
  }

  const track = ApexTrack.create($('track'), {
    onSelect: select, onOffset: setOffset, onEditStart: beginEdit, onEditEnd: endEdit
  });
  const chart = ApexTelemetry.create($('chart'), {onSeek: i => {
    const station = Math.max(0, Math.min(run.points.length, Math.round(i)));
    seek(run.times[station]);
  }});

  function render() {
    const g = M.gates[selected], shift = offsets[selected], diff = run.lap - baseline.lap;
    $('lap').textContent = clock(run.lap);
    $('baseline').textContent = clock(baseline.lap);
    $('delta').textContent = (diff >= 0 ? '+' : '−') + Math.abs(diff).toFixed(3) + ' s';
    const pace = diff < -0.0005 ? 'faster' : diff > 0.0005 ? 'slower' : 'equal';
    $('delta').dataset.pace = pace;
    $('delta-label').textContent = {faster: '快于中线', slower: '慢于中线', equal: '持平中线'}[pace];
    $('run-length').textContent = run.length.toLocaleString('zh-CN', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + ' m';
    $('length').textContent = (M.trackLength / 1000).toFixed(3);
    if ($('gate-count')) $('gate-count').textContent = M.gates.length;
    $('gate-name').textContent = g.name;
    $('gate-number').textContent = 'T' + String(selected + 1).padStart(2, '0');
    $('offset-value').textContent = signed(shift) + ' m';
    $('offset').value = shift;
    $('offset').setAttribute('aria-valuetext', shift ? (shift > 0 ? '向右 ' : '向左 ') + Math.abs(shift) + ' 米' : '中线');
    $('decrease').disabled = shift <= -M.maxOffset;
    $('increase').disabled = shift >= M.maxOffset;
    $('corner-speed').textContent = Math.round(run.speeds[g.index] * 3.6);
    if ($('reference-speed')) $('reference-speed').textContent = Math.round(baseline.speeds[g.index] * 3.6);
    $('undo').disabled = !history.length;
    $('reset').disabled = same(offsets, original);
    track.update(run, offsets, selected);
    chart.update(run, baseline, selected);
    paintTime();
  }
  function paintTime() {
    const showCars = playback !== 'edit';
    const position = M.atTime(run, Math.min(run.lap, elapsed));
    track.cars(showCars ? position : null, showCars ? M.atTime(baseline, Math.min(baseline.lap, elapsed)) : null);
    chart.cursor(showCars ? (elapsed >= run.lap ? run.points.length : position.index) : null);
    $('elapsed').textContent = clock(elapsed);
    $('scrub').value = Math.round(elapsed / duration() * 1000);
    $('scrub').setAttribute('aria-valuetext', elapsed.toFixed(2) + ' 秒');
  }
  function setMode(mode) {
    playback = mode;
    $('mode').textContent = texts[mode][0];
    $('play').textContent = texts[mode][1];
    $('play').dataset.playing = String(mode === 'playing');
    $('play').setAttribute('aria-pressed', String(mode === 'playing'));
  }
  function cancelFrame() {
    cancelAnimationFrame(frame);
    lastTick = null;
  }
  function stopReplay() {
    cancelFrame();
    elapsed = 0;
    setMode('edit');
  }
  function seek(time) {
    cancelFrame();
    elapsed = Math.min(duration(), Math.max(0, time));
    setMode(elapsed >= duration() ? 'finished' : 'paused');
    paintTime();
  }
  function tick(now) {
    if (playback !== 'playing') return;
    if (lastTick !== null) elapsed = Math.min(duration(), elapsed + (now - lastTick) * 0.004);
    lastTick = now;
    if (elapsed >= duration()) {
      setMode('finished');
      say('双车已冲线。试跑线 ' + clock(run.lap) + '，中线 ' + clock(baseline.lap) + '。');
    }
    paintTime();
    if (playback === 'playing') frame = requestAnimationFrame(tick);
  }
  function togglePlayback() {
    if (playback === 'playing') { seek(elapsed); return; }
    if (playback === 'finished') elapsed = 0;
    setMode('playing');
    lastTick = null;
    paintTime();
    frame = requestAnimationFrame(tick);
  }
  function undo() {
    endEdit();
    const previous = history.pop();
    if (!previous) return;
    offsets = previous.offsets;
    selected = previous.selected;
    run = M.solve(offsets);
    stopReplay();
    render();
    save();
    say('已撤销上次走线调整。');
  }

  $('prev').onclick = () => select((selected + M.gates.length - 1) % M.gates.length);
  $('next').onclick = () => select((selected + 1) % M.gates.length);
  $('decrease').onclick = () => setOffset(selected, offsets[selected] - 1);
  $('increase').onclick = () => setOffset(selected, offsets[selected] + 1);
  $('offset').addEventListener('pointerdown', beginEdit);
  window.addEventListener('pointerup', endEdit);
  window.addEventListener('pointercancel', endEdit);
  $('offset').addEventListener('blur', endEdit);
  $('offset').oninput = e => setOffset(selected, Number(e.target.value));
  $('undo').onclick = undo;
  $('reset').onclick = () => {
    endEdit();
    remember(snapshot());
    offsets = [...original];
    selected = 1;
    run = M.solve(offsets);
    stopReplay();
    render();
    save();
    say('已恢复起始走线，可以撤销。');
  };
  $('play').onclick = togglePlayback;
  $('scrub').oninput = e => seek(duration() * Number(e.target.value) / 1000);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && playback === 'playing') seek(elapsed);
  });
  $('guide').onclick = () => {
    if (playback === 'playing') seek(elapsed);
    $('help').showModal();
  };
  $('close-help').onclick = () => $('help').close();
  $('help').addEventListener('click', e => { if (e.target === $('help')) $('help').close(); });
  $('export').onclick = () => {
    try {
      const card = ApexTelemetry.card(run, baseline, offsets);
      if (cardUrl) URL.revokeObjectURL(cardUrl);
      cardUrl = URL.createObjectURL(new Blob([card], {type:'image/svg+xml;charset=utf-8'}));
      const download = document.createElement('a');
      download.download = '弯心-雁岭环道-' + run.lap.toFixed(3) + 's.svg';
      download.href = cardUrl;
      document.body.append(download);
      download.click();
      download.remove();
      say('圈速卡已生成，包含八个弯位的偏移值。');
    } catch {
      say('未能生成圈速卡，请重试。本页仍保留当前走线。');
    }
  };
  document.addEventListener('keydown', e => {
    if ($('help').open || e.altKey || e.shiftKey || !(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'z') return;
    e.preventDefault();
    undo();
  });

  $('offset').min = -M.maxOffset;
  $('offset').max = M.maxOffset;
  setMode('edit');
  render();
  save();
  if (notice) say(notice);
})();
