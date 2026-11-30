(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const levels = globalThis.YardLevels;
  const storeKey = 'night-shift-yard.v1';
  const minuteDuration = 1800;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const pad = value => String(value).padStart(2, '0');
  const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const isOver = frame => frame.status === 'failed' || frame.status === 'won';

  function readSave() {
    try {
      const data = JSON.parse(localStorage.getItem(storeKey));
      if (isObject(data) && data.version === 1 && isObject(data.sessions)) return data;
    } catch {
      // Browsers may block storage when the game is opened as a local file.
    }
    return { version: 1, sessions: {} };
  }

  function readSession(route, source) {
    const empty = { tick: 0, commands: {}, best: null };
    if (!isObject(source) || !Number.isInteger(source.tick) || source.tick < 0 ||
        source.tick > route.maxTicks || !isObject(source.commands)) return empty;
    const ids = new Set(Object.values(route.nodes).map(node => node.switch).filter(Boolean));
    const commands = {};
    for (const [key, changes] of Object.entries(source.commands)) {
      const tick = Number(key);
      if (!Number.isInteger(tick) || String(tick) !== key || tick < 0 ||
          tick >= route.maxTicks || !isObject(changes)) return empty;
      commands[tick] = {};
      for (const [id, value] of Object.entries(changes)) {
        if (!ids.has(id) || (value !== 0 && value !== 1)) return empty;
        commands[tick][id] = value;
      }
    }
    const best = Number.isInteger(source.best) && source.best > 0 && source.best <= route.maxTicks
      ? source.best : null;
    return { tick: source.tick, commands, best };
  }

  const saved = readSave();
  const sessions = new Map(levels.map(route => [route.id, readSession(route, saved.sessions[route.id])]));
  let level = levels.find(route => route.id === saved.active) || levels[0];
  let session;
  let state;
  let points;
  let platforms;
  let timetable;
  let running = false;
  let speed = saved.speed === 2 ? 2 : 1;
  let soundOn = saved.sound === true;
  let audio;
  let animation = 0;
  let previousTime = null;
  let elapsed = 0;
  let travel = null;
  let rewindTick = 0;
  const record = createRecordStrip();

  function save() {
    try {
      localStorage.setItem(storeKey, JSON.stringify({
        version: 1, active: level.id, speed, sound: soundOn, sessions: Object.fromEntries(sessions)
      }));
    } catch {
      // The in-memory session still supports undo and replay.
    }
  }

  function localTime(minute) {
    const value = ((minute % 1440) + 1440) % 1440;
    return pad(Math.floor(value / 60)) + ':' + pad(value % 60);
  }

  function clockAt(tick) {
    return localTime(level.startMinute + tick);
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function readyAudio() {
    if (!soundOn) return;
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      audio ||= new Audio();
      if (audio.state === 'suspended') audio.resume().catch(() => {});
    } catch {
      // Audio feedback is optional.
    }
  }

  function tone(frequency, delay = 0) {
    if (!soundOn || !audio || audio.state !== 'running') return;
    const start = audio.currentTime + delay;
    const oscillator = audio.createOscillator();
    const gain = audio.createGain();
    oscillator.type = 'sine';
    oscillator.frequency.setValueAtTime(frequency, start);
    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.exponentialRampToValueAtTime(0.075, start + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.13);
    oscillator.connect(gain).connect(audio.destination);
    oscillator.start(start);
    oscillator.stop(start + 0.15);
    oscillator.onended = () => { oscillator.disconnect(); gain.disconnect(); };
  }

  function reachable(start) {
    const pending = [start];
    const seen = new Set();
    const goals = new Set();
    while (pending.length) {
      const id = pending.pop();
      if (seen.has(id)) continue;
      seen.add(id);
      const node = level.nodes[id];
      if (node.terminal) goals.add(node.terminal);
      else pending.push(...(node.next || []));
    }
    return [...goals].sort();
  }

  function buildSwitches() {
    const list = $('switches');
    list.replaceChildren();
    return Object.values(level.nodes).filter(node => node.switch)
      .sort((a, b) => a.switch.localeCompare(b.switch, 'en', { numeric: true }))
      .map(node => {
        const row = element('div', 'point-row');
        row.append(element('span', 'point-name', node.switch));
        const options = element('div', 'point-options');
        options.setAttribute('role', 'group');
        options.setAttribute('aria-label', node.switch + ' 道岔');
        const choices = node.next.map((id, i) => {
          const dy = level.nodes[id].y - node.y;
          const direction = Math.abs(dy) < 12 ? '直' : dy < 0 ? '上' : '下';
          const goals = reachable(id);
          const label = direction + ' · ' + goals.join('/');
          const button = element('button', 'point-choice', label);
          button.type = 'button';
          const description = node.switch + ' ' + ({ 直: '直行', 上: '向上', 下: '向下' })[direction] +
            '，可通往 ' + goals.map(goal => goal + ' ' + platforms[goal]).join('、');
          button.title = description;
          button.setAttribute('aria-label', description);
          button.addEventListener('click', () => setPoint(node.switch, i));
          options.append(button);
          return { button, label };
        });
        row.append(options);
        list.append(row);
        return { id: node.switch, choices };
      });
  }

  function buildSchedule() {
    const body = $('schedule-body');
    body.replaceChildren();
    return level.trains.map(train => {
      const row = element('tr');
      const idCell = element('td');
      const code = element('span', 'train-code', train.id);
      code.dataset.service = train.id[0].toLowerCase();
      idCell.append(code);
      const timeCell = element('td', 'train-time', clockAt(train.at));
      const destination = element('td', 'train-destination');
      destination.append(element('span', 'dest dest-' + train.to.toLowerCase(), train.to),
        element('span', 'station-name', platforms[train.to]));
      const status = element('td', 'train-status');
      row.append(idCell, timeCell, destination, status);
      body.append(row);
      return { row, status };
    });
  }

  function drawBoard(progress = 1) {
    globalThis.YardBoard.render($('board'), level, state, { onSwitch: setPoint, progress, focusTrain: null });
  }

  function setPoint(id, position) {
    if (isOver(state) || !Object.hasOwn(state.switches, id)) return;
    const next = position === 0 || position === 1 ? position : 1 - state.switches[id];
    if (state.switches[id] === next) return;
    readyAudio();
    const tick = state.tick;
    const earlier = { ...session.commands };
    delete earlier[tick];
    const inherited = globalThis.YardEngine.frame(level, earlier, tick).switches[id];
    const changes = { ...session.commands[tick] };
    if (next === inherited) delete changes[id];
    else changes[id] = next;
    if (Object.keys(changes).length) session.commands[tick] = changes;
    else delete session.commands[tick];
    state = globalThis.YardEngine.frame(level, session.commands, state.tick);
    tone(next ? 740 : 590);
    renderState();
    drawBoard(travelProgress(performance.now()));
    save();
  }

  function decisionBeforeFailure() {
    const failed = new Set(state.trains.filter(t => t.status === 'failed').map(t => t.id));
    for (let tick = state.tick - 1; tick >= 0; tick--) {
      const frame = globalThis.YardEngine.frame(level, session.commands, tick);
      const canReroute = frame.trains.some(train => {
        if (train.status !== 'moving' || (failed.size && !failed.has(train.id))) return false;
        const node = level.nodes[train.node];
        if (!node.switch) return false;
        const otherBranch = node.next[1 - frame.switches[node.switch]];
        return reachable(otherBranch).includes(train.to);
      });
      if (canReroute) return tick;
    }
    return Math.max(0, state.tick - 1);
  }

  function renderOutcome() {
    const outcome = $('outcome');
    outcome.hidden = !isOver(state);
    outcome.dataset.state = state.status;
    if (outcome.hidden) return;
    if (state.status === 'failed') {
      rewindTick = decisionBeforeFailure();
      $('outcome-title').textContent = '调度中断';
      $('outcome-note').textContent = state.reason;
      $('outcome-action').textContent = '退回 ' + clockAt(rewindTick);
    } else {
      $('outcome-title').textContent = '本班次调度完成';
      $('outcome-note').textContent = state.delivered + ' 列车全部到站，耗时 ' + state.tick + ' 分钟。';
      $('outcome-action').textContent = level === levels[levels.length - 1] ? '查看线路' : '下一班次';
    }
  }

  function createRecordStrip() {
    const note = $('record-note');
    if (!note) return null;
    const heading = element('div', 'record-head');
    const title = element('span', 'record-title', '扳岔记录');
    const remove = element('button', 'record-remove', '撤销本刻记录');
    remove.type = 'button';
    const list = element('div', 'record-list');
    list.setAttribute('role', 'group');
    list.setAttribute('aria-label', '选择已记录的扳岔时刻');
    heading.append(title, remove);
    note.replaceChildren(heading, list);
    remove.addEventListener('click', () => {
      const tick = state.tick;
      delete session.commands[tick];
      seek(tick);
      const next = [...list.children].find(button => Number(button.dataset.tick) > tick);
      (next || list.lastElementChild || $('timeline')).focus({ preventScroll: true });
    });
    return { note, list, remove, chips: new Map() };
  }

  function renderRecord() {
    if (!record) return;
    const ticks = Object.keys(session.commands).map(Number).filter(tick =>
      Object.keys(session.commands[tick]).length).sort((a, b) => a - b);
    record.note.hidden = ticks.length === 0;
    record.remove.hidden = !ticks.includes(state.tick);
    for (const [tick, chip] of record.chips) {
      if (ticks.includes(tick)) continue;
      chip.remove();
      record.chips.delete(tick);
    }
    ticks.forEach((tick, index) => {
      let chip = record.chips.get(tick);
      if (!chip) {
        chip = element('button', 'record-chip');
        chip.type = 'button';
        chip.dataset.tick = tick;
        chip.append(element('time', 'record-time'), element('span', 'record-changes'));
        chip.addEventListener('click', () => seek(tick));
        record.chips.set(tick, chip);
      }
      const changes = session.commands[tick];
      const labels = points.filter(point => Object.hasOwn(changes, point.id))
        .map(point => point.id + ' ' + point.choices[changes[point.id]].label);
      const time = clockAt(tick);
      chip.firstElementChild.textContent = time;
      chip.firstElementChild.dateTime = time;
      chip.lastElementChild.textContent = labels.join('、');
      chip.setAttribute('aria-label', '跳至 ' + time + '，' + labels.join('、'));
      if (state.tick === tick) chip.setAttribute('aria-current', 'time');
      else chip.removeAttribute('aria-current');
      const occupant = record.list.children[index];
      if (occupant !== chip) record.list.insertBefore(chip, occupant || null);
    });
  }

  function icon(name, size = 18) {
    return globalThis.YardIcon(name, size);
  }

  function renderState() {
    const stopped = isOver(state);
    const time = clockAt(state.tick);
    $('clock').textContent = time;
    $('current-minute').textContent = time;
    $('delivered').textContent = state.delivered + ' / ' + level.trains.length;
    const mode = stopped ? state.status : running ? 'running' : state.tick ? 'paused' : 'ready';
    $('board-status').dataset.state = mode;
    $('board-status').textContent = { ready: '待发', running: '运行中', paused: '已暂停',
      failed: '调度中断', won: '已完成' }[mode];
    const run = $('run');
    const runText = running ? '暂停运行' : stopped ? '重播记录' : state.tick ? '继续运行' : '开始运行';
    run.innerHTML = icon(running ? 'pause' : 'play') + '<span>' + runText + '</span>';
    run.setAttribute('aria-label', runText);
    $('back').disabled = state.tick === 0;
    $('step').disabled = stopped;
    $('speed').textContent = speed + '×';
    $('speed').setAttribute('aria-label', '当前 ' + speed + ' 倍速，点击切换速度');
    $('sound').innerHTML = icon(soundOn ? 'sound' : 'mute');
    $('sound').setAttribute('aria-pressed', String(soundOn));
    $('sound').setAttribute('aria-label', soundOn ? '关闭提示音' : '开启提示音');
    $('sound').title = $('sound').getAttribute('aria-label');
    const timeline = $('timeline');
    timeline.value = state.tick;
    timeline.setAttribute('aria-valuetext', time);
    timeline.style.setProperty('--progress', (100 * state.tick / level.maxTicks) + '%');
    points.forEach(point => point.choices.forEach(({ button }, position) => {
      button.disabled = stopped;
      button.setAttribute('aria-pressed', String(state.switches[point.id] === position));
    }));
    state.trains.forEach((train, i) => {
      const { row, status } = timetable[i];
      row.dataset.state = train.status;
      status.dataset.state = train.status;
      status.textContent = { waiting: '待发', moving: '在途', arrived: '到站', failed: '异常' }[train.status];
    });
    renderOutcome();
    renderRecord();
  }

  function stopAnimation() {
    cancelAnimationFrame(animation);
    animation = 0;
    previousTime = null;
    elapsed = 0;
    travel = null;
    running = false;
  }

  function pause() {
    stopAnimation();
    renderState();
    drawBoard();
  }

  function seek(tick) {
    stopAnimation();
    goTo(tick);
    renderState();
    drawBoard();
  }

  function goTo(tick) {
    const target = Math.min(level.maxTicks, Math.max(0, Math.round(tick)));
    state = globalThis.YardEngine.frame(level, session.commands, target);
    session.tick = state.tick;
    if (state.status === 'won') session.best = Math.min(session.best ?? Infinity, state.tick);
    save();
  }

  function travelProgress(now) {
    return travel ? Math.max(0, Math.min(1, (now - travel.start) / travel.duration)) : 1;
  }

  function pulse(now) {
    animation = 0;
    if (running) {
      elapsed += previousTime === null ? 0 : Math.min(now - previousTime, 150) * speed;
      previousTime = now;
      if (elapsed >= minuteDuration) {
        elapsed -= minuteDuration;
        const delivered = state.delivered;
        goTo(state.tick + 1);
        if (isOver(state)) running = false;
        if (state.status === 'failed') tone(190);
        else if (state.delivered > delivered) { tone(660); tone(880, 0.12); }
        travel = reducedMotion.matches ? null : { start: now, duration: 600 / speed };
        renderState();
        drawBoard(travel ? 0 : 1);
      }
    }
    if (travel) {
      const progress = travelProgress(now);
      drawBoard(progress);
      if (progress >= 1) travel = null;
    }
    if (running || travel) animation = requestAnimationFrame(pulse);
  }

  function toggleRun() {
    if (running) { pause(); return; }
    readyAudio();
    stopAnimation();
    if (isOver(state)) goTo(0);
    running = true;
    renderState();
    drawBoard();
    animation = requestAnimationFrame(pulse);
  }

  function loadLevel(next) {
    stopAnimation();
    level = next;
    session = sessions.get(next.id);
    platforms = Object.fromEntries(Object.values(level.nodes).filter(node => node.terminal)
      .map(node => [node.terminal, node.label]));
    points = buildSwitches();
    timetable = buildSchedule();
    const number = pad(levels.indexOf(level) + 1);
    $('level-number').textContent = number;
    $('level-title').textContent = level.name;
    $('mission').textContent = level.subtitle;
    if ($('route-count')) $('route-count').textContent = number + ' / ' + pad(levels.length);
    $('timeline').min = 0;
    $('timeline').max = level.maxTicks;
    $('timeline-start').textContent = clockAt(0);
    $('timeline-end').textContent = clockAt(level.maxTicks);
    seek(session.tick);
  }

  function showRoutes() {
    pause();
    const list = $('route-list');
    list.replaceChildren();
    levels.forEach((route, index) => {
      const record = sessions.get(route.id);
      const btn = element('button', 'route-option');
      btn.type = 'button';
      if (route.id === level.id) btn.setAttribute('aria-current', 'true');
      const info = element('span', 'route-info');
      info.append(element('strong', '', route.name), element('small', '',
        localTime(route.startMinute) + ' 发车 · ' + route.trains.length + ' 列车 · ' +
        Object.values(route.nodes).filter(node => node.switch).length + ' 组道岔'));
      btn.append(element('span', 'route-index', pad(index + 1)), info,
        element('span', 'route-state', record.best !== null ? '已完成' :
          route.id === level.id ? '当前' : record.tick ? '进行中' : '待值班'));
      btn.addEventListener('click', () => {
        $('route-dialog').close();
        loadLevel(route);
      });
      list.append(btn);
    });
    $('route-dialog').showModal();
  }

  function showHelp() {
    pause();
    $('help-dialog').showModal();
  }

  $('run').addEventListener('click', toggleRun);
  $('back').addEventListener('click', () => seek(state.tick - 1));
  $('step').addEventListener('click', () => seek(state.tick + 1));
  $('timeline').addEventListener('input', event => seek(Number(event.target.value)));
  $('speed').addEventListener('click', () => {
    speed = speed === 1 ? 2 : 1;
    renderState();
    save();
  });
  $('reset').addEventListener('click', () => {
    session.commands = {};
    seek(0);
  });
  $('sound').addEventListener('click', () => {
    soundOn = !soundOn;
    readyAudio();
    tone(660);
    renderState();
    save();
  });
  $('outcome-action').addEventListener('click', () => {
    if (state.status === 'failed') seek(rewindTick);
    else if (state.status === 'won') {
      const next = levels[levels.indexOf(level) + 1];
      if (next) loadLevel(next);
      else showRoutes();
    }
  });
  $('routes-open').addEventListener('click', showRoutes);
  $('help-open').addEventListener('click', showHelp);
  document.querySelectorAll('[data-close]').forEach(button => {
    button.addEventListener('click', () => button.closest('dialog')?.close());
  });
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.repeat || event.ctrlKey || event.altKey || event.metaKey ||
        document.querySelector('dialog[open]') || event.target.closest('input, select, textarea, [contenteditable="true"]')) return;
    if (event.code === 'Space') {
      event.preventDefault();
      toggleRun();
    } else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      seek(state.tick + (event.key === 'ArrowLeft' ? -1 : 1));
    } else if (/^[1-9]$/.test(event.key)) {
      const point = points[Number(event.key) - 1];
      if (point) { event.preventDefault(); setPoint(point.id); }
    } else if (event.key === '?') {
      event.preventDefault();
      showHelp();
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && (running || travel)) pause();
  });
  loadLevel(level);
})();
