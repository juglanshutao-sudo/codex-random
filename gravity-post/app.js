(() => {
  'use strict';

  const { missions, solve, radiusKm } = window.Flyby;
  const book = window.FlightJournal.open(missions);
  const el = id => document.getElementById(id);
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const metadata = [
    { title: '借速出港', english: 'Outbound Drift', desc: '借行星的引力加速，把探测器送上 16° 出站航线。' },
    { title: '迎星减速', english: 'Slow Passage', desc: '从行星前方掠过，降低出射速度，进入接收窗口。' },
    { title: '零度航线', english: 'Zero Meridian', desc: '让出射方向对准接近零度的窄窗口，同时保持目标速度。' },
  ];
  const duration = 5000;
  let missionIndex = book.state.active;
  let frame = book.state.frame;
  let mission, draft, route;
  let phase = 'plan';
  let progress = 0;
  let logged = false;
  let tickId = 0;
  let startTime = 0;

  function number(value, digits = 1, signed = false) {
    const magnitude = Math.abs(value).toFixed(digits);
    if (Number(magnitude) === 0) return magnitude;
    const sign = value < 0 ? '−' : signed ? '+' : '';
    return sign + magnitude;
  }

  function timeText(seconds) {
    const whole = Math.round(Math.abs(seconds));
    const minutes = Math.floor(whole / 60);
    const remainder = String(whole % 60).padStart(2, '0');
    return (whole === 0 ? '' : seconds < 0 ? '−' : '+') + minutes + ':' + remainder;
  }

  function announce(message) {
    el('announcer').textContent = message;
  }

  function storageStatus() {
    const messages = {
      recovered: '已恢复可读取的本地记录。',
      unavailable: '浏览器未开放本地存储，飞行记录仅在本次打开期间保留。',
      'save-failed': '本地保存失败，当前记录仍可查看和导出。',
    };
    el('storageNote').textContent = messages[book.status] || '';
    el('storageNote').hidden = !messages[book.status];
    el('logCount').textContent = String(book.state.flights.length).padStart(2, '0');
  }

  function setRange(input, value) {
    input.value = value;
    const percent = 100 * (value - Number(input.min)) / (Number(input.max) - Number(input.min));
    input.style.setProperty('--fill', percent + '%');
  }

  function draw() {
    window.FlightChart.draw(el('plot'), { mission, route, frame, progress, hasFlown: phase !== 'plan', missionIndex });
  }

  function showFrame() {
    const planet = frame === 'planet';
    el('framePlanet').setAttribute('aria-pressed', String(planet));
    el('frameInertial').setAttribute('aria-pressed', String(!planet));
    const incoming = planet ? draft.v : route.inSpeed;
    const outgoing = planet ? draft.v : route.outSpeed;
    el('frameNote').textContent = `远场速度 ${number(incoming)} → ${route.collision ? '—' : number(outgoing)} km/s`;
    el('plot').setAttribute('aria-label', `${planet ? '行星系' : '惯性系'}飞越航图，${route.collision ? '航迹抵达行星表面' : '轨迹绕过行星后飞出'}。`);
  }

  function renderMission() {
    const meta = metadata[missionIndex];
    el('missionNo').textContent = mission.id + ' / ' + String(missions.length).padStart(2, '0');
    el('missionTitle').textContent = meta.title;
    el('missionEnglish').textContent = meta.english;
    el('missionDesc').textContent = meta.desc;
    el('targetSpeed').textContent = `${number(mission.targetSpeed)} ± ${mission.speedTolerance} km/s`;
    el('targetHeading').textContent = `${number(mission.targetHeading, 0, true)}° ± ${mission.headingTolerance}°`;
  }

  function renderReadings() {
    setRange(el('bSlider'), draft.b);
    setRange(el('vSlider'), draft.v);
    el('bValue').textContent = number(draft.b, 1, true);
    el('vValue').textContent = number(draft.v);
    for (const button of document.querySelectorAll('[data-step]')) {
      const slider = el(button.dataset.slider);
      button.disabled = button.dataset.step === '1' ? slider.valueAsNumber >= +slider.max : slider.valueAsNumber <= +slider.min;
    }
    el('bSlider').setAttribute('aria-valuetext', `${number(draft.b, 1, true)} 个行星半径`);
    el('vSlider').setAttribute('aria-valuetext', `${number(draft.v)} 千米每秒`);
    const heightKm = Math.max(0, (route.periapsisR - 1) * radiusKm);
    el('nearMetric').textContent = Math.round(heightKm).toLocaleString('zh-CN');
    el('bendMetric').textContent = route.collision ? '—' : number(route.bendDeg, 1, true);
    el('gainMetric').textContent = route.collision ? '—' : number(route.deltaSpeed, 2, true);
    el('projectedSpeed').textContent = route.collision ? '—' : number(route.outSpeed, 2) + ' km/s';
    el('projectedHeading').textContent = route.collision ? '—' : number(route.outHeading, 1, true) + '°';
    el('speedRow').dataset.match = matchState(route.speedError, mission.speedTolerance);
    el('headingRow').dataset.match = matchState(route.headingError, mission.headingTolerance);
  }

  function matchState(error, tolerance) {
    if (route.collision) return 'collision';
    return Math.abs(error) <= tolerance ? 'yes' : 'no';
  }

  function resultText() {
    if (route.collision) return '轨迹触及行星表面。增大偏距的绝对值，给飞船留出净空。';
    if (route.hit) return phase === 'complete' ? '已进入出站窗口 · 速度与航向均达标' : '预测命中 · 速度与航向均在窗口内';
    const withinSpeed = Math.abs(route.speedError) <= mission.speedTolerance;
    const withinHeading = Math.abs(route.headingError) <= mission.headingTolerance;
    const speed = withinSpeed ? '速度达标' : route.speedError < 0 ? '速度偏低' : '速度偏高';
    const heading = withinHeading ? '航向达标' : route.headingError < 0 ? '航向角偏小' : '航向角偏大';
    return speed + ' · ' + heading;
  }

  function renderPhase() {
    const labels = {
      plan: ['轨迹预演', '执行飞越'], flying: ['飞越进行中', '暂停飞行'],
      paused: ['回放暂停', '继续飞行'], complete: [route.collision ? '触及表面' : route.hit ? '抵达窗口' : '偏离窗口', '重播飞越'],
    };
    const [stateLabel, buttonLabel] = labels[phase];
    el('plotPhase').textContent = stateLabel;
    el('executeLabel').textContent = buttonLabel;
    el('execute').dataset.state = phase;
    const transportLabel = { flying: '暂停', paused: '继续', complete: '重播' };
    el('chartPlay').hidden = phase === 'plan';
    el('chartPlay').textContent = transportLabel[phase] || '';
    el('skipFlight').hidden = phase !== 'flying' && phase !== 'paused';
    el('timeline').disabled = phase === 'plan';
    el('feedback').textContent = resultText();
    el('feedback').dataset.match = route.collision ? 'collision' : route.hit ? 'yes' : 'no';
  }

  function renderTime() {
    const first = route.samples[0].t;
    const last = route.samples[route.samples.length - 1].t;
    const timestamp = timeText(first + (last - first) * progress);
    setRange(el('timeline'), Math.round(progress * 1000));
    el('timeLabel').textContent = phase === 'plan' ? '航段 ' + Math.round((last - first) / 60) + ' min' : 'T' + timestamp;
    el('timeline').setAttribute('aria-valuetext', `${Math.round(progress * 100)}%，相对近心时刻 ${timestamp}`);
    draw();
  }

  function stopTick() {
    cancelAnimationFrame(tickId);
    tickId = 0;
  }

  function loadRoute(restored = false) {
    stopTick();
    mission = missions[missionIndex];
    draft = book.state.drafts[missionIndex];
    route = solve(mission, draft.b, draft.v);
    phase = restored ? 'complete' : 'plan';
    progress = restored ? 1 : 0;
    logged = restored;
    renderMission();
    renderReadings();
    showFrame();
    renderPhase();
    renderTime();
    storageStatus();
  }

  function finish() {
    stopTick();
    progress = 1;
    phase = 'complete';
    if (!logged) {
      book.record(missionIndex, draft.b, draft.v);
      logged = true;
    }
    renderPhase();
    renderTime();
    storageStatus();
    announce(`${metadata[missionIndex].title}，${el('plotPhase').textContent}。${resultText()}`);
  }

  function tick(now) {
    if (phase !== 'flying') return;
    progress = Math.min(1, Math.max(0, (now - startTime) / duration));
    if (progress >= 1) return finish();
    renderTime();
    tickId = requestAnimationFrame(tick);
  }

  function pause() {
    stopTick();
    phase = 'paused';
    renderPhase();
    announce(`已暂停，回放进度 ${Math.round(100 * progress)}%。`);
  }

  function execute() {
    if (phase === 'flying') return pause();
    if (phase === 'complete') progress = 0;
    if (reducedMotion.matches) return finish();
    if (compact.matches) el('chartTitle').closest('section').scrollIntoView({block: 'start'});
    phase = 'flying';
    startTime = performance.now() - progress * duration;
    renderPhase();
    renderTime();
    announce('飞越进行中。');
    tickId = requestAnimationFrame(tick);
  }

  function changeMission(step) {
    missionIndex = (missionIndex + step + missions.length) % missions.length;
    book.select(missionIndex);
    loadRoute();
    announce(`任务 ${mission.id}，${metadata[missionIndex].title}。`);
  }

  function changeFrame(next) {
    if (frame === next) return;
    frame = next;
    book.setFrame(next);
    showFrame();
    draw();
    storageStatus();
    announce(el('frameNote').textContent);
  }

  function editDraft(b, v) {
    book.setDraft(missionIndex, b, v);
    loadRoute();
  }

  const dateFormat = new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
  });

  function logElement(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function renderLog() {
    const list = el('logList');
    list.replaceChildren();
    if (!book.state.flights.length) {
      list.append(logElement('p', 'log-empty', '尚无飞行记录。完成一次飞越后，可在这里调出它的参数和航迹。'));
      return;
    }
    for (const flight of book.state.flights) {
      const recordedMission = missions[flight.mission];
      const result = solve(recordedMission, flight.b, flight.v, 2);
      const verdict = result.collision ? '触及表面' : result.hit ? '抵达窗口' : '偏离窗口';
      const row = logElement('div', 'log-item');
      const copy = logElement('div', 'log-copy');
      const title = `${recordedMission.id} ${metadata[flight.mission].title} · ${verdict}`;
      copy.append(logElement('div', 'log-title', title));
      copy.append(logElement('div', 'log-meta', `${dateFormat.format(flight.time)} · b ${number(flight.b, 1, true)} R · v∞ ${number(flight.v)} km/s`));
      const restore = logElement('button', 'log-restore', '调出航迹');
      restore.type = 'button';
      restore.setAttribute('aria-label', `调出${title}，偏距 ${number(flight.b, 1, true)}，余速 ${number(flight.v)}`);
      restore.addEventListener('click', () => {
        book.restore(flight);
        missionIndex = flight.mission;
        loadRoute(true);
        el('logDialog').close();
        announce(`已调出${title}。`);
      });
      row.append(copy, restore);
      list.append(row);
    }
  }

  function openDialog(id) {
    if (phase === 'flying') pause();
    if (id === 'logDialog') renderLog();
    el(id).showModal();
  }

  function exportRoute() {
    const columns = ['mission_id', 'b_R', 'v_inf_km_s', 't_s', 'planet_x_R', 'planet_y_R',
      'relative_x_R', 'relative_y_R', 'inertial_x_R', 'inertial_y_R',
      'relative_vx_km_s', 'relative_vy_km_s', 'inertial_vx_km_s', 'inertial_vy_km_s'];
    const lines = [columns.join(',')];
    for (const s of route.samples) {
      lines.push([mission.id, draft.b, draft.v, s.t, s.px, s.py, s.x, s.y, s.ix, s.iy,
        s.vx, s.vy, s.vx + mission.planetSpeed, s.vy].join(','));
    }
    const blob = new Blob([lines.join('\r\n') + '\r\n'], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `flyby-${mission.id}-b${draft.b.toFixed(1)}-v${draft.v.toFixed(1)}.csv`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    announce('当前轨迹 CSV 已导出。');
  }

  el('missionPrev').addEventListener('click', () => changeMission(-1));
  el('missionNext').addEventListener('click', () => changeMission(1));
  el('framePlanet').addEventListener('click', () => changeFrame('planet'));
  el('frameInertial').addEventListener('click', () => changeFrame('inertial'));
  el('bSlider').addEventListener('input', e => editDraft(e.target.valueAsNumber, draft.v));
  el('vSlider').addEventListener('input', e => editDraft(draft.b, e.target.valueAsNumber));
  for (const button of document.querySelectorAll('[data-step]')) {
    button.addEventListener('click', () => {
      const slider = el(button.dataset.slider);
      if (button.dataset.step === '1') slider.stepUp();
      else slider.stepDown();
      slider.dispatchEvent(new Event('input'));
    });
  }
  const compact = window.matchMedia('(max-width: 780px)');
  function placeControls() {
    const group = el('inputs');
    if (compact.matches) el('mobileControls').append(group);
    else el('windowBlock').before(group);
  }
  placeControls();
  compact.addEventListener('change', placeControls);
  el('resetDraft').addEventListener('click', () => {
    editDraft(mission.defaultB, mission.defaultV);
    announce('已恢复本任务的初始参数。');
  });
  el('execute').addEventListener('click', execute);
  el('chartPlay').addEventListener('click', execute);
  el('skipFlight').addEventListener('click', finish);
  el('timeline').addEventListener('input', event => {
    if (phase === 'plan') return;
    stopTick();
    progress = event.target.valueAsNumber / 1000;
    if (progress === 1) return finish();
    phase = 'paused';
    renderPhase();
    renderTime();
  });
  el('guideOpen').addEventListener('click', () => openDialog('guideDialog'));
  el('logOpen').addEventListener('click', () => openDialog('logDialog'));
  el('csvExport').addEventListener('click', exportRoute);
  for (const button of document.querySelectorAll('[data-close]')) {
    button.addEventListener('click', () => button.closest('dialog').close());
  }
  reducedMotion.addEventListener('change', () => {
    if (reducedMotion.matches && phase === 'flying') finish();
  });

  // Playback updates every frame. Screen readers get the time on the scrubber.
  el('timeLabel').setAttribute('aria-live', 'off');
  loadRoute();
  if (window.ResizeObserver) new ResizeObserver(draw).observe(el('plot'));
  else window.addEventListener('resize', draw);
})();
