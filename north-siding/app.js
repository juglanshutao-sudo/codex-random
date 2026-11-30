(() => {
  'use strict';

  const { LEVELS, CAPS, HEAD_CAP, legalMoves, applyMove, isWon, solve } = window.YardEngine;
  const drawing = window.YardDrawing;
  const byId = id => document.getElementById(id);
  const pad = value => String(value).padStart(2, '0');
  const trackNames = ['A', 'B', 'C'];
  const trackButtons = Array.from(byId('track-buttons').querySelectorAll('[data-track]'));
  const countButtons = Array.from(byId('count-buttons').querySelectorAll('[data-count]'));
  const dialog = byId('dialog');
  const storagePrefix = 'north-siding:v1:';
  const sessions = new Map();
  let level, session, selectedTrack, selectedCount;
  let pendingHint = null;
  let nextHintId = 0;
  let route = null;
  let suggestion = null;
  let drawnState, drawnTrack, dialogOpener;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function readStored(key) {
    try {
      return JSON.parse(localStorage.getItem(storagePrefix + key));
    } catch {
      return null;
    }
  }

  function writeStored(key, value) {
    try {
      localStorage.setItem(storagePrefix + key, JSON.stringify(value));
    } catch {
      // A private or full browser store still permits the entire session in memory.
    }
  }

  function validBest(score, timetable) {
    return Number.isSafeInteger(score) && score >= timetable.par;
  }

  function getSession(timetable) {
    if (sessions.has(timetable.id)) return sessions.get(timetable.id);
    const saved = readStored('level:' + timetable.id);
    const game = { state: timetable.state, moves: [], best: null };
    if (validBest(saved?.best, timetable)) game.best = saved.best;
    if (Array.isArray(saved?.moves)) {
      let state = timetable.state;
      for (const move of saved.moves) {
        if (!move || isWon(state, timetable.order)) {
          state = null;
          break;
        }
        state = applyMove(state, move);
        if (!state) break;
      }
      if (state) {
        game.state = state;
        game.moves = saved.moves.map(({ track, type, count }) => ({ track, type, count }));
        if (isWon(state, timetable.order)) {
          game.best = Math.min(game.best ?? Infinity, game.moves.length);
        }
      }
    }
    sessions.set(timetable.id, game);
    return game;
  }

  function save() {
    const key = 'level:' + level.id;
    const previousBest = readStored(key)?.best;
    if (validBest(previousBest, level)) {
      session.best = Math.min(session.best ?? Infinity, previousBest);
    }
    writeStored(key, { moves: session.moves, best: session.best });
  }

  function done() {
    return isWon(session.state, level.order);
  }

  function matches(move, other) {
    return other && move.type === other.type && move.track === other.track && move.count === other.count;
  }

  function carNames(move, state) {
    const cars = move.type === 'pull' ? state.tracks[move.track].slice(0, move.count) : state.head.slice(-move.count);
    return cars.join('、') + ' 号车';
  }

  function describe(move, state) {
    const name = trackNames[move.track] + ' 道';
    const cargo = state ? carNames(move, state) : move.count + ' 节';
    return move.type === 'pull' ? '从 ' + name + '牵出 ' + cargo : '向 ' + name + '推入 ' + cargo;
  }

  function actionButton(label, action, className, handler) {
    const button = element('button', className, label);
    button.type = 'button';
    button.dataset.dialogAction = action;
    button.addEventListener('click', handler);
    return button;
  }

  function setStatus(message) {
    byId('status').replaceChildren(message);
    if (done()) {
      byId('status').append(' ', actionButton('查看调度结果', 'result', 'status-action', showVictory));
    }
  }

  function selectionStatus() {
    const available = legalMoves(session.state).filter(move => move.track === selectedTrack && move.count === selectedCount);
    const actions = available.map(move => (move.type === 'pull' ? '牵出 ' : '推入 ') + carNames(move, session.state)).join('，或');
    const name = trackNames[selectedTrack] + ' 道';
    return actions ? name + '已接通，可' + actions + '。' : name + '暂无可用操作，请切换股道。';
  }

  function chooseValidCount() {
    const available = legalMoves(session.state).filter(move => move.track === selectedTrack);
    if (!available.some(move => move.count === selectedCount)) {
      selectedCount = available.length ? Math.min(...available.map(move => move.count)) : 1;
    }
  }

  function stopHint() {
    if (pendingHint?.worker) pendingHint.worker.terminate();
    pendingHint = null;
    suggestion = null;
  }

  function selectTrack(track) {
    if (done()) return;
    stopHint();
    selectedTrack = track;
    chooseValidCount();
    render();
    setStatus(selectionStatus());
  }

  function selectCount(count) {
    if (done()) return;
    stopHint();
    selectedCount = count;
    render();
    setStatus(selectionStatus());
  }

  function renderOrder() {
    let matching = true;
    const cars = level.order.map((id, index) => {
      matching = matching && session.state.tracks[0][index] === id;
      const item = element('li', matching ? 'order-car matched' : 'order-car');
      item.setAttribute('aria-label', '第 ' + (index + 1) + ' 节，' + id + ' 号车' + (matching ? '，已就位' : ''));
      item.insertAdjacentHTML('beforeend', drawing.wagon(id));
      item.firstElementChild.setAttribute('aria-hidden', 'true');
      item.append(element('span', 'order-number', String(id)));
      return item;
    });
    const order = byId('order');
    order.style.setProperty('--order-count', String(level.order.length));
    order.replaceChildren(...cars);
  }

  function renderHistory() {
    const total = session.moves.length;
    const entries = session.moves.slice(-3).reverse().map((move, index) => {
      const item = element('li');
      item.append(element('span', 'history-step', pad(total - index)), element('span', '', describe(move)));
      return item;
    });
    if (!entries.length) {
      const empty = element('li', 'history-empty');
      empty.append(element('span', 'history-step', '—'), element('span', '', '等待首条调车记录'));
      entries.push(empty);
    }
    byId('history').replaceChildren(...entries);
  }

  function setSelected(button, selected) {
    button.setAttribute('aria-pressed', String(selected));
    button.classList.toggle('selected', selected);
  }

  function actionTitle(type) {
    const head = session.state.head.length;
    const cars = session.state.tracks[selectedTrack].length;
    if (type === 'pull') {
      if (cars < selectedCount) return '该股道只有 ' + cars + ' 节车厢';
      if (head + selectedCount > HEAD_CAP) return '牵出线最多容纳 3 节车厢';
    } else {
      if (head < selectedCount) return head ? '牵出线上只有 ' + head + ' 节车厢' : '先将车厢牵到牵出线上';
      if (cars + selectedCount > CAPS[selectedTrack]) return trackNames[selectedTrack] + ' 道最多容纳 ' + CAPS[selectedTrack] + ' 节车厢';
    }
    const cargo = carNames({track: selectedTrack, count: selectedCount, type}, session.state);
    return type === 'pull' ? '从 ' + trackNames[selectedTrack] + ' 道牵出 ' + cargo + ' 至牵出线' : '从牵出线将 ' + cargo + ' 推入 ' + trackNames[selectedTrack] + ' 道';
  }

  function render() {
    const won = done();
    const allowed = legalMoves(session.state).filter(move => move.track === selectedTrack);
    byId('level-name').textContent = level.name;
    byId('level-code').textContent = level.code;
    byId('level-difficulty').textContent = level.difficulty;
    byId('level-phase').textContent = pad(LEVELS.indexOf(level) + 1) + ' / ' + pad(LEVELS.length);
    byId('moves').textContent = pad(session.moves.length);
    byId('par').textContent = pad(level.par);
    byId('best').textContent = session.best === null ? '—' : pad(session.best);
    const pushTrack = byId('push-track');
    if (pushTrack) pushTrack.textContent = trackNames[selectedTrack];
    for (const button of trackButtons) {
      const track = Number(button.dataset.track);
      setSelected(button, track === selectedTrack);
      button.disabled = won;
    }
    for (const button of countButtons) {
      const count = Number(button.dataset.count);
      setSelected(button, count === selectedCount);
      button.disabled = won || !allowed.some(move => move.count === count);
      button.title = won ? '本班作业已完成' : button.disabled ? '当前线路无法调动 ' + count + ' 节' : '调动 ' + count + ' 节';
    }
    for (const type of ['pull', 'push']) {
      const button = byId(type);
      button.disabled = won || !allowed.some(move => move.type === type && move.count === selectedCount);
      button.title = won ? '本班作业已完成' : actionTitle(type);
      button.setAttribute('aria-label', type === 'pull' ? '从 ' + trackNames[selectedTrack] + ' 道牵出至牵出线' : '从牵出线推入 ' + trackNames[selectedTrack] + ' 道');
      button.classList.toggle('suggested', suggestion?.type === type);
    }
    byId('undo').disabled = !session.moves.length;
    byId('reset').disabled = !session.moves.length;
    byId('hint').disabled = won || Boolean(pendingHint);
    byId('hint').setAttribute('aria-busy', String(Boolean(pendingHint)));
    if (drawnState !== session.state || drawnTrack !== selectedTrack) {
      const yard = byId('yard');
      yard.setAttribute('aria-disabled', String(won));
      drawing.render(yard, session.state, selectedTrack, selectTrack, won);
      drawnState = session.state;
      drawnTrack = selectedTrack;
    }
    renderOrder();
    renderHistory();
  }

  function activate(timetable) {
    stopHint();
    route = null;
    level = timetable;
    session = getSession(level);
    const allowed = legalMoves(session.state);
    selectedTrack = (allowed.find(move => move.type === 'pull') ?? allowed[0])?.track ?? 0;
    selectedCount = 1;
    writeStored('current', level.id);
    render();
    setStatus(done() ? '本班编组已完成，列车准予发车。' : selectionStatus());
  }

  function play(type) {
    if (done()) return;
    const move = { track: selectedTrack, type, count: selectedCount };
    const state = applyMove(session.state, move);
    if (!state) return;
    const feedback = '已' + describe(move, session.state) + '。';
    route = matches(move, route?.[0]) ? route.slice(1) : null;
    stopHint();
    session.state = state;
    session.moves.push(move);
    if (done()) session.best = Math.min(session.best ?? Infinity, session.moves.length);
    save();
    chooseValidCount();
    const trigger = document.activeElement;
    render();
    if (done()) {
      setStatus('本班编组已完成，列车准予发车。');
      showVictory();
    } else {
      setStatus(feedback);
      if (trigger?.disabled) trackButtons[selectedTrack].focus({ preventScroll: true });
    }
  }

  function undoMove() {
    const move = session.moves.at(-1);
    if (!move) return;
    const inverse = { ...move, type: move.type === 'pull' ? 'push' : 'pull' };
    const state = applyMove(session.state, inverse);
    if (!state) return;
    stopHint();
    route = null;
    session.state = state;
    session.moves.pop();
    selectedTrack = move.track;
    selectedCount = move.count;
    save();
    render();
    setStatus('已撤销「' + describe(move) + '」。');
    if (byId('undo').disabled) trackButtons[selectedTrack].focus({ preventScroll: true });
  }

  function showHint(moves) {
    if (pendingHint?.worker) pendingHint.worker.terminate();
    pendingHint = null;
    const move = Array.isArray(moves) ? moves[0] : null;
    if (!move || !legalMoves(session.state).some(legal => matches(legal, move))) {
      suggestion = null;
      route = null;
      render();
      setStatus('暂未找到调度方案，可撤销一步后重试。');
      return;
    }
    route = moves;
    suggestion = move;
    selectedTrack = move.track;
    selectedCount = move.count;
    render();
    setStatus('建议' + describe(move, session.state) + '。');
    if (!dialog.open && (document.activeElement === document.body || document.activeElement === byId('hint'))) {
      byId(move.type).focus({ preventScroll: true });
      byId('status').scrollIntoView({ block: 'nearest' });
    }
  }

  function requestHint() {
    if (done() || pendingHint) return;
    if (route?.length) {
      showHint(route);
      return;
    }
    const request = { id: ++nextHintId, worker: null };
    pendingHint = request;
    render();
    setStatus('正在查找最短调度方案…');
    function solveHere() {
      if (pendingHint !== request) return;
      if (request.worker) request.worker.terminate();
      request.worker = null;
      setTimeout(() => {
        if (pendingHint !== request) return;
        try {
          showHint(solve(session.state, level.order));
        } catch {
          showHint(null);
        }
      }, 0);
    }
    if (location.protocol === 'file:' || typeof Worker === 'undefined') {
      solveHere();
      return;
    }
    try {
      request.worker = new Worker('solver-worker.js');
      request.worker.onmessage = event => {
        if (pendingHint === request && event.data?.id === request.id) showHint(event.data.moves);
      };
      request.worker.onerror = event => {
        event.preventDefault();
        solveHere();
      };
      request.worker.onmessageerror = solveHere;
      request.worker.postMessage({ id: request.id, state: session.state, order: level.order });
    } catch {
      solveHere();
    }
  }

  function displayDialog(title, content, initialFocus) {
    if (!dialog.open) dialogOpener = document.activeElement;
    const heading = element('h2', 'dialog-title', title);
    heading.id = 'dialog-title';
    heading.tabIndex = -1;
    byId('dialog-body').replaceChildren(heading, ...content);
    if (!dialog.open) dialog.showModal();
    (initialFocus ?? heading).focus({ preventScroll: true });
  }

  function closeDialog(target) {
    if (!dialog.open) return;
    dialog.close();
    const fallback = done() ? byId('status').querySelector('button') : trackButtons[selectedTrack];
    const focus = target ?? dialogOpener;
    (focus?.isConnected && !focus.disabled && focus !== document.body ? focus : fallback)?.focus({ preventScroll: true });
  }

  function showLevels() {
    const list = element('div', 'level-list');
    let current;
    LEVELS.forEach((timetable, index) => {
      const game = getSession(timetable);
      const button = actionButton('', 'select-level', 'level-option', () => {
        activate(timetable);
        closeDialog(byId('levels'));
      });
      button.dataset.level = timetable.id;
      const detail = element('span', 'level-detail');
      detail.append(element('strong', '', timetable.name), element('small', '', timetable.difficulty + ' · 最短 ' + timetable.par + ' 步'));
      const progress = game.best !== null ? '最佳 ' + game.best + ' 步' : game.moves.length ? '已走 ' + game.moves.length + ' 步' : '';
      button.append(element('span', 'level-number', pad(index + 1)), detail, element('span', 'level-mark', progress));
      if (level === timetable) {
        button.setAttribute('aria-current', 'true');
        button.classList.add('current');
        current = button;
        if (!progress) button.lastElementChild.textContent = '本班';
      }
      list.append(button);
    });
    displayDialog('班次表', [list], current);
  }

  function showRules() {
    const rules = element('ol', 'rules-list');
    for (const [title, detail] of [
      ['读编组单', '在 A 道从道岔端向车挡端排出指定顺序。指定车厢之后可以留有其他车厢，牵出线须清空。'],
      ['接通股道', '点站场图中的一条股道，或在调车台选择 A、B、C。A 道可停 5 节，B 道和 C 道各可停 3 节。'],
      ['调动车厢', '选择 1 至 3 节。牵出会把靠近道岔的车厢拉到牵出线。推入会把牵出线上靠近道岔的车厢送进股道。成组移动时，车厢之间的顺序保持不变。'],
      ['计算步数', '每次牵出或推入计 1 步。切换道岔、选择节数和查看调度提示均不计步。牵出线最多停 3 节。'],
    ]) {
      const item = element('li');
      item.append(element('strong', '', title), element('p', '', detail));
      rules.append(item);
    }
    const actions = element('div', 'dialog-actions');
    actions.append(actionButton('返回站场', 'close', 'dialog-button primary', () => closeDialog()));
    displayDialog('调车手册', [rules, actions]);
  }

  function restart() {
    session.state = level.state;
    session.moves = [];
    save();
    activate(level);
    closeDialog(trackButtons[selectedTrack]);
    setStatus('已重开本班作业。');
  }

  function confirmReset() {
    if (!session.moves.length) return;
    const actions = element('div', 'dialog-actions');
    const cancel = actionButton('保留进度', 'cancel', 'dialog-button', () => closeDialog());
    actions.append(cancel, actionButton('重新开始', 'confirm-reset', 'dialog-button primary', restart));
    displayDialog('重开本班作业？', [element('p', 'dialog-intro', '清除「' + level.name + '」本次的 ' + session.moves.length + ' 步调车记录，保留个人最佳成绩。'), actions], cancel);
  }

  function showVictory() {
    const next = LEVELS[LEVELS.indexOf(level) + 1];
    const detail = level.name + '已按单编组，本次调车共 ' + session.moves.length + ' 步。' + (session.moves.length === level.par ? '你走出了最短解。' : '本班最短解为 ' + level.par + ' 步。');
    const actions = element('div', 'dialog-actions');
    const primary = next
      ? actionButton('下一班', 'next', 'dialog-button primary', () => {
          activate(next);
          closeDialog(trackButtons[selectedTrack]);
        })
      : actionButton('查看班次表', 'levels', 'dialog-button primary', showLevels);
    if (next) actions.append(actionButton('班次表', 'levels', 'dialog-button', showLevels));
    actions.append(actionButton('再调一次', 'replay', 'dialog-button', restart), primary);
    displayDialog('编组完成，准予发车', [element('p', 'dialog-intro', detail), actions], primary);
  }

  for (const button of trackButtons) {
    button.addEventListener('click', () => selectTrack(Number(button.dataset.track)));
  }
  for (const button of countButtons) {
    button.addEventListener('click', () => selectCount(Number(button.dataset.count)));
  }
  for (const type of ['pull', 'push']) byId(type).addEventListener('click', () => play(type));
  byId('undo').addEventListener('click', undoMove);
  byId('reset').addEventListener('click', confirmReset);
  byId('hint').addEventListener('click', requestHint);
  byId('levels').addEventListener('click', showLevels);
  byId('rules').addEventListener('click', showRules);
  byId('dialog-close').addEventListener('click', () => closeDialog());
  dialog.addEventListener('cancel', event => {
    event.preventDefault();
    closeDialog();
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) closeDialog();
  });

  const previous = readStored('current');
  activate(LEVELS.find(timetable => timetable.id === previous) ?? LEVELS[0]);
})();
