/* The race clock, editor and saved ghosts all use the same computed lap. */
(() => {
  'use strict';
  const engine = window.ApexEngine;
  const tracks = engine.tracks;
  const byId = id => document.getElementById(id);
  const svgNS = 'http://www.w3.org/2000/svg';
  const initialOffsets = [-0.30, 0.30, -0.35, 0.25, -0.28, 0.35];
  const storeKey = 'late-apex:v1';
  const replayRate = 6;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const validOffsets = value => Array.isArray(value) && value.length === initialOffsets.length &&
    value.every(offset => Number.isFinite(offset) && offset >= -1 && offset <= 1);
  const newDraft = () => ({ offsets: [...initialOffsets], gate: 0, best: null, reference: 'center' });

  let saved = { version: 1, selectedTrack: tracks[0].id, tracks: {} };
  let storageFailed = false;
  let recovered = false;
  try {
    const raw = localStorage.getItem(storeKey);
    if (raw !== null) {
      const data = JSON.parse(raw);
      if (!data || data.version !== 1 || !data.tracks || typeof data.tracks !== 'object') throw Error('format');
      if (tracks.some(track => track.id === data.selectedTrack)) saved.selectedTrack = data.selectedTrack;
      for (const track of tracks) {
        const source = data.tracks[track.id];
        if (source === undefined) continue;
        if (!source || !validOffsets(source.offsets)) { recovered = true; continue; }
        const draft = { ...newDraft(), offsets: [...source.offsets] };
        if (Number.isInteger(source.gate) && source.gate >= 0 && source.gate < track.gates.length) draft.gate = source.gate;
        if (validOffsets(source.best)) draft.best = [...source.best];
        if (source.reference === 'best' && draft.best) draft.reference = 'best';
        saved.tracks[track.id] = draft;
      }
    }
  } catch (error) {
    if (error.name === 'SecurityError') storageFailed = true;
    else recovered = true;
  }

  const trackPicker = byId('track');
  const refPicker = byId('reference');
  const slider = byId('offset');
  const runButton = byId('run');
  const secondaryButton = byId('secondary');
  const jumpButton = byId('jump');
  const mapTransport = byId('map-transport');
  const mapReturn = byId('map-return');
  const narrowView = window.matchMedia('(max-width: 760px)');
  const profile = byId('profile');
  let track, draft, result, reference, center, best;
  let phase = 'editing';
  let elapsed = 0;
  let timerStarted = 0;
  let timerBase = 0;
  let animation = 0;
  let profileHead = null;
  let pendingEdit = false;
  const racing = () => phase === 'running' || phase === 'paused';
  const map = window.ApexMap.create(byId('circuit-map'), {
    select: selectGate,
    beginEdit: selectGate,
    edit: (index, value) => editOffset(index, value),
    endEdit: () => persist()
  });

  function text(id, value) {
    const element = byId(id);
    if (element) element.textContent = value;
  }
  function label(button, value) {
    (button.querySelector('[data-label]') || button).textContent = value;
  }
  function lapClock(seconds) {
    const millis = Math.max(0, Math.round(seconds * 1000));
    return Math.floor(millis / 60000) + ':' +
      String(Math.floor(millis / 1000) % 60).padStart(2, '0') + '.' +
      String(millis % 1000).padStart(3, '0');
  }
  function raceClock(seconds) {
    const value = lapClock(seconds);
    text('race-time', value);
    text('map-race-time', value);
  }
  function persist() {
    try {
      localStorage.setItem(storeKey, JSON.stringify(saved));
      storageFailed = false;
    } catch { storageFailed = true; }
    pendingEdit = storageFailed;
    text('save-status', storageFailed ? '仅限本次会话' : '已存于本机');
  }
  function svg(tag, attrs) {
    const node = document.createElementNS(svgNS, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    return node;
  }
  function chosenReference() {
    return draft.reference === 'best' && best ? best : center;
  }
  function speedProfile() {
    if (!profile) return;
    profile.setAttribute('viewBox', '0 0 640 60');
    profile.setAttribute('preserveAspectRatio', 'none');
    const top = Math.max(40, Math.ceil(Math.max(result.maxSpeed, reference.maxSpeed) * 3.6 / 20) * 20);
    text('profile-max', top);
    text('profile-mid', top / 2);
    const plot = lap => {
      const values = lap.speeds;
      const coords = [];
      for (let i = 0; i <= values.length; i += 2) {
        const index = i % values.length;
        coords.push((i / values.length * 640).toFixed(1) + ',' + (58 - values[index] * 3.6 / top * 56).toFixed(1));
      }
      return coords.join(' ');
    };
    const ownLine = plot(result);
    const refLine = plot(reference);
    const grid = [2, 30, 58].map(y => svg('path', { d: 'M0 ' + y + 'h640', stroke: '#b7b4a9', 'stroke-opacity': '.55', 'stroke-dasharray': '2 5' }));
    const position = 640 * track.gates[draft.gate].index / track.points.length;
    const selectedGate = svg('line', { x1: position, x2: position, y1: 1, y2: 60, stroke: '#786e5f', 'stroke-dasharray': '2 3', opacity: '.65' });
    const area = svg('polygon', { points: '0,60 ' + ownLine + ' 640,60', fill: '#df6336', 'fill-opacity': '0.10' });
    const compareLine = svg('polyline', { points: refLine, fill: 'none', stroke: '#53675e', 'stroke-width': '1.4', 'stroke-dasharray': '4 3', 'vector-effect': 'non-scaling-stroke' });
    const line = svg('polyline', { points: ownLine, fill: 'none', stroke: '#d34f24', 'stroke-width': '2', 'vector-effect': 'non-scaling-stroke' });
    profileHead = svg('line', { y1: 0, y2: 60, stroke: '#1e342d', 'stroke-width': 2, visibility: 'hidden' });
    profile.replaceChildren(...grid, area, compareLine, line, selectedGate, profileHead);
  }
  function drawTrackIcon() {
    const graphic = byId('track-picker-graphic');
    if (!graphic) return;
    const points = track.points;
    const xs = points.map(point => point.x), ys = points.map(point => point.y);
    const left = Math.min(...xs), top = Math.min(...ys);
    graphic.setAttribute('viewBox', [left - 30, top - 30, Math.max(...xs) - left + 60, Math.max(...ys) - top + 60].join(' '));
    const coords = points.filter((_, i) => i % 4 === 0).map(point => point.x.toFixed(1) + ',' + point.y.toFixed(1));
    graphic.replaceChildren(svg('path', { d: 'M' + coords.join(' L') + ' Z', fill: 'none', stroke: 'currentColor', 'stroke-width': '2.4', 'stroke-linejoin': 'round', 'vector-effect': 'non-scaling-stroke' }));
  }
  function gateUI() {
    const amount = Math.round(draft.offsets[draft.gate] * 100);
    slider.value = amount;
    const side = amount === 0 ? '中心' : (amount > 0 ? '右 ' : '左 ') + Math.abs(amount) + '%';
    text('gate-name', track.gates[draft.gate].name);
    text('gate-number', String(draft.gate + 1).padStart(2, '0'));
    text('offset-label', side);
    slider.setAttribute('aria-valuetext', side);
    slider.style.setProperty('--offset', ((amount + 100) / 2) + '%');
    byId('minus').disabled = racing() || amount <= -100;
    byId('plus').disabled = racing() || amount >= 100;
  }
  function drawMap() {
    map.update({ offsets: draft.offsets, result, reference, selected: draft.gate, editable: !racing() });
  }
  function timingUI() {
    text('lap-time', lapClock(result.lapTime));
    text('reference-time', lapClock(reference.lapTime));
    text('best-time', best ? lapClock(best.lapTime) : '—');
    text('distance', Math.round(result.distance).toLocaleString('zh-CN'));
    text('top-speed', Math.round(result.maxSpeed * 3.6));
    const millis = Math.round((result.lapTime - reference.lapTime) * 1000);
    const delta = byId('lap-delta');
    delta.textContent = (millis > 0 ? '+' : millis < 0 ? '−' : '±') + (Math.abs(millis) / 1000).toFixed(3) + ' s';
    delta.dataset.trend = millis > 0 ? 'slower' : millis < 0 ? 'faster' : 'even';
    delta.setAttribute('aria-label', millis === 0 ? '与对照持平' : '比对照' + (millis < 0 ? '快' : '慢') + (Math.abs(millis) / 1000).toFixed(3) + '秒');
  }
  function phaseUI() {
    document.body.dataset.phase = phase;
    runButton.dataset.mode = { editing: 'run', running: 'pause', paused: 'resume', finished: 'replay' }[phase];
    label(runButton, { editing: '对跑一圈', running: '暂停对跑', paused: '继续对跑', finished: '再次对跑' }[phase]);
    label(secondaryButton, racing() ? '退出试跑' : '恢复初始走线');
    if (jumpButton) jumpButton.hidden = !racing();
    mapTransport.hidden = !racing();
    label(mapTransport, phase === 'paused' ? '继续' : '暂停');
    label(mapReturn, racing() ? '退出试跑' : '回到调校');
    for (const element of [trackPicker, slider, byId('prev-gate'), byId('next-gate')]) element.disabled = racing();
    refPicker.disabled = racing() || !best;
    secondaryButton.disabled = phase === 'editing' && draft.offsets.every((value, i) => value === initialOffsets[i]);
    const option = refPicker.querySelector('option[value="best"]');
    if (option) option.disabled = !best;
    text('lap-caption', phase === 'finished' ? '已完成圈速' : '预计圈速');
    gateUI();
  }
  function chooseTrack(id, save = true) {
    track = tracks.find(item => item.id === id) || tracks[0];
    saved.selectedTrack = track.id;
    draft = saved.tracks[track.id] || (saved.tracks[track.id] = newDraft());
    center = engine.solve(track, Array(track.gates.length).fill(0));
    best = draft.best && engine.solve(track, draft.best);
    result = engine.solve(track, draft.offsets);
    reference = chosenReference();
    phase = 'editing';
    elapsed = 0;
    trackPicker.value = track.id;
    refPicker.value = draft.reference;
    for (const node of document.querySelectorAll('[data-track-name]')) node.textContent = track.name;
    text('track-name', track.name);
    text('track-en', track.en);
    text('track-no', String(tracks.indexOf(track) + 1).padStart(2, '0'));
    raceClock(0);
    text('status', '');
    map.setTrack(track);
    drawMap(); map.playhead(null, null);
    drawTrackIcon(); speedProfile(); timingUI(); phaseUI();
    if (save) persist();
  }
  function leaveResult() {
    if (phase !== 'finished') return;
    phase = 'editing';
    reference = chosenReference();
    elapsed = 0;
    text('status', '');
    raceClock(0);
    map.playhead(null, null);
  }
  function selectGate(index) {
    if (racing() || !Number.isInteger(index) || index < 0 || index >= track.gates.length) return;
    if (draft.gate === index) return;
    draft.gate = index;
    gateUI(); drawMap(); speedProfile(); persist();
  }
  function editOffset(index, value, save = false) {
    if (racing() || !Number.isInteger(index) || index < 0 || index >= track.gates.length || !Number.isFinite(value)) return;
    leaveResult();
    draft.gate = index;
    draft.offsets[index] = Math.max(-1, Math.min(1, Math.round(value * 100) / 100));
    pendingEdit = true;
    result = engine.solve(track, draft.offsets);
    phaseUI(); timingUI(); drawMap(); speedProfile();
    if (save) persist();
  }
  function updateCars() {
    const own = engine.atTime(result, Math.min(elapsed, result.lapTime));
    const ghost = engine.atTime(reference, Math.min(elapsed, reference.lapTime));
    map.playhead(own, ghost);
    if (profileHead) {
      const x = elapsed >= result.lapTime ? 640 : own.index / result.points.length * 640;
      profileHead.setAttribute('x1', x);
      profileHead.setAttribute('x2', x);
      profileHead.setAttribute('visibility', 'visible');
    }
    raceClock(Math.min(elapsed, result.lapTime));
  }
  function finish() {
    cancelAnimationFrame(animation);
    elapsed = Math.max(result.lapTime, reference.lapTime);
    phase = 'finished';
    const improved = !best || result.lapTime < best.lapTime - 0.0005;
    if (improved) {
      draft.best = [...draft.offsets];
      best = result;
      persist();
    }
    const mapHadFocus = document.activeElement === mapTransport;
    const jumpHadFocus = jumpButton && document.activeElement === jumpButton;
    phaseUI(); timingUI(); drawMap(); updateCars();
    text('status', improved ? (storageFailed ? '个人最佳已更新，本次会话可用。' : '个人最佳已保存，可选作下一圈的对照。') : '试跑完成，个人最佳为 ' + lapClock(best.lapTime) + '。');
    if (jumpHadFocus) runButton.focus();
    else if (mapHadFocus && narrowView.matches) mapReturn.focus({ preventScroll: true });
  }
  function tick(now) {
    if (phase !== 'running') return;
    elapsed = timerBase + Math.max(0, now - timerStarted) / 1000 * replayRate;
    if (elapsed >= Math.max(result.lapTime, reference.lapTime)) return finish();
    updateCars();
    animation = requestAnimationFrame(tick);
  }
  function pause() {
    if (phase !== 'running') return;
    elapsed = timerBase + Math.max(0, performance.now() - timerStarted) / 1000 * replayRate;
    if (elapsed >= Math.max(result.lapTime, reference.lapTime)) return finish();
    cancelAnimationFrame(animation);
    phase = 'paused'; phaseUI(); updateCars();
    text('status', '试跑已暂停。');
  }
  function start() {
    if (phase === 'running') return pause();
    const resumed = phase === 'paused';
    if (!resumed) {
      elapsed = 0;
      reference = chosenReference();
    }
    phase = 'running';
    timerBase = elapsed;
    timerStarted = performance.now();
    phaseUI(); timingUI(); drawMap(); speedProfile(); updateCars();
    if (reducedMotion.matches) return finish();
    if (!resumed && narrowView.matches) {
      document.querySelector('.circuit').scrollIntoView({ block: 'start', behavior: 'instant' });
      mapTransport.focus({ preventScroll: true });
    }
    text('status', '6 倍速回放中。');
    animation = requestAnimationFrame(tick);
  }
  function secondary() {
    const canceled = racing();
    cancelAnimationFrame(animation);
    if (!canceled) {
      draft.offsets = [...initialOffsets];
      result = engine.solve(track, draft.offsets);
      persist();
    }
    phase = 'editing';
    elapsed = 0;
    reference = chosenReference();
    raceClock(0);
    text('status', canceled ? '已退出试跑，可继续编辑。' : '已恢复这条赛道的初始走线。');
    phaseUI(); timingUI(); drawMap(); speedProfile(); map.playhead(null, null);
  }

  for (const [i, item] of tracks.entries()) {
    trackPicker.add(new Option(String(i + 1).padStart(2, '0') + ' · ' + item.name, item.id));
  }
  trackPicker.addEventListener('change', () => { if (!racing()) chooseTrack(trackPicker.value); });
  refPicker.addEventListener('change', () => {
    if (racing()) return;
    leaveResult();
    draft.reference = refPicker.value === 'best' && best ? 'best' : 'center';
    reference = chosenReference();
    phaseUI(); timingUI(); drawMap(); speedProfile(); persist();
  });
  byId('prev-gate').addEventListener('click', () => selectGate((draft.gate + track.gates.length - 1) % track.gates.length));
  byId('next-gate').addEventListener('click', () => selectGate((draft.gate + 1) % track.gates.length));
  byId('minus').addEventListener('click', () => editOffset(draft.gate, draft.offsets[draft.gate] - 0.05, true));
  byId('plus').addEventListener('click', () => editOffset(draft.gate, draft.offsets[draft.gate] + 0.05, true));
  slider.addEventListener('input', () => editOffset(draft.gate, Number(slider.value) / 100));
  slider.addEventListener('change', persist);
  runButton.addEventListener('click', start);
  mapTransport.addEventListener('click', () => { if (racing()) start(); });
  mapReturn.addEventListener('click', () => {
    if (racing()) secondary();
    slider.focus({ preventScroll: true });
    slider.scrollIntoView({ block: 'center', behavior: 'instant' });
  });
  secondaryButton.addEventListener('click', secondary);
  if (jumpButton) jumpButton.addEventListener('click', () => { if (racing()) finish(); });
  const guide = byId('guide');
  byId('open-guide').addEventListener('click', () => { pause(); guide.showModal(); });
  byId('close-guide').addEventListener('click', () => guide.close());
  guide.addEventListener('click', event => { if (event.target === guide) {
    const bounds = guide.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) guide.close();
  } });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  window.addEventListener('pagehide', () => { if (pendingEdit) persist(); });

  chooseTrack(saved.selectedTrack, false);
  text('save-status', storageFailed ? '仅限本次会话' : '本机存档');
  if (recovered) text('status', '部分本机存档无法读取，已使用初始走线。');
  else if (storageFailed) text('status', '浏览器存储不可用，走线保留至本次会话结束。');
})();
