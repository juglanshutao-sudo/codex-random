/* Classic script so the game also runs when index.html is opened locally. */
(function () {
  'use strict';

  const { Rail, TrackBoard } = window;
  const levels = Rail.levels;
  const byId = id => document.getElementById(id);
  const pad = value => String(value).padStart(2, '0');
  const positionName = value => value === 1 ? '反位' : '正位';
  const storageKey = 'last-train-dispatch-v1';

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function readSave() {
    try {
      const value = JSON.parse(window.localStorage.getItem(storageKey));
      if (value && value.version === 1) return value;
    } catch (_) {
      // A browser can disable storage for local files or private windows.
    }
    return {};
  }

  const saved = readSave();
  const records = new Map();
  const completed = new Set();
  for (const level of levels) {
    const record = saved.records && saved.records[level.id];
    records.set(level.id, Array.isArray(record) ? record : []);
    if (Array.isArray(saved.completed) && saved.completed.includes(level.id)) completed.add(level.id);
  }

  let index = 0;
  let level;
  let round;
  let message = '';
  let tone = 'info';
  let soundEnabled = saved.soundEnabled === true;
  let audioContext;
  let returnFocus;
  let switchRows = [];
  let trainRows = [];

  const modal = byId('modal');
  const feedback = byId('feedback');
  const board = TrackBoard.mount(byId('track-board'), {
    onToggle: id => edit({ type: 'switch', id })
  });

  function save() {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify({
        version: 1,
        current: level.id,
        records: Object.fromEntries(records),
        completed: [...completed],
        soundEnabled
      }));
    } catch (_) {
      // Active play and undo still use the in-memory journal.
    }
  }

  function playCue(kind) {
    if (!soundEnabled) return;
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) return;
    try {
      audioContext = audioContext || new Context();
      if (audioContext.state === 'suspended') audioContext.resume().catch(() => {});
      const notes = {
        switch: [540], hold: [350], advance: [420, 510],
        undo: [390, 300], won: [480, 600, 720], lost: [290, 180]
      }[kind] || [440];
      notes.forEach((frequency, i) => {
        const start = audioContext.currentTime + i * 0.085;
        const oscillator = audioContext.createOscillator();
        const volume = audioContext.createGain();
        oscillator.type = 'sine';
        oscillator.frequency.value = frequency;
        volume.gain.setValueAtTime(0.0001, start);
        volume.gain.exponentialRampToValueAtTime(0.055, start + 0.009);
        volume.gain.exponentialRampToValueAtTime(0.0001, start + 0.11);
        oscillator.connect(volume);
        volume.connect(audioContext.destination);
        oscillator.start(start);
        oscillator.stop(start + 0.12);
      });
    } catch (_) {
      // Sound is optional on browsers without an active audio device.
    }
  }

  function freshRound() {
    return { state: Rail.initial(level), toggles: new Set(), holds: new Set() };
  }

  function flip(set, id) {
    if (!set.delete(id)) set.add(id);
  }

  // Replay the same commands for live input, undo, and restoring a saved run.
  function apply(command) {
    if (!command || typeof command !== 'object') return false;
    if (command.type === 'restart') {
      round = freshRound();
      return true;
    }
    if (round.state.status !== 'playing') return false;
    if (command.type === 'advance') {
      round.state = Rail.step(level, round.state, {
        toggles: [...round.toggles],
        holds: [...round.holds]
      });
      round.toggles.clear();
      round.holds.clear();
      return true;
    }
    if (command.type === 'switch' && level.switches.some(item => item.id === command.id)) {
      flip(round.toggles, command.id);
      return true;
    }
    if (command.type === 'hold') {
      const train = round.state.trains.find(item => item.id === command.id);
      if (train && Rail.canHold(level, train)) {
        flip(round.holds, command.id);
        return true;
      }
    }
    return false;
  }

  function restoreRound() {
    round = freshRound();
    const history = records.get(level.id);
    for (let i = 0; i < history.length; i++) {
      if (!apply(history[i])) {
        history.length = i;
        break;
      }
    }
  }

  function previewSettings() {
    const settings = { ...round.state.settings };
    for (const id of round.toggles) settings[id] = 1 - settings[id];
    return settings;
  }

  function buildRows() {
    const nodes = new Map(level.nodes.map(node => [node.id, node]));
    const switchList = byId('switch-list');
    switchList.replaceChildren();
    switchRows = level.switches.map(item => {
      const button = element('button', 'switch-row');
      button.type = 'button';
      const id = element('span', 'switch-id', item.id);
      const name = element('span', 'switch-name', item.name);
      const state = element('span', 'switch-state');
      button.append(id, name, state);
      button.addEventListener('click', () => edit({ type: 'switch', id: item.id }));
      switchList.append(button);
      const pivot = nodes.get(item.node);
      const branches = item.branches.map((id, i) =>
        TrackBoard.routeName(pivot, nodes.get(id), nodes.get(item.branches[1 - i])));
      return { item, button, state, branches };
    });

    const trainList = byId('train-list');
    trainList.replaceChildren();
    trainRows = level.trains.map(item => {
      const row = element('div', 'train-row');
      row.style.setProperty('--train-color', item.color);
      const code = element('span', 'train-code', item.code);
      const route = element('span', 'train-route');
      const name = element('span', 'train-name', item.name);
      const destination = nodes.get(item.destination);
      const label = destination.label || item.destination;
      const dest = element('span', 'train-destination', '→ ' + label);
      route.append(name, dest);
      const hold = element('button', 'hold-btn');
      hold.type = 'button';
      hold.addEventListener('click', () => edit({ type: 'hold', id: item.id }));
      row.append(code, route, hold);
      trainList.append(row);
      return { item, row, hold, label };
    });
  }

  function notice(text, kind = 'info') {
    message = text;
    tone = kind;
  }

  function render() {
    const state = round.state;
    const locked = state.status !== 'playing';
    const settings = previewSettings();
    const hadFocus = document.activeElement;
    byId('level-index').textContent = pad(index + 1) + ' / ' + pad(levels.length);
    byId('level-title').textContent = level.title;
    byId('level-brief').textContent = level.brief;
    byId('level-location').textContent = level.location;
    byId('clock-read').textContent = pad(state.tick);
    byId('clock-limit').textContent = '/ ' + pad(level.limit);
    byId('instrument').dataset.status = state.status;
    byId('signal-state').textContent = state.status === 'lost' ? '停运'
      : state.status === 'won' ? '到站' : state.tick ? '运行中' : '待发';

    for (const { item, button, state: label, branches } of switchRows) {
      const value = settings[item.id];
      const name = positionName(value);
      label.textContent = name + ' · ' + branches[value];
      button.disabled = locked;
      button.setAttribute('aria-pressed', String(value === 1));
      button.title = item.id + ' ' + item.name + '，' + name + '通往' + branches[value] + '。点击切换道岔。';
      button.setAttribute('aria-label', button.title);
      button.classList.toggle('is-diverging', value === 1);
      button.classList.toggle('is-pending', round.toggles.has(item.id));
    }
    for (const { item, row, hold, label } of trainRows) {
      const train = state.trains.find(current => current.id === item.id);
      const held = round.holds.has(item.id);
      const canHold = !locked && Rail.canHold(level, train);
      row.classList.toggle('is-held', held);
      row.classList.toggle('is-arrived', train.arrived);
      hold.classList.toggle('is-held', held);
      hold.disabled = !canHold;
      hold.setAttribute('aria-pressed', String(held));
      hold.textContent = train.arrived ? '已到站' : held ? '已扣停' : canHold ? '停一拍' : locked ? '停运' : '行驶中';
      const help = train.arrived ? '已抵达' + label : canHold
        ? held ? '取消本拍等待' : '在此等待一拍'
        : locked ? '本关调度已结束' : '仅可在车站或信号点等待';
      hold.title = help;
      hold.setAttribute('aria-label', item.code + ' ' + item.name + '，' + help);
    }

    board.render(level, state, { switches: settings, held: [...round.holds], locked });
    byId('advance').disabled = locked;
    byId('hint').disabled = locked;
    byId('undo').disabled = records.get(level.id).length === 0;
    byId('next-level').hidden = state.status !== 'won';
    byId('next-level-label').textContent = index === levels.length - 1 ? '返回首关' : '下一关';
    const sound = byId('sound-toggle');
    sound.setAttribute('aria-pressed', String(soundEnabled));
    sound.title = soundEnabled ? '关闭调度音效' : '开启调度音效';
    sound.setAttribute('aria-label', sound.title);

    let display = message;
    let style = tone;
    if (state.status === 'lost') {
      display = (state.reason || '本次调度中断。') + ' 撤销一步可以重新调度。';
      style = 'danger';
    } else if (state.status === 'won') {
      display = '全部列车已安全到站，用时 ' + state.tick + ' 拍。' +
        (completed.size === levels.length ? '六关调度全部完成！' : '本关调度完成。');
      style = 'success';
    }
    feedback.dataset.tone = style;
    feedback.hidden = !display;
    if (feedback.textContent !== display) feedback.textContent = display;

    if (!modal.open && hadFocus && hadFocus.disabled) {
      const target = state.status === 'won' ? 'next-level' : state.status === 'lost' ? 'undo' : 'advance';
      byId(target).focus();
    }
  }

  function activate(nextIndex) {
    index = nextIndex;
    level = levels[index];
    restoreRound();
    if (round.state.status === 'won') completed.add(level.id);
    notice('');
    buildRows();
    render();
    save();
  }

  function edit(command) {
    if (!apply(command)) return;
    records.get(level.id).push(command);
    const state = round.state;
    if (state.status === 'won') completed.add(level.id);
    notice('');
    if (command.type === 'advance' && state.status === 'playing') {
      notice((state.events || []).join(' '));
    } else if (command.type === 'restart') {
      notice('列车与道岔已回到初始位置。');
    }
    render();
    save();
    playCue(state.status === 'playing' ? command.type : state.status);
  }

  function undo() {
    const history = records.get(level.id);
    if (!history.length) return;
    const command = history.pop();
    restoreRound();
    const descriptions = {
      advance: '已撤销上一拍，可重新安排道岔和等待。',
      switch: '已撤销道岔调整。',
      hold: '已撤销等待调整。',
      restart: '已恢复重开前的调度。'
    };
    notice(descriptions[command.type]);
    render();
    save();
    playCue('undo');
  }

  function hint() {
    if (round.state.status !== 'playing') return;
    const path = Rail.solve(level, round.state);
    if (!path || !path.length) {
      notice('剩余节拍内已无法让全部列车到站。请撤销至上一拍，重新选择路线。', 'hint');
      render();
      return;
    }
    const action = path[0];
    const toggles = new Set(action.toggles);
    const holds = new Set(action.holds);
    const instructions = [];
    for (const item of level.switches) {
      if (toggles.has(item.id) === round.toggles.has(item.id)) continue;
      const value = round.state.settings[item.id];
      instructions.push('将 ' + item.id + ' 调到' + positionName(toggles.has(item.id) ? 1 - value : value));
    }
    for (const item of level.trains) {
      if (holds.has(item.id) === round.holds.has(item.id)) continue;
      instructions.push(holds.has(item.id) ? '让 ' + item.code + ' 等待' : '取消 ' + item.code + ' 的等待');
    }
    const advice = instructions.length ? instructions.join('，') + '，然后推进。' : '当前安排可直接推进。';
    notice('第 ' + (round.state.tick + 1) + ' 拍建议：' + advice, 'hint');
    render();
  }

  function closeModal() {
    if (modal.open) modal.close();
  }

  function openModal(title, contents) {
    returnFocus = document.activeElement;
    byId('modal-title').textContent = title;
    byId('modal-content').replaceChildren(contents);
    modal.showModal();
    const first = modal.querySelector('[data-initial-focus]') || byId('modal-close');
    first.focus();
  }

  function showLevels() {
    const list = element('div', 'level-list');
    levels.forEach((item, i) => {
      const active = i === index;
      const cleared = completed.has(item.id);
      const button = element('button', 'level-choice');
      button.type = 'button';
      button.classList.toggle('is-current', active);
      button.classList.toggle('is-complete', cleared);
      if (active) {
        button.setAttribute('aria-current', 'true');
        button.dataset.initialFocus = '';
      }
      const copy = element('span', 'level-copy');
      copy.append(element('span', 'level-name', item.title),
        element('span', 'level-meta', item.location + ' · ' + item.limit + ' 拍'));
      button.append(element('span', 'level-number', pad(i + 1)), copy,
        element('span', 'level-status', cleared ? '已完成' : active ? '当前' : '进入'));
      button.addEventListener('click', () => {
        closeModal();
        if (i !== index) activate(i);
      });
      list.append(button);
    });
    openModal('选择关卡', list);
  }

  function showHelp() {
    const list = element('ol', 'help-list');
    const rules = [
      ['看目的地', '每列车都有自己的颜色和车次。查看列车指令，将每列车送到对应终点。'],
      ['调道岔', '点线路图上的道岔或道岔按钮切换正位、反位。从干线进入道岔的列车驶向亮起的分支。从分支返回的列车会自动汇入干线。'],
      ['排先后', '在车站或信号点可以让列车等待一拍。等待只对即将推进的这一拍生效。'],
      ['推进一拍', '所有未等待的列车同时前进一段。避免同点相撞、迎面相遇和驶错终点，在时限内送达全部列车。']
    ];
    for (const [title, description] of rules) {
      const item = element('li', 'help-step');
      item.append(element('strong', 'help-title', title), element('p', 'help-description', description));
      list.append(item);
    }
    const fragment = document.createDocumentFragment();
    fragment.append(list, element('p', 'help-shortcuts', '空格推进一拍，Z 或 Ctrl+Z 撤销最近操作。'));
    openModal('调度手册', fragment);
  }

  function restart() {
    if (!records.get(level.id).length) {
      notice('当前已是本关的初始位置。');
      render();
      return;
    }
    const content = element('div', 'restart-confirm');
    const text = element('p', 'dialog-copy', '列车、道岔和节拍都将回到起点。你可以撤销这次重开。');
    const actions = element('div', 'dialog-actions');
    const cancel = element('button', 'dialog-action', '继续当前调度');
    const confirm = element('button', 'dialog-action primary', '重新开始');
    cancel.type = confirm.type = 'button';
    cancel.dataset.initialFocus = '';
    cancel.addEventListener('click', closeModal);
    confirm.addEventListener('click', () => {
      closeModal();
      edit({ type: 'restart' });
    });
    actions.append(cancel, confirm);
    content.append(text, actions);
    openModal('重新开始本关？', content);
  }

  byId('level-open').addEventListener('click', showLevels);
  byId('help-open').addEventListener('click', showHelp);
  byId('modal-close').addEventListener('click', closeModal);
  modal.addEventListener('close', () => {
    if (!modal.open && returnFocus && returnFocus.isConnected && !returnFocus.disabled) returnFocus.focus();
  });
  modal.addEventListener('click', event => {
    if (event.target !== modal) return;
    const rect = modal.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) closeModal();
  });
  byId('sound-toggle').addEventListener('click', () => {
    soundEnabled = !soundEnabled;
    save();
    render();
    playCue('switch');
  });
  byId('advance').addEventListener('click', () => edit({ type: 'advance' }));
  byId('undo').addEventListener('click', undo);
  byId('restart').addEventListener('click', restart);
  byId('hint').addEventListener('click', hint);
  byId('next-level').addEventListener('click', () => {
    activate((index + 1) % levels.length);
    byId(round.state.status === 'playing' ? 'advance' : 'level-open').focus();
  });

  const compactLayout = window.matchMedia('(max-width: 760px)');
  const brief = byId('level-brief').closest('.brief');
  const desk = document.querySelector('.desk');
  function placeBrief() {
    (compactLayout.matches ? byId('mobile-brief') : desk).append(brief);
  }
  compactLayout.addEventListener('change', placeBrief);
  placeBrief();

  // After a mouse/touch adjustment, Space still sends the trains. When a player
  // tabs to a control, Space retains its normal accessible button activation.
  let pointerNavigation = false;
  document.addEventListener('pointerdown', () => { pointerNavigation = true; }, true);
  document.addEventListener('keydown', event => {
    if (event.key === 'Tab' || event.key === 'Enter') pointerNavigation = false;
    if (event.defaultPrevented || modal.open || event.altKey || event.shiftKey) return;
    const target = event.target;
    if (!(target instanceof Element) || target.isContentEditable || target.closest('input, select, textarea')) return;
    if (event.key.toLowerCase() === 'z') {
      if (!records.get(level.id).length) return;
      event.preventDefault();
      if (!event.repeat) undo();
    } else if (event.code === 'Space' && !event.ctrlKey && !event.metaKey &&
        (pointerNavigation || !target.closest('button, a, [role="button"]')) && round.state.status === 'playing') {
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat) edit({ type: 'advance' });
    }
  }, true);

  const resume = levels.findIndex(item => item.id === saved.current);
  activate(resume < 0 ? 0 : resume);
})();
