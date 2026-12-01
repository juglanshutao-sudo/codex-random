(() => {
  'use strict';
  const M = window.ApexModel;
  const $ = id => document.getElementById(id);
  const key = 'apex-line.energy.v1';
  const baseline = M.solve(M.baseLevels);
  let levels = [...M.initial], selected = 3, notice = '';
  try {
    const raw = localStorage.getItem(key);
    if (raw !== null) {
      const saved = JSON.parse(raw);
      if (saved?.v !== 1 || !Array.isArray(saved.levels) || saved.levels.length !== M.zones.length ||
          !saved.levels.every(v => v === 0 || v === 1 || v === 2) ||
          !Number.isInteger(saved.selected) || saved.selected < 0 || saved.selected >= M.zones.length) {
        throw new TypeError('invalid strategy');
      }
      levels = saved.levels;
      selected = saved.selected;
    }
  } catch (error) {
    if (error instanceof SyntaxError || error instanceof TypeError) notice = '旧策略无法读取，已载入起始方案。';
  }

  const history = [];
  let run = M.solve(levels);
  let elapsed = 0, playback = 'edit', frame = 0, lastTick = null, cardUrl, optimum;
  const texts = {
    edit: ['策略编辑', '双车回放'],
    playing: ['双车回放', '暂停回放'],
    paused: ['回放暂停', '继续回放'],
    finished: ['双车已冲线', '重新回放']
  };
  const duration = () => Math.max(run.lap, baseline.lap);
  const same = (a, b) => a.every((v, i) => v === b[i]);
  const kJ = value => value.toFixed(1) + ' kJ';
  function clock(seconds) {
    const ms = Math.round(seconds * 1000);
    return String(Math.floor(ms / 60000)).padStart(2, '0') + ':' +
      String(Math.floor(ms / 1000) % 60).padStart(2, '0') + '.' + String(ms % 1000).padStart(3, '0');
  }
  function save() {
    try {
      localStorage.setItem(key, JSON.stringify({v: 1, levels, selected}));
      $('storage').textContent = '策略已保存在本机';
    } catch {
      $('storage').textContent = '本机存储不可用 · 可导出策略卡';
    }
  }
  function say(message) { $('status').textContent = message; }
  function select(i) {
    if (!Number.isInteger(i) || i < 0 || i >= M.zones.length || selected === i) return;
    selected = i;
    render();
    save();
  }
  function change(nextLevels, nextSelection, message) {
    if (same(nextLevels, levels)) return;
    history.push({levels, selected});
    if (history.length > 60) history.shift();
    setPlan(nextLevels, nextSelection, message);
  }
  function setPlan(nextLevels, nextSelection, message) {
    levels = [...nextLevels];
    selected = nextSelection;
    run = M.solve(levels);
    cancelFrame();
    elapsed = 0;
    setMode('edit');
    render();
    save();
    say(message);
  }
  function undo() {
    const previous = history.pop();
    if (previous) setPlan(previous.levels, previous.selected, '已撤销上次策略调整。');
  }

  const track = ApexTrack.create($('track'), {onSelect: select});
  const chart = ApexTelemetry.create($('chart'), {onSeek: i => {
    const station = Math.max(0, Math.min(run.points.length, Math.round(i)));
    seek(run.times[station]);
  }});
  function showOptimum() {
    if (!optimum) return;
    const gap = run.lap - optimum.lap;
    const comparison = run.valid
      ? (Math.abs(gap) < 0.0005 ? '当前已达最优' : '当前慢 ' + gap.toFixed(3) + ' s')
      : '当前方案余量不足';
    $('best-result').textContent = optimum.examined.toLocaleString('en-US') + ' 组中 ' + optimum.feasible + ' 组达标 · 最快 ' + optimum.lap.toFixed(3) + ' s · ' + comparison;
    $('apply-best').hidden = false;
    $('apply-best').disabled = same(levels, optimum.levels);
  }
  function render() {
    const zone = M.zones[selected], diff = run.lap - baseline.lap;
    const pace = diff < -0.0005 ? 'faster' : diff > 0.0005 ? 'slower' : 'equal';
    $('lap').textContent = clock(run.lap);
    $('baseline').textContent = clock(baseline.lap);
    $('delta').textContent = (diff >= 0 ? '+' : '−') + Math.abs(diff).toFixed(3) + ' s';
    $('delta').dataset.pace = pace;
    $('delta-label').textContent = {faster:'快于基准', slower:'慢于基准', equal:'与基准持平'}[pace];
    $('length').textContent = (M.trackLength / 1000).toFixed(3);
    if ($('gate-count')) $('gate-count').textContent = M.zones.length;
    $('gate-name').textContent = zone.name;
    $('gate-number').textContent = 'S' + String(selected + 1).padStart(2, '0');
    $('finish-charge').textContent = ApexTelemetry.finishReading(run.finishCharge) + ' kJ';
    $('reserve').textContent = M.reserve + ' kJ';
    if ($('capacity')) $('capacity').textContent = M.capacity.toLocaleString('zh-CN') + ' kJ';
    $('eligibility').textContent = run.valid ? '余量达标' : '余量不足';
    $('eligibility').dataset.eligible = String(run.valid);
    $('sector-use').textContent = kJ(run.zones[selected].used);
    $('sector-regen').textContent = kJ(run.zones[selected].recovered);
    for (let mode = 0; mode < 3; mode++) {
      $('mode-' + mode).setAttribute('aria-pressed', String(mode === levels[selected]));
    }
    $('undo').disabled = !history.length;
    $('reset').disabled = same(levels, M.initial);
    track.update(run, levels, selected);
    chart.update(run, baseline, selected);
    showOptimum();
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
    $('play').setAttribute('aria-pressed', String(mode === 'playing'));
  }
  function cancelFrame() {
    cancelAnimationFrame(frame);
    lastTick = null;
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
      say('双车已冲线。本次用时 ' + clock(run.lap) + '，剩余 ' + ApexTelemetry.finishReading(run.finishCharge) + ' kJ。');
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

  $('prev').onclick = () => select((selected + M.zones.length - 1) % M.zones.length);
  $('next').onclick = () => select((selected + 1) % M.zones.length);
  for (let mode = 0; mode < 3; mode++) {
    $('mode-' + mode).onclick = () => {
      const next = levels.slice();
      next[selected] = mode;
      change(next, selected, '已重算本圈能量与用时。');
    };
  }
  $('undo').onclick = undo;
  $('reset').onclick = () => change(M.initial, 3, '已恢复起始策略，可以撤销。');
  $('search-best').onclick = async () => {
    $('search-best').disabled = true;
    $('best-result').textContent = '正在计算八段助力的全部组合…';
    try {
      optimum = await M.bestAsync();
      showOptimum();
    } catch {
      $('best-result').textContent = '计算没有完成，可重新校验。';
      $('search-best').disabled = false;
    }
  };
  $('apply-best').onclick = () => {
    if (optimum) change(optimum.levels, selected, '已载入最快达标策略，可以撤销。');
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
      const card = ApexTelemetry.card(run, baseline, levels);
      if (cardUrl) URL.revokeObjectURL(cardUrl);
      cardUrl = URL.createObjectURL(new Blob([card], {type:'image/svg+xml;charset=utf-8'}));
      const download = document.createElement('a');
      download.download = '弯心-雁岭能量赛-' + run.lap.toFixed(3) + 's.svg';
      download.href = cardUrl;
      document.body.append(download);
      download.click();
      download.remove();
      say('策略卡已生成，含八段助力与冲线余量。');
    } catch {
      say('未能生成策略卡，请重试。本页仍保留当前方案。');
    }
  };
  document.addEventListener('keydown', e => {
    if ($('help').open || e.altKey || e.shiftKey || !(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'z') return;
    e.preventDefault();
    undo();
  });
  setMode('edit');
  render();
  save();
  if (notice) say(notice);
})();
