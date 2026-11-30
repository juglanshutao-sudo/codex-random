(function () {
  "use strict";

  const engine = window.YardEngine;
  const board = window.YardBoard;
  const campaigns = engine.getCampaigns();
  const trackNames = ["发车线", "北侧线", "南侧线"];
  const readyText = "点左起第几节，就牵引前几节（最多 3 节），再点目标股道。";
  const ids = [
    "board", "stationName", "shiftCode", "moves", "par", "best", "goalCars",
    "goalCount", "status", "undoBtn", "resetBtn", "hintBtn", "dailyBtn",
    "campaignBtn", "helpBtn", "soundBtn", "nextBtn", "dialog", "dialogTitle",
    "dialogBody", "dialogClose", "ticketStamp",
  ];
  const ui = Object.fromEntries(ids.map(id => [id, document.getElementById(id)]));
  const storePrefix = "night-yard.v1.";
  const memory = new Map();
  const twoDigits = number => String(number).padStart(2, "0");
  let mode;
  let puzzle;
  let session;
  let selection = null;
  let hint = null;
  let soundOn = read("sound") === true;
  let audioContext = null;

  function read(key) {
    if (memory.has(key)) return memory.get(key);
    try {
      const raw = window.localStorage.getItem(storePrefix + key);
      if (raw !== null) return JSON.parse(raw);
    } catch { /* The current session also works with browser storage disabled. */ }
    return undefined;
  }

  function write(key, value) {
    try {
      window.localStorage.setItem(storePrefix + key, JSON.stringify(value));
      memory.delete(key);
    } catch {
      memory.set(key, value);
    }
  }

  function today() {
    const date = new Date();
    return [date.getFullYear(), twoDigits(date.getMonth() + 1), twoDigits(date.getDate())].join("-");
  }

  function bestFor(level) {
    const value = read("best." + level.id);
    return Number.isSafeInteger(value) && value >= level.par ? value : null;
  }

  // Replaying legal moves reconstructs undo history and rejects damaged saves.
  function restore(level) {
    const states = [level.tracks];
    const moves = [];
    const stored = read("moves." + level.id);
    if (Array.isArray(stored)) {
      for (const move of stored) {
        const previous = states[states.length - 1];
        if (engine.isSolved(previous, level.goal)) break;
        const next = engine.applyMove(previous, level.capacities, move);
        if (!next) break;
        moves.push({ from: move.from, to: move.to, count: move.count });
        states.push(next);
      }
    }
    return { states, moves };
  }

  function tracks() {
    return session.states[session.states.length - 1];
  }

  function solved() {
    return engine.isSolved(tracks(), puzzle.goal);
  }

  function saveMoves() {
    write("moves." + puzzle.id, session.moves);
  }

  function recordCompletion() {
    const best = bestFor(puzzle);
    if (best === null || session.moves.length < best) {
      write("best." + puzzle.id, session.moves.length);
    }
  }

  function report(kind, message) {
    ui.status.dataset.kind = kind;
    ui.status.textContent = message;
  }

  function completionText() {
    const count = session.moves.length;
    return count === puzzle.par
      ? "发车许可已签发！" + count + " 步完成，已达最优。"
      : "发车许可已签发！本班共用 " + count + " 步。";
  }

  function render(lastMove = null) {
    const yard = tracks();
    const finished = solved();
    const boardHadFocus = ui.board.contains(document.activeElement);
    const nextHadFocus = document.activeElement === ui.nextBtn;
    const index = campaigns.findIndex(level => level.id === puzzle.id);
    const best = bestFor(puzzle);
    ui.stationName.textContent = puzzle.name;
    ui.shiftCode.textContent = mode === "daily" ? puzzle.id.slice(-5).replace("-", ".") + " 每日" : twoDigits(index + 1) + " / " + twoDigits(campaigns.length);
    ui.moves.textContent = twoDigits(session.moves.length);
    ui.par.textContent = twoDigits(puzzle.par);
    ui.best.textContent = best === null ? "—" : twoDigits(best);
    ui.ticketStamp.hidden = !finished;
    ui.undoBtn.disabled = session.moves.length === 0;
    ui.hintBtn.disabled = finished;
    ui.campaignBtn.setAttribute("aria-pressed", String(mode === "campaign"));
    ui.dailyBtn.setAttribute("aria-pressed", String(mode === "daily"));
    ui.nextBtn.hidden = !finished;
    ui.nextBtn.textContent = mode === "campaign" && index < campaigns.length - 1 ? "下一班" : "选择班次";

    let matched = 0;
    while (matched < puzzle.goal.length && puzzle.goal[matched] === yard[0][matched]) matched++;
    ui.goalCount.textContent = matched + " / " + puzzle.goal.length;
    ui.goalCars.replaceChildren(...puzzle.goal.map((id, index) => {
      const badge = document.createElement("span");
      badge.className = "goal-car" + (index < matched ? " is-matched" : "");
      badge.style.setProperty("--car", board.carSwatch(id));
      badge.textContent = twoDigits(id);
      badge.setAttribute("aria-label", twoDigits(id) + " 号车" + (index < matched ? "，已就位" : ""));
      return badge;
    }));
    board.render(ui.board, { tracks: yard, capacities: puzzle.capacities, selection, hint, solved: finished, lastMove, onCar, onTrack });
    if (finished && boardHadFocus) ui.nextBtn.focus({ preventScroll: true });
    if (!finished && nextHadFocus) ui.hintBtn.focus({ preventScroll: true });
  }

  function start(level, nextMode) {
    puzzle = level;
    mode = nextMode;
    session = restore(level);
    selection = null;
    hint = null;
    write("active", { mode, id: level.id });
    if (solved()) {
      recordCompletion();
      report("solved", completionText());
    } else {
      report("ready", readyText);
    }
    render();
  }

  function clearSelection() {
    selection = null;
    hint = null;
    report("ready", readyText);
    render();
  }

  function select(from, count) {
    if (count > 3) {
      report("error", "一次最多牵引左端 3 节，请点选更靠左的车厢。");
      return;
    }
    if (selection && selection.from === from && selection.count === count) {
      clearSelection();
      return;
    }
    selection = { from, count };
    if (hint && (hint.from !== from || hint.count !== count)) hint = null;
    const instruction = hint ? "请点" + trackNames[hint.to] + "。" : "请点目标股道。";
    report("selection", "已选" + trackNames[from] + "左端 " + count + " 节，" + instruction);
    render();
  }

  function moveTo(to) {
    const move = { from: selection.from, count: selection.count, to };
    const next = engine.applyMove(tracks(), puzzle.capacities, move);
    if (!next) {
      const space = puzzle.capacities[to] - tracks()[to].length;
      report("error", trackNames[to] + "剩余 " + space + " 个车位，容不下这 " + move.count + " 节车厢。");
      return;
    }
    session.moves.push(move);
    session.states.push(next);
    selection = null;
    hint = null;
    saveMoves();
    couplingSound();
    if (solved()) {
      recordCompletion();
      report("solved", completionText());
    } else {
      report("moved", trackNames[move.from] + " → " + trackNames[to] + "，已移送 " + move.count + " 节。");
    }
    render(move);
  }

  function onCar(trackIndex, carIndex) {
    if (solved()) return;
    if (selection && selection.from !== trackIndex) moveTo(trackIndex);
    else select(trackIndex, carIndex + 1);
  }

  function onTrack(trackIndex) {
    if (solved()) return;
    if (selection) {
      if (selection.from === trackIndex) clearSelection();
      else moveTo(trackIndex);
    } else if (tracks()[trackIndex].length) {
      select(trackIndex, 1);
    } else {
      report("ready", "这条股道为空，请先在其他股道点选车厢。");
    }
  }

  function undo() {
    if (!session.moves.length) return;
    session.moves.pop();
    session.states.pop();
    selection = null;
    hint = null;
    saveMoves();
    report("ready", "已撤销上一步。" + readyText);
    render();
  }

  function showHint() {
    if (solved()) return;
    selection = null;
    const route = engine.solve(tracks(), puzzle.capacities, puzzle.goal);
    hint = route && route.length ? route[0] : null;
    if (hint) {
      report("hint", "点选" + trackNames[hint.from] + "左起第 " + hint.count + " 节，再点" + trackNames[hint.to] + "。");
    } else {
      report("error", "当前编组无法到达目标，请撤销一步或重开本班。");
    }
    render();
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
  }

  function dialogButton(label, action, primary = false) {
    const button = element("button", "dialog-action" + (primary ? " is-primary" : ""), label);
    button.type = "button";
    button.addEventListener("click", action);
    return button;
  }

  function showDialog(title, children, initialFocus) {
    ui.dialogTitle.textContent = title;
    ui.dialogBody.replaceChildren(...children);
    ui.dialog.showModal();
    (initialFocus || ui.dialogClose).focus();
  }

  function showLevels() {
    const list = element("div", "shift-list", "");
    let current = null;
    campaigns.forEach((level, index) => {
      const active = mode === "campaign" && puzzle.id === level.id;
      const best = bestFor(level);
      const progress = active ? session : restore(level);
      const count = progress.moves.length;
      const button = element("button", "shift-option" + (active ? " is-current" : ""), "");
      button.type = "button";
      let status = count ? "进行中 · " + count + " 步" : "待调度";
      if (engine.isSolved(progress.states[progress.states.length - 1], level.goal)) status = "已完成";
      if (best !== null) status += " · 最佳 " + best + " 步";
      if (active) {
        current = button;
        button.setAttribute("aria-current", "true");
        status = "当前 · " + status;
      }
      button.append(element("span", "shift-no", twoDigits(index + 1)), element("span", "shift-name", level.name), element("span", "shift-meta", status));
      button.addEventListener("click", () => {
        ui.dialog.close();
        if (!active) start(level, "campaign");
      });
      list.append(button);
    });
    showDialog("班次表", [list], current || list.firstElementChild);
  }

  function showHelp() {
    const rules = element("ol", "rule-list", "");
    for (const line of [
      "每条股道的左端通往道岔。点击左起第几节，就能选中从左端到它的整组车厢，一次最多 3 节。",
      "点击另一条股道的名称或车厢，将选中的车厢移到该股道左端。车厢顺序保持不变，目标股道需要留出足够车位。",
      "把编组运单上的车厢按顺序排在发车线左端即可发车。每次移送计 1 步。",
      "再次点选同一节车厢或按 Esc 可取消选择。按 Z 撤销一步，「提示」会标出最短路线的下一步。",
    ]) rules.append(element("li", "", line));
    const actions = element("div", "dialog-actions", "");
    const close = dialogButton("返回调度台", () => ui.dialog.close(), true);
    actions.append(close);
    showDialog("调车手册", [rules, actions], close);
  }

  function reset() {
    session = { moves: [], states: [puzzle.tracks] };
    saveMoves();
    clearSelection();
  }

  function requestReset() {
    if (!session.moves.length) {
      reset();
      return;
    }
    const copy = element("p", "dialog-copy", "车厢将回到本班的初始位置，本次步数归零。个人最佳纪录会保留。");
    const actions = element("div", "dialog-actions", "");
    const cancel = dialogButton("继续调度", () => ui.dialog.close());
    actions.append(cancel, dialogButton("重开本班", () => {
      ui.dialog.close();
      reset();
    }, true));
    showDialog("重开本班？", [copy, actions], cancel);
  }

  function couplingSound() {
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!soundOn || !Audio) return;
    try {
      audioContext = audioContext || new Audio();
      if (audioContext.state === "suspended") audioContext.resume().catch(() => {});
      const now = audioContext.currentTime;
      // Two brief strikes model the contact and latch of the coupling.
      for (const [delay, frequency] of [[0, 165], [0.041, 320]]) {
        const hit = audioContext.createOscillator();
        const level = audioContext.createGain();
        const time = now + delay;
        hit.type = "triangle";
        hit.frequency.setValueAtTime(frequency * 2, time);
        hit.frequency.exponentialRampToValueAtTime(frequency, time + 0.035);
        level.gain.setValueAtTime(0.0001, time);
        level.gain.exponentialRampToValueAtTime(0.12, time + 0.003);
        level.gain.exponentialRampToValueAtTime(0.0001, time + 0.12);
        hit.connect(level);
        level.connect(audioContext.destination);
        hit.onended = () => { hit.disconnect(); level.disconnect(); };
        hit.start(time);
        hit.stop(time + 0.13);
      }
    } catch { /* Audio output is optional. */ }
  }

  function updateSoundButton() {
    ui.soundBtn.setAttribute("aria-pressed", String(soundOn));
    ui.soundBtn.setAttribute("aria-label", soundOn ? "关闭音效" : "开启音效");
    ui.soundBtn.title = soundOn ? "关闭音效" : "开启音效";
  }

  ui.undoBtn.addEventListener("click", undo);
  ui.hintBtn.addEventListener("click", showHint);
  ui.resetBtn.addEventListener("click", requestReset);
  ui.helpBtn.addEventListener("click", showHelp);
  ui.campaignBtn.addEventListener("click", showLevels);
  ui.dailyBtn.addEventListener("click", () => {
    const daily = engine.getDaily(today());
    if (mode !== "daily" || puzzle.id !== daily.id) start(daily, "daily");
  });
  ui.nextBtn.addEventListener("click", () => {
    const index = campaigns.findIndex(level => level.id === puzzle.id);
    if (mode === "campaign" && index >= 0 && index + 1 < campaigns.length) {
      start(campaigns[index + 1], "campaign");
      ui.hintBtn.focus();
    } else {
      showLevels();
    }
  });
  ui.soundBtn.addEventListener("click", () => {
    soundOn = !soundOn;
    write("sound", soundOn);
    updateSoundButton();
    if (soundOn) couplingSound();
  });
  ui.dialogClose.addEventListener("click", () => ui.dialog.close());
  ui.dialog.addEventListener("click", event => {
    if (event.target !== ui.dialog) return;
    const box = ui.dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) ui.dialog.close();
  });
  document.addEventListener("keydown", event => {
    if (ui.dialog.open || event.isComposing || event.target?.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(event.target?.tagName)) return;
    if (event.key === "Escape" && (selection || hint)) {
      event.preventDefault();
      clearSelection();
    } else if (event.key.toLowerCase() === "z" && !event.altKey && !event.shiftKey && session.moves.length) {
      event.preventDefault();
      if (!event.repeat) undo();
    }
  });

  updateSoundButton();
  const active = read("active");
  if (active?.mode === "daily") start(engine.getDaily(today()), "daily");
  else start(campaigns.find(level => level.id === active?.id) || campaigns[0], "campaign");
})();
