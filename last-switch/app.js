(function () {
  'use strict';

  function initialize() {
    const engine = window.RailEngine;
    const shifts = engine.shifts.slice();
    const byId = id => document.getElementById(id);
    const manual = byId('manual');
    const picker = byId('shifts');
    const receipt = byId('receipt');
    const review = byId('review');
    const confirmReset = byId('confirm-reset');
    const dialogs = [manual, picker, receipt, review, confirmReset];
    const primary = byId('primary');
    const restart = byId('restart-button');
    const sound = byId('sound-button');
    const clock = byId('clock');
    const delivered = byId('delivered');
    const advice = byId('instruction');
    const calloutKind = byId('callout-kind');
    const calloutTrain = byId('callout-train');
    const calloutRoute = byId('callout-route');
    const timeline = byId('review-time');
    const live = byId('live');
    const board = window.RailBoard.mount(byId('board'), throwSwitch);
    const stations = { A: '灯塔', B: '北港', C: '鱼市', D: '船厂' };
    const levers = { s1: '①', s2: '②', s3: '③' };
    const routes = { s1: ['北线', '南线'], s2: ['灯塔', '北港'], s3: ['鱼市', '船厂'] };
    const originName = from => from === 'dock' ? '南栈' : '西口';
    const labels = { queued: '候发', moving: '在途', arrived: '抵达', missed: '错站' };
    const phases = { ready: '待发车', running: '调度中', paused: '已暂停', done: '已收班' };
    const actions = { ready: '开始值班', running: '暂停调度', paused: '继续调度', done: '查看回执' };
    const levels = ['入门', '进阶', '挑战', '每日'];
    const digits = n => String(n).padStart(2, '0');
    const records = new Map();
    const focusBefore = new Map();
    let shift;
    let state;
    let rows;
    let focusRow = null;
    let activeGuide = null;
    let switchLog = [];
    let reviewBoard = null;
    let reviewCursor = null;
    let firstMistake = null;
    let phase;
    let speed = 1;
    let frame = 0;
    let lastTick = 0;
    let resumeAfterDialog = false;
    let pendingShift = null;
    let audio = null;
    let soundEnabled = false;

    function clockTime(seconds) {
      const total = (shift.startMinute * 60 + Math.floor(seconds)) % 86400;
      return [Math.floor(total / 3600), Math.floor(total / 60) % 60, total % 60].map(digits).join(':');
    }

    function recordKey(service) {
      return 'last-switch.best.' + (service.id === 'daily' ? 'daily.' + service.code : service.id);
    }

    function best(service) {
      const key = recordKey(service);
      let value = records.get(key) ?? null;
      try {
        const stored = window.localStorage.getItem(key);
        if (stored !== null && /^\d+$/.test(stored) && Number(stored) <= service.trains.length) {
          value = Math.max(value ?? 0, Number(stored));
          records.set(key, value);
        }
      } catch { /* Keep this session's records when storage is unavailable. */ }
      return value;
    }

    function saveBest(score) {
      if (score <= (best(shift) ?? -1)) return;
      const key = recordKey(shift);
      records.set(key, score);
      try { window.localStorage.setItem(key, String(score)); } catch { /* Session record is still available. */ }
    }

    function bestText(service) {
      const score = best(service);
      return score === null ? '暂无记录' : score + ' / ' + service.trains.length;
    }

    function make(tag, className, text) {
      const element = document.createElement(tag);
      if (className) element.className = className;
      if (text !== undefined) element.textContent = text;
      return element;
    }

    function setText(element, value) {
      if (element.textContent !== value) element.textContent = value;
    }

    function setPhase(value) {
      phase = value;
      document.body.dataset.phase = value;
      byId('phase').textContent = phases[value];
      byId('primary-label').textContent = actions[value];
      restart.disabled = value === 'ready' || value === 'done';
    }

    function buildRows() {
      const body = byId('timetable');
      const fragment = document.createDocumentFragment();
      rows = state.trains.map(train => {
        const row = make('tr');
        const number = make('td');
        const target = make('td');
        const status = make('span', 'train-status');
        number.append(make('strong', 'train-id', train.id), make('small', 'train-time', originName(train.from) + ' ' + clockTime(train.at)));
        target.append(make('span', 'dest dest-' + train.to, train.to), make('span', 'dest-name', stations[train.to]));
        const statusCell = make('td');
        statusCell.append(status);
        row.append(number, target, statusCell);
        fragment.append(row);
        return { row, status };
      });
      body.replaceChildren(fragment);
    }

    function chime(success) {
      if (!soundEnabled || !audio || audio.state !== 'running') return;
      const start = audio.currentTime;
      const notes = success ? [523.25, 783.99] : [349.23, 261.63];
      notes.forEach((pitch, index) => {
        const tone = audio.createOscillator();
        const gain = audio.createGain();
        const at = start + index * 0.11;
        tone.type = 'sine';
        tone.frequency.value = pitch;
        gain.gain.setValueAtTime(0, at);
        gain.gain.linearRampToValueAtTime(0.10, at + 0.012);
        gain.gain.exponentialRampToValueAtTime(0.001, at + 0.17);
        tone.connect(gain);
        gain.connect(audio.destination);
        tone.onended = () => { tone.disconnect(); gain.disconnect(); };
        tone.start(at);
        tone.stop(at + 0.18);
      });
    }

    function updateSoundButton() {
      sound.setAttribute('aria-pressed', String(soundEnabled));
      const label = soundEnabled ? '关闭提示音' : '打开提示音';
      sound.setAttribute('aria-label', label);
      sound.title = label;
    }

    function toggleSound() {
      soundEnabled = !soundEnabled;
      if (soundEnabled) {
        try {
          const Audio = window.AudioContext || window.webkitAudioContext;
          if (!audio) audio = new Audio();
          if (audio.state === 'suspended') audio.resume().catch(() => {
            soundEnabled = false;
            updateSoundButton();
          });
        } catch {
          soundEnabled = false;
          live.textContent = '当前浏览器无法播放提示音。';
        }
      }
      updateSoundButton();
    }

    function update() {
      board.update(state, shift);
      setText(clock, clockTime(state.time));
      const next = state.trains.find(train => train.status === 'queued');
      let correct = 0;
      let moving = null;
      let approaching = null;
      let nextCrossing = Infinity;
      const events = [];
      for (const [index, train] of state.trains.entries()) {
        const { row, status } = rows[index];
        if (train.status === 'arrived') correct++;
        if (train.status === 'moving') {
          moving = moving || train;
          if (train.edgeTo in state.switches) {
            const crossing = train.edgeStart + engine.duration(train.edgeFrom, train.edgeTo);
            if (crossing < nextCrossing) {
              approaching = train;
              nextCrossing = crossing;
            }
          }
        }
        if (row.dataset.status !== train.status) {
          if (train.status === 'arrived' || train.status === 'missed') {
            events.push(train.id + (train.status === 'arrived' ? ' 已抵达' : ' 错站，驶入') + stations[train.actual] + '。');
            chime(train.status === 'arrived');
          } else if (train.status === 'moving') {
            events.push(train.id + ' 已发车，开往' + stations[train.to] + '。');
          }
          row.dataset.status = train.status;
          status.textContent = labels[train.status];
          status.title = train.status === 'missed' ? '实际抵达' + stations[train.actual] : '';
        }
      }
      if (events.length) live.textContent = events.join('');
      setText(delivered, digits(correct));
      const focus = approaching || next || moving;
      const nextRow = focus ? rows[state.trains.indexOf(focus)].row : null;
      if (focusRow !== nextRow) {
        if (focusRow) focusRow.classList.remove('is-focus');
        if (nextRow) nextRow.classList.add('is-focus');
        focusRow = nextRow;
      }
      let kind = '收班';
      if (phase === 'ready') kind = '首班';
      else if (focus) kind = approaching ? '在途' : next ? '候发' : '进站';
      setText(calloutKind, kind);
      setText(calloutTrain, focus ? focus.id : '全部进站');
      let route = focus ? originName(focus.from) + ' → ' + focus.to + ' ' + stations[focus.to] : '正确到站 ' + correct + ' / ' + state.trains.length;
      let message = '点击图上 ① ② ③ 道岔，将列车送到指定终点。';
      let guide = null;
      if (phase === 'ready' && shift.id === 'first-light') {
        if (state.switches.s1 === 1) {
          guide = 's1';
          route = '去 B 北港 · 点①接北线';
          message = '先点 ① 号道岔切回北线，列车才能前往北港。';
        } else if (state.switches.s2 === 0) {
          guide = 's2';
          route = '去 B 北港 · 点②接通';
          message = '先点 ② 号道岔接通北港，再开始值班。';
        } else {
          route = 'B 北港 · 已接通';
          message = '北港线路已接通，可以开始值班。';
        }
      }
      if (guide !== activeGuide) {
        board.highlightSwitch(guide, 'guide');
        activeGuide = guide;
      }
      if (phase === 'paused') message = '已暂停。可以先调整道岔，再继续调度。';
      if (phase === 'running') {
        if (approaching) {
          message = approaching.id + ' 开往 ' + approaching.to + ' ' + stations[approaching.to] + '，下一处是 ' + levers[approaching.edgeTo] + ' 号道岔。';
        } else if (next) message = next.id + ' 将于 ' + clockTime(next.at) + ' 发车。';
        else if (moving) message = moving.id + ' 已通过最后一组道岔，正在进站。';
      }
      if (phase === 'done') message = '本班列车已全部进站，值班回执已就绪。';
      setText(calloutRoute, route);
      setText(advice, message);
    }

    function reset(service) {
      cancelAnimationFrame(frame);
      resumeAfterDialog = false;
      pendingShift = null;
      switchLog = [];
      reviewCursor = null;
      firstMistake = null;
      focusRow = null;
      shift = service;
      state = engine.create(shift);
      const index = shifts.findIndex(item => item.id === shift.id);
      byId('shift-code').textContent = digits(index + 1) + ' / ' + digits(shifts.length);
      byId('shift-name').textContent = shift.name;
      byId('total').textContent = '/ ' + digits(state.trains.length);
      byId('best').textContent = bestText(shift);
      setPhase('ready');
      buildRows();
      update();
    }

    function showReceipt() {
      const misses = state.trains.filter(train => train.status === 'missed');
      const score = state.trains.length - misses.length;
      byId('receipt-score').textContent = score + ' / ' + state.trains.length;
      const details = misses.map(train => train.id + ' 应到' + stations[train.to] + '，实际抵达' + stations[train.actual] + '。');
      const summary = misses.length ? '本班有 ' + misses.length + ' 趟列车错站。' : '本班所有列车均已抵达指定终点。';
      const list = byId('receipt-detail');
      byId('receipt-text').textContent = list ? summary : summary + details.join('');
      if (list) {
        const tag = ['UL', 'OL'].includes(list.tagName) ? 'li' : 'div';
        list.replaceChildren(...details.map(text => make(tag, 'missed-trip', text)));
      }
      openDialog(receipt);
    }

    function findFirstMistake() {
      let first = null;
      for (const train of state.trains) {
        if (train.status !== 'missed') continue;
        const expected = train.to === 'A' || train.to === 'B' ? 's2' : 's3';
        const wrongBranch = train.from === 'west' && train.edgeFrom !== expected;
        const lever = wrongBranch ? 's1' : train.edgeFrom;
        const time = wrongBranch ? train.at + engine.duration('west', 's1') : train.edgeStart;
        if (!first || time < first.time) first = { time, lever, train };
      }
      return first;
    }

    function seekReview(time) {
      const snapshot = engine.create(shift);
      let lastEvent = null;
      reviewCursor = Math.max(0, Math.min(state.time, time));
      for (const event of switchLog) {
        if (event.time > reviewCursor) break;
        // Crossings at this time take their route before the lever is thrown.
        engine.step(snapshot, event.time - snapshot.time);
        engine.toggle(snapshot, event.id);
        lastEvent = event;
      }
      engine.step(snapshot, reviewCursor - snapshot.time);
      reviewBoard.update(snapshot, shift);
      timeline.value = String(reviewCursor);
      const clockLabel = clockTime(reviewCursor);
      byId('review-clock').textContent = clockLabel;
      timeline.setAttribute('aria-valuetext', clockLabel);
      let description = lastEvent ? clockTime(lastEvent.time) + '，' + levers[lastEvent.id] + ' 号道岔切向' + routes[lastEvent.id][snapshot.switches[lastEvent.id]] + '。' : '开班 · 初始线路';
      const mistake = firstMistake && firstMistake.time === reviewCursor ? firstMistake : null;
      reviewBoard.highlightSwitch(mistake ? mistake.lever : null, 'mistake');
      if (mistake) {
        const context = lastEvent ? '最近一次扳岔在 ' + description : '当时仍是开班时的线路。';
        description = '首次错向 · ' + mistake.train.id + ' 在 ' + levers[mistake.lever] + ' 号道岔偏离了前往' + stations[mistake.train.to] + '的线路。' + context;
      }
      byId('review-event').textContent = description;
      byId('review-earlier').disabled = reviewCursor <= 0;
      byId('review-later').disabled = reviewCursor >= state.time;
    }

    function openReview() {
      if (phase !== 'done') return;
      if (!reviewBoard) reviewBoard = window.RailBoard.mount(byId('review-board'), null);
      if (reviewCursor === null) firstMistake = findFirstMistake();
      timeline.min = '0';
      timeline.max = String(state.time);
      timeline.step = '0.1';
      openDialog(review);
      seekReview(reviewCursor ?? firstMistake?.time ?? 0);
    }

    function previousReviewEvent() {
      for (let i = switchLog.length - 1; i >= 0; i--) {
        if (switchLog[i].time < reviewCursor) return seekReview(switchLog[i].time);
      }
      seekReview(0);
    }

    function nextReviewEvent() {
      const nextEvent = switchLog.find(event => event.time > reviewCursor);
      seekReview(nextEvent ? nextEvent.time : state.time);
    }

    function advance(now) {
      if (phase !== 'running') return;
      if (now > lastTick) {
        engine.step(state, (now - lastTick) * speed / 1000);
        lastTick = now;
      }
      if (state.done) {
        cancelAnimationFrame(frame);
        setPhase('done');
        const score = state.trains.filter(train => train.status === 'arrived').length;
        saveBest(score);
        byId('best').textContent = bestText(shift);
        update();
        showReceipt();
      } else update();
    }

    function tick(now) {
      advance(now);
      if (phase === 'running') frame = requestAnimationFrame(tick);
    }

    function run() {
      if (phase !== 'ready' && phase !== 'paused') return;
      setPhase('running');
      lastTick = performance.now();
      engine.step(state, 0);
      update();
      frame = requestAnimationFrame(tick);
    }

    function pause() {
      advance(performance.now());
      if (phase !== 'running') return;
      cancelAnimationFrame(frame);
      setPhase('paused');
      update();
    }

    function primaryAction() {
      if (phase === 'running') pause();
      else if (phase === 'done') showReceipt();
      else run();
    }

    function throwSwitch(id) {
      if (dialogs.some(dialog => dialog.open) || phase === 'done') return;
      advance(performance.now());
      if (phase === 'done' || !engine.toggle(state, id)) return;
      switchLog.push({ time: state.time, id });
      update();
      live.textContent = id.slice(1) + ' 号道岔已切向' + routes[id][state.switches[id]] + '。';
    }

    function openDialog(dialog) {
      if (dialog.open) return;
      if (phase === 'running') {
        pause();
        if (phase === 'done') return;
        resumeAfterDialog = true;
      }
      focusBefore.set(dialog, document.activeElement);
      dialog.showModal();
    }

    function dismissAndReset(service) {
      reset(service);
      for (const dialog of dialogs.slice().reverse()) {
        focusBefore.delete(dialog);
        if (dialog.open) dialog.close();
      }
      primary.focus();
      live.textContent = shift.name + ' 已就绪。';
    }

    function requestReset(service) {
      if (phase === 'ready' || phase === 'done') {
        dismissAndReset(service);
        return;
      }
      pendingShift = service;
      openDialog(confirmReset);
    }

    function openPicker() {
      const daily = shifts.findIndex(service => service.id === 'daily');
      if (daily >= 0 && engine.dailyShift) shifts[daily] = engine.dailyShift();
      const buttons = shifts.map((service, index) => {
        const button = make('button', 'shift-option');
        button.type = 'button';
        const current = service.id === shift.id && service.code === shift.code;
        if (current) {
          button.classList.add('is-current');
          button.setAttribute('aria-current', 'true');
        }
        const copy = make('span', 'shift-option-copy');
        copy.append(make('strong', '', service.name), make('small', '', levels[index] + ' · ' + service.trains.length + ' 趟' + (service.id === 'daily' ? ' · ' + service.code : '')));
        const record = bestText(service);
        button.append(make('span', 'shift-option-code', digits(index + 1)), copy, make('span', 'shift-option-best', record === '暂无记录' ? record : '最佳 ' + record));
        button.addEventListener('click', () => {
          if (current) picker.close();
          else requestReset(service);
        });
        return button;
      });
      byId('shift-options').replaceChildren(...buttons);
      openDialog(picker);
    }

    for (const dialog of dialogs) {
      dialog.addEventListener('close', () => {
        if (dialog.open) return;
        if (dialog === confirmReset) pendingShift = null;
        const focus = focusBefore.get(dialog);
        focusBefore.delete(dialog);
        const active = dialogs.filter(item => item.open).pop();
        if (focus && focus.isConnected && (!active || active.contains(focus))) focus.focus();
        if (!active && resumeAfterDialog) {
          resumeAfterDialog = false;
          if (!document.hidden) run();
        }
      });
    }

    document.querySelectorAll('button[data-close]').forEach(button => {
      button.addEventListener('click', () => button.closest('dialog').close());
    });
    primary.addEventListener('click', primaryAction);
    restart.addEventListener('click', () => requestReset(shift));
    sound.addEventListener('click', toggleSound);
    byId('help-button').addEventListener('click', () => openDialog(manual));
    byId('shift-button').addEventListener('click', openPicker);
    byId('confirm-yes').addEventListener('click', () => {
      if (pendingShift) dismissAndReset(pendingShift);
    });
    byId('replay').addEventListener('click', () => dismissAndReset(shift));
    byId('review-button').addEventListener('click', openReview);
    byId('review-earlier').addEventListener('click', previousReviewEvent);
    byId('review-later').addEventListener('click', nextReviewEvent);
    timeline.addEventListener('input', () => seekReview(timeline.valueAsNumber));
    byId('next-shift').addEventListener('click', () => {
      const index = shifts.findIndex(service => service.id === shift.id);
      const next = shifts[(index + 1) % shifts.length];
      dismissAndReset(next.id === 'daily' && engine.dailyShift ? engine.dailyShift() : next);
    });
    const speedButton = byId('speed');
    speedButton.addEventListener('click', () => {
      advance(performance.now());
      speed = speed === 1 ? 2 : 1;
      speedButton.textContent = speed + '×';
      speedButton.setAttribute('aria-label', '当前速度 ' + speed + ' 倍，点击切换');
    });

    document.addEventListener('keydown', event => {
      const target = event.target;
      if (event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey || dialogs.some(dialog => dialog.open)) return;
      if (target instanceof Element && (target.closest('input, textarea, select') || target.isContentEditable)) return;
      if (event.repeat) return;
      if (event.key === '?') {
        event.preventDefault();
        openDialog(manual);
      } else if (['1', '2', '3'].includes(event.key)) {
        event.preventDefault();
        throwSwitch('s' + event.key);
      } else if (event.code === 'Space' || event.key === ' ') {
        if (target instanceof Element && target.closest('button, a[href], [role="button"], summary')) return;
        event.preventDefault();
        primaryAction();
      }
    });

    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) return;
      resumeAfterDialog = false;
      if (phase === 'running') pause();
    });
    updateSoundButton();
    speedButton.textContent = '1×';
    speedButton.setAttribute('aria-label', '当前速度 1 倍，点击切换');
    reset(shifts[0]);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, { once: true });
  else initialize();
})();
