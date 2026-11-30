(() => {
  'use strict';
  const rail = globalThis.NightRail;
  const byId = id => document.getElementById(id);
  const icon = name => '<svg class="icon" aria-hidden="true"><use href="#i-' + name + '"/></svg>';
  const pad = n => String(n).padStart(2, '0');
  const storageKey = 'night-switch:operator:v1';
  const switchKeys = ['A', 'B', 'C'];
  const destinations = { A: ['北线', '南线'], B: ['北岭', '中街'], C: ['南港', '中街'] };
  const START_INTERVAL = 1900;

  // Keep independent shifts in independent storage keys. A tab playing a different
  // shift must never replace another tab's route or erase an earned completion.
  const unsaved = new Map();
  function stored(key, fallback) {
    if (unsaved.has(key)) return unsaved.get(key);
    try { return localStorage.getItem(storageKey + ':' + key) ?? fallback; }
    catch { return fallback; }
  }
  function write(key, value) {
    try {
      localStorage.setItem(storageKey + ':' + key, value);
      unsaved.delete(key);
    } catch { unsaved.set(key, value); }
  }
  const book = { selected: Number(stored('selected', 1)), records: {}, cleared: [] };
  function refreshBook() {
    for (const item of rail.levels) {
      const record = stored('shift:' + item.id, book.records[item.id] || '');
      book.records[item.id] = /^[.ABC]*$/.test(record) ? record : '';
      if (stored('cleared:' + item.id, '') === '1' && !book.cleared.includes(item.id)) book.cleared.push(item.id);
    }
  }
  let level;
  let state;
  let history = [];
  let log = '';
  let interval = 0;
  let advisory = '';
  const dialog = byId('dialog');

  function save() {
    book.records[level.id] = log;
    write('shift:' + level.id, log);
    if (state.status === 'won') {
      if (!book.cleared.includes(level.id)) book.cleared.push(level.id);
      write('cleared:' + level.id, '1');
    }
  }
  function finished() { return state.status === 'lost' || state.status === 'won'; }
  function stop() { clearInterval(interval); interval = 0; }
  function nextState(action) {
    return action === '.' ? rail.step(level, state) : rail.toggle(level, state, action);
  }
  function select(id, fromStorage = false) {
    stop();
    refreshBook();
    level = rail.levels.find(item => item.id === id) || rail.levels[0];
    state = rail.initial(level);
    history = [];
    log = '';
    advisory = '';
    for (const action of book.records[level.id] || '') {
      if (finished()) break;
      history.push(state);
      state = nextState(action);
      log += action;
    }
    if (!fromStorage) {
      book.selected = level.id;
      write('selected', String(level.id));
      if (dialog.open) dialog.close();
    }
    render();
  }
  function act(action) {
    if (finished()) return;
    const result = nextState(action);
    history.push(state);
    log += action;
    state = result;
    advisory = '';
    if (finished()) stop();
    save();
    render();
  }
  function undo() {
    if (!history.length) return;
    stop();
    state = history.pop();
    log = log.slice(0, -1);
    advisory = '';
    save();
    render();
  }
  function reset() {
    stop();
    state = rail.initial(level);
    history = [];
    log = '';
    advisory = '';
    save();
    if (dialog.open) dialog.close();
    render();
  }
  function play() {
    if (state.status === 'lost') return undo();
    if (state.status === 'won') return advanceShift();
    if (interval) { stop(); render(); return; }
    interval = setInterval(() => act('.'), START_INTERVAL);
    act('.');
  }
  function step() { stop(); act('.'); }
  function hint() {
    stop();
    const advice = rail.hint(level, state);
    advisory = advice ? advice.message : '目前的路线已无法准点到站。撤销到上一次分岔前，再查看提示。';
    render();
  }
  function advanceShift() {
    const next = rail.levels[rail.levels.indexOf(level) + 1];
    if (next) select(next.id);
    else chooseShift();
  }
  function showDialog(title, content) {
    stop();
    render();
    byId('dialog-title').textContent = title;
    dialog.setAttribute('aria-labelledby', 'dialog-title');
    byId('dialog-body').innerHTML = content;
    if (!dialog.open) dialog.showModal();
  }
  function chooseShift() {
    refreshBook();
    showDialog('选择班次', rail.levels.map(item => {
      const selected = item.id === level.id;
      const done = book.cleared.includes(item.id);
      const details = [rail.time(item.start), done ? '已通关' : selected ? '当前班次' : book.records[item.id] ? '进行中' : item.trains.length + ' 趟列车'];
      return '<button class="dialog-choice' + (selected ? ' current' : '') + '" data-shift="' + item.id + '"' + (selected ? ' aria-current="true"' : '') + '><b>' + pad(item.id) + '</b><strong>' + item.title + '</strong><span>' + details.join(' · ') + '</span></button>';
    }).join('') + '<div class="read-ticket"><label class="read-ticket-label">回放行车票<input type="file" accept=".svg,image/svg+xml" id="ticket-file" aria-label="选择行车票 SVG"></label><span>选择保存的 SVG 车票</span></div><p id="ticket-error" role="status"></p>');
  }
  function reviewThisShift() {
    if (state.status === 'won') NightReplay.open(NightTicket.replay(level, history, state), {showDialog});
  }
  async function loadTicket(input) {
    const file = input.files[0];
    if (!file) return;
    const errorBox = byId('ticket-error');
    input.value = '';
    try {
      if (file.size > 256 * 1024) throw new Error('文件过大。请选择游戏保存的 SVG 行车票。');
      const replay = NightTicket.read(await file.text());
      if (dialog.open && dialog.contains(input)) NightReplay.open(replay, {showDialog});
    } catch (error) {
      if (dialog.open && dialog.contains(input)) errorBox.textContent = error.message || '未能读取这张行车票。';
    }
  }
  function manual() {
    showDialog('行车手册',
      '<ol class="manual-list"><li>先看任务单上的始发站、目的地和最迟到站时间。图上的红色车牌表示列车当前位置。</li>' +
      '<li>点图上的 A、B、C，或下方对应的道岔控制，切换接通的轨道。列车离开道岔时才决定方向。</li>' +
      '<li>「走一分钟」让所有列车各走一段。「开始运行」会自动走时，随时可以暂停、扳道岔或撤销。</li>' +
      '<li>每列车都要准点抵达指定车站。同一分钟进入同一区段会触发冲突。卡住时可看调度提示，通关后可保存行车票。</li></ol>' +
      '<p class="shortcuts">空格　运行 / 暂停　·　句号　走一分钟<br>1 / 2 / 3　扳动 A / B / C　·　Z　撤销</p>');
  }
  function restart() {
    if (!history.length) return;
    showDialog('重开本班', '<p class="modal-question">将「' + level.title + '」的时钟拨回 ' + rail.time(level.start) + '，重新安排这班列车。</p><button class="confirm-action" id="confirm-reset">重开本班</button>');
  }
  function downloadTicket() {
    if (state.status !== 'won') return;
    const svg = NightTicket.create(level, history, state);
    const url = URL.createObjectURL(new Blob([svg], {type:'image/svg+xml;charset=utf-8'}));
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = '夜班道岔-' + pad(level.id) + '-' + level.title + '-行车票.svg';
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
  }

  function leverGraphic(key, setting) {
    // B branches down on the landscape plan and right on the portrait plan.
    // C is the mirror junction. Both glyphs use the board's travel direction.
    const mirror = key === 'C';
    const wide = mirror ? ['M2 22h28', 'M2 22h7L23 7h7'] : ['M2 8h28', 'M2 8h7l14 14h7'];
    const vertical = mirror ? ['M23 2v26', 'M23 2v7L8 23v5'] : ['M8 2v26', 'M8 2v7l15 14v5'];
    const lines = (type, paths) => '<g class="' + type + '"><path class="branch-spare" d="' + paths[1 - setting] + '"/><path class="set" d="' + paths[setting] + '"/></g>';
    return '<svg class="lever-figure" aria-hidden="true" viewBox="0 0 32 30" fill="none">' +
      lines('wide-glyph', wide) + lines('compact-glyph', vertical) + '</svg>';
  }
  function renderLevers() {
    const holder = byId('levers');
    if (!holder.children.length) {
      for (const key of switchKeys) {
        const button = document.createElement('button');
        button.className = 'lever';
        button.dataset.switch = key;
        button.addEventListener('click', () => act(key));
        holder.append(button);
      }
    }
    for (const button of holder.children) {
      const key = button.dataset.switch;
      const setting = state.switches[key];
      const mode = setting ? '转线' : '直行';
      const line = destinations[key][setting];
      button.innerHTML = '<span class="lever-letter">' + key + '</span><span class="lever-copy"><strong>' + mode + '</strong><small>往' + line + '</small></span>' + leverGraphic(key, setting);
      button.dataset.setting = setting;
      button.setAttribute('aria-label', '道岔 ' + key + '，当前' + mode + '往' + line + '，点击切换');
      button.setAttribute('aria-pressed', String(Boolean(setting)));
      button.disabled = finished();
    }
  }
  function renderSchedule() {
    const table = level.trains.map(train => {
      const movement = state.delivered.includes(train.id) ? 'done' : state.positions[train.id] ? 'present' : 'pending';
      const label = {done:'已到站', present:'在线', pending:'待发'}[movement];
      const name = key => rail.nodes[key].name;
      return '<tr data-movement="' + movement + '"><td><b class="train-id" aria-label="' + train.id + ' ' + label + '" title="' + label + '"><i aria-hidden="true"></i>' + train.id + '</b></td><td>' + name(train.from) + '<span class="route-sep"> › </span>' + name(train.to) + '</td><td class="sched-time">' + rail.time(level.start + train.at) + '</td><td class="sched-time">' + rail.time(level.start + train.due) + '</td></tr>';
    });
    byId('schedule').innerHTML = '<table aria-label="列车时刻表"><thead><tr><th scope="col">车次</th><th scope="col">区间</th><th scope="col">发车</th><th scope="col">最迟到站</th></tr></thead><tbody>' + table.join('') + '</tbody></table>';
    byId('delivery-count').textContent = state.delivered.length + ' / ' + level.trains.length + ' 已到站';
  }
  function render() {
    byId('clock').textContent = rail.time(level.start + state.tick);
    byId('clock').dateTime = byId('clock').textContent;
    byId('shift-count').textContent = pad(level.id) + ' / ' + pad(rail.levels.length);
    byId('docket-number').textContent = 'NO. ' + String(level.id).padStart(3, '0');
    byId('level-name').textContent = level.title;
    byId('shift-number').textContent = 'Shift ' + pad(level.id);
    byId('brief').textContent = level.brief;
    byId('pocket-progress').textContent = level.title + ' · ' + state.delivered.length + ' / ' + level.trains.length + ' 已到站';
    const approaching = level.trains.filter(train => state.positions[train.id]).sort((a, b) => a.due - b.due)[0];
    byId('pocket-instruction').textContent = state.tick > 0 && approaching && !finished()
      ? approaching.id + ' 要在 ' + rail.time(level.start + approaching.due) + ' 前抵达' + rail.nodes[approaching.to].name + '。'
      : level.brief;
    const last = level.id === rail.levels[rail.levels.length - 1].id;
    const nextText = last ? '班次总览' : '下一班次';
    const playLabel = state.status === 'lost' ? '撤回一步' : state.status === 'won' ? nextText : interval ? '暂停运行' : state.tick ? '继续运行' : '开始运行';
    const playIcon = state.status === 'lost' ? 'undo' : state.status === 'won' ? 'enter' : interval ? 'pause' : 'play';
    byId('play').innerHTML = icon(playIcon) + playLabel;
    byId('step').disabled = finished();
    byId('undo').disabled = !history.length;
    byId('restart').disabled = !history.length;
    byId('hint').disabled = finished();
    byId('status').textContent = advisory || state.message;
    const alert = byId('board-alert');
    alert.hidden = !(advisory || finished());
    alert.dataset.tone = state.status;
    alert.textContent = alert.hidden ? '' : state.status === 'won' ? '本班交班完成。' + state.message : advisory || state.message;
    byId('save-ticket').hidden = state.status !== 'won';
    byId('replay-shift').hidden = state.status !== 'won';
    renderSchedule();
    renderLevers();
    NightBoard.draw(byId('diagram'), level, state, key => act(key));
  }
  byId('play').addEventListener('click', play);
  byId('step').addEventListener('click', step);
  byId('undo').addEventListener('click', undo);
  byId('restart').addEventListener('click', restart);
  byId('hint').addEventListener('click', hint);
  byId('manual').addEventListener('click', manual);
  byId('pocket-timetable').addEventListener('click', () => {
    const table = byId('schedule').querySelector('table').cloneNode(true);
    table.className = 'dialog-schedule';
    showDialog(level.title + ' · 时刻表', '<p>' + level.brief + '</p>' + table.outerHTML);
  });
  byId('shifts').addEventListener('click', chooseShift);
  byId('save-ticket').addEventListener('click', downloadTicket);
  byId('replay-shift').addEventListener('click', reviewThisShift);
  dialog.addEventListener('change', event => {
    if (event.target.id === 'ticket-file') loadTicket(event.target);
  });
  byId('close-dialog').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target === dialog) {
      const box = dialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX >= box.right || event.clientY < box.top || event.clientY >= box.bottom) dialog.close();
    }
    const choice = event.target.closest('[data-shift]');
    if (choice) select(Number(choice.dataset.shift));
    if (event.target.closest('#confirm-reset')) reset();
  });
  document.addEventListener('keydown', event => {
    if (dialog.open || event.altKey || event.ctrlKey || event.metaKey || event.repeat || event.defaultPrevented) return;
    if (event.target.closest('input,textarea,select,[contenteditable="true"]')) return;
    if (event.code === 'Space') {
      if (event.target.closest('button,[role="button"]')) return;
      event.preventDefault(); play();
    } else if (event.key === '.' || event.key === '。') { event.preventDefault(); step(); }
    else if (event.key.toLowerCase() === 'z') { event.preventDefault(); undo(); }
    else if (/^[123]$/.test(event.key)) { event.preventDefault(); act(switchKeys[Number(event.key) - 1]); }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && interval) { stop(); render(); }
  });
  window.addEventListener('storage', event => {
    if (event.key === storageKey + ':shift:' + level.id && stored('shift:' + level.id, log) !== log) {
      select(level.id, true);
    }
  });
  select(book.selected);
})();
