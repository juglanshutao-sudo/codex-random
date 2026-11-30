(() => {
  "use strict";

  const $ = id => document.getElementById(id);
  const engine = window.RailEngine;
  const art = window.YardArt;
  const storeKey = "north-yard.shunting.v1";
  const two = n => String(n).padStart(2, "0");
  const carName = ["棚车", "罐车", "漏斗车", "高棚车", "木材平车", "盖顶漏斗车"];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const cap = [5, 3, 3];
  let book = readBook() ?? {version: 1, games: {}, sound: false};
  let dailyJob;
  let job;
  let state;
  let log;
  let selected = 1;
  let quantity = 1;
  let frame = 0;
  let audio;
  let busy = false;

  function readBook() {
    try {
      const data = JSON.parse(localStorage.getItem(storeKey));
      if (data?.version === 1 && data.games && typeof data.games === "object" && !Array.isArray(data.games)) return data;
    } catch {}
    return null;
  }

  function save(saveSound = false) {
    const stored = readBook() ?? book;
    if (!saveSound) book.sound = stored.sound === true;
    const entry = {...book.games[job.id], log, selected, quantity, updated: Date.now()};
    const best = [stored.games[job.id]?.best, entry.best].filter(n => Number.isInteger(n) && n >= job.par);
    if (best.length) entry.best = Math.min(...best);
    book.current = job.id;
    book.games = {...book.games, ...stored.games, [job.id]: entry};
    try { localStorage.setItem(storeKey, JSON.stringify(book)); } catch {}
  }

  function currentDaily() {
    const date = new Date();
    const day = [date.getFullYear(), two(date.getMonth() + 1), two(date.getDate())].join("-");
    if (dailyJob?.id !== "daily-" + day) dailyJob = engine.daily(day);
    return dailyJob;
  }

  function announce(message) {
    $("announcement").textContent = message;
  }

  function summary(row) {
    return row.length ? row.map(id => two(id + 1)).join("、") : "空";
  }

  function cancelAnimation() {
    cancelAnimationFrame(frame);
    busy = false;
  }

  function draw(previous, progress = 1) {
    art.draw($("yard"), {...state, selected, quantity, done: engine.solved(state, job.target), previous, progress});
  }

  function shifted(previous, completed) {
    if (reducedMotion.matches) {
      draw();
      completed();
      return;
    }
    busy = true;
    refreshActions();
    const start = performance.now();
    function tick(time) {
      const progress = Math.min(1, (time - start) / 510);
      draw(previous, progress);
      if (progress < 1) {
        frame = requestAnimationFrame(tick);
      } else {
        busy = false;
        completed();
      }
    }
    frame = requestAnimationFrame(tick);
  }

  function clockSound(kind) {
    if (book.sound !== true) return;
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      audio ??= new Audio();
      if (audio.state === "suspended") audio.resume().catch(() => {});
      const now = audio.currentTime;
      const tones = kind === "finish" ? [294, 392, 494] : kind === "push" ? [160, 90, 430] : [100, 150, 390];
      tones.forEach((frequency, i) => {
        const oscillator = audio.createOscillator();
        const gain = audio.createGain();
        const start = now + i * (kind === "finish" ? .11 : .065);
        oscillator.type = kind === "finish" ? "sine" : "triangle";
        oscillator.frequency.setValueAtTime(frequency, start);
        oscillator.frequency.exponentialRampToValueAtTime(frequency * .72, start + .095);
        gain.gain.setValueAtTime(.0001, start);
        gain.gain.exponentialRampToValueAtTime(.07, start + .008);
        gain.gain.exponentialRampToValueAtTime(.0001, start + .16);
        oscillator.connect(gain).connect(audio.destination);
        oscillator.start(start); oscillator.stop(start + .18);
      });
    } catch {}
  }

  function renderSound() {
    const on = book.sound === true;
    $("sound").setAttribute("aria-pressed", String(on));
    $("sound").querySelector("use").setAttribute("href", on ? "#i-sound" : "#i-mute");
    $("sound").querySelector("span").textContent = "音效" + (on ? "开" : "关");
  }

  function createManifest() {
    const rows = job.target.map((id, index) => {
      const row = document.createElement("li");
      const position = document.createElement("span");
      position.className = "car-seq";
      position.textContent = two(index + 1);
      position.setAttribute("aria-hidden", "true");
      const icon = document.createElement("canvas");
      icon.className = "car-glyph";
      icon.setAttribute("aria-hidden", "true");
      art.drawCarIcon(icon, id);
      const caption = document.createElement("span");
      caption.className = "car-caption";
      const number = document.createElement("b");
      number.textContent = two(id + 1);
      const name = document.createElement("span");
      name.textContent = carName[id];
      caption.append(number, name);
      row.append(position, icon, caption);
      return row;
    });
    $("manifest").replaceChildren(...rows);
  }

  function hideHint() {
    $("hint-message").hidden = true;
    $("hint-message").textContent = "";
  }

  function refreshActions() {
    const win = engine.solved(state, job.target);
    const options = engine.moves(state);
    for (const dir of ["pull", "push"]) {
      const valid = options.some(m => m.track === selected && m.dir === dir && m.n === quantity);
      const source = dir === "pull" ? state.sidings[selected] : state.head;
      const cars = source.slice(0, quantity);
      const verb = dir === "pull" ? "牵出" : "推入";
      const subject = valid ? (quantity === 1 ? two(cars[0] + 1) : quantity + "节") : "";
      $(dir).querySelector("span").textContent = verb + (subject ? " " + subject : "");
      $(dir).title = valid ? verb + summary(cars) + " 号车" : "当前线路和车数无法" + verb;
      $(dir).disabled = busy || win || !valid;
    }
    $("manual-open").disabled = busy;
    $("catalog-open").disabled = busy;
    $("editor-open").disabled = busy;
    $("undo").disabled = !log.length || busy;
    $("restart").disabled = !log.length || busy;
    $("minus").disabled = quantity === 1 || busy || win;
    $("plus").disabled = quantity === 3 || busy || win;
    $("hint").disabled = win || busy;
    $("amount").textContent = quantity;
    $("tracks").querySelectorAll("button").forEach((button, t) => {
      button.setAttribute("aria-pressed", String(t === selected));
      button.setAttribute("aria-label", two(t + 1) + "道，从道岔端起：" + summary(state.sidings[t]));
      button.disabled = busy;
    });
    $("track-info").textContent = two(selected + 1) + " 道（" + state.sidings[selected].length + "/" + cap[selected] + "） · 道岔端起 " + summary(state.sidings[selected]) + "　｜　牵出线（" + state.head.length + "/3） · " + summary(state.head);
  }

  function render() {
    const win = engine.solved(state, job.target);
    const idx = engine.levels.findIndex(level => level.id === job.id);
    const custom = job.id.startsWith("custom-");
    $("job-number").textContent = custom ? "自编班次" : idx < 0 ? job.id.slice(6).replaceAll("-", ".") : "班次 " + two(idx + 1);
    $("job-title").textContent = custom ? job.id.slice(7) : job.title;
    $("departure").textContent = state.sidings[0].map(id => two(id + 1)).join(" → ") || "空道";
    $("moves").textContent = two(log.length);
    $("par").textContent = two(job.par);
    const best = book.games[job.id]?.best;
    $("record").textContent = Number.isInteger(best) && best >= job.par ? two(best) : "—";
    $("scene-status").textContent = win ? "编组完成 · 准予发车" : "道岔接通 " + two(selected + 1) + " 道";
    $("yard").setAttribute("aria-label", "北场站场图。牵出线：" + summary(state.head) + "。" + state.sidings.map((row, i) => two(i + 1) + "道：" + summary(row)).join("。"));
    refreshActions();
  }

  function openJob(next, reset = false, persist = true) {
    cancelAnimation();
    book = readBook() ?? book;
    job = next;
    const saved = book.games[job.id];
    state = job.initial;
    log = [];
    if (!reset && Array.isArray(saved?.log)) {
      for (const move of saved.log) {
        const after = !engine.solved(state, job.target) && engine.apply(state, move);
        if (!after) break;
        log.push(move);
        state = after;
      }
    }
    selected = !reset && [0,1,2].includes(saved?.selected) ? saved.selected : (job.id === engine.levels[0].id ? 1 : 0);
    quantity = !reset && [1,2,3].includes(saved?.quantity) ? saved.quantity : 1;
    hideHint();
    createManifest();
    render();
    draw();
    if (persist) save();
    renderSound();
  }

  function pickTrack(t) {
    if (busy) return;
    selected = t;
    render();
    draw();
    save();
  }

  function finish() {
    $("finish-copy").textContent = job.title + "，共用 " + log.length + " 步。" + (log.length === job.par ? "本班以最短步数完成。" : "本站最短调度为 " + job.par + " 步。");
    const idx = engine.levels.indexOf(job);
    $("next-level").textContent = idx >= 0 && idx < engine.levels.length - 1 ? "下一班 →" : "打开班次簿";
    clockSound("finish");
    $("finished").showModal();
  }

  function move(dir) {
    if (busy || engine.solved(state, job.target)) return;
    const order = {track: selected, dir, n: quantity};
    const after = engine.apply(state, order);
    if (!after) return;
    const before = state;
    state = after;
    log.push(order);
    hideHint();
    save();
    clockSound(dir);
    render();
    announce("已" + (dir === "pull" ? "牵出" : "推入") + quantity + "节。当前" + log.length + "步。");
    if (engine.solved(state, job.target)) {
      // Record the completed shift before any animation or tab closure.
      const entry = book.games[job.id];
      if (!Number.isInteger(entry.best) || entry.best < job.par || entry.best > log.length) entry.best = log.length;
      save();
    }
    shifted(before, () => {
      render();
      if (engine.solved(state, job.target)) finish();
    });
  }

  function selectQuantity(value) {
    if (busy) return;
    quantity = Math.max(1, Math.min(3, value));
    refreshActions();
    draw();
    save();
  }

  function jobButton(level, index) {
    const custom = level.id.startsWith("custom-");
    const item = document.createElement("li");
    const button = document.createElement("button");
    const title = document.createElement("strong");
    if (custom) {
      title.className = "custom-code";
      title.textContent = level.id.slice(7);
    } else {
      const number = document.createElement("span");
      number.className = "level-n";
      number.textContent = two(index + 1);
      button.append(number);
      title.textContent = level.title;
    }
    const note = document.createElement("span");
    note.className = "level-note";
    const best = book.games[level.id]?.best;
    note.textContent = Number.isInteger(best) && best >= level.par ? "最佳 " + best + " 步" : "最短 " + level.par + " 步";
    const arrow = document.createElement("span");
    arrow.className = "level-arrow";
    arrow.textContent = level.id === job.id ? "◂" : "→";
    button.append(title, note, arrow);
    button.addEventListener("click", () => { $("catalog").close(); openJob(level); });
    item.append(button);
    return item;
  }

  function catalog() {
    book = readBook() ?? book;
    const today = currentDaily();
    $("daily-date").textContent = today.id.slice(6).replaceAll("-", ".") + " · " + today.par + " 步";
    $("level-list").replaceChildren(...engine.levels.map(jobButton));
    const recent = Object.keys(book.games).filter(id => id.startsWith("custom-"))
      .sort((a, b) => (book.games[b]?.updated || 0) - (book.games[a]?.updated || 0))
      .slice(0, 5).map(id => window.YardEditor.decode(id.slice(7))).filter(Boolean);
    $("custom-register").hidden = !recent.length;
    $("custom-list").replaceChildren(...recent.map(jobButton));
    $("catalog").showModal();
  }

  for (let t = 0; t < 3; t++) {
    const button = document.createElement("button");
    button.innerHTML = two(t + 1) + "<small>道</small>";
    button.addEventListener("click", () => pickTrack(t));
    $("tracks").append(button);
  }
  $("yard").addEventListener("click", e => {
    const box = $("yard").getBoundingClientRect();
    const t = art.hitTrack((e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height);
    if (t >= 0) pickTrack(t);
  });
  $("yard").addEventListener("pointermove", e => {
    const b = $("yard").getBoundingClientRect();
    $("yard").style.cursor = art.hitTrack((e.clientX-b.left)/b.width, (e.clientY-b.top)/b.height) >= 0 ? "pointer" : "default";
  });
  $("plus").addEventListener("click", () => selectQuantity(quantity + 1));
  $("minus").addEventListener("click", () => selectQuantity(quantity - 1));
  $("pull").addEventListener("click", () => move("pull"));
  $("push").addEventListener("click", () => move("push"));
  $("undo").addEventListener("click", () => {
    if (busy || !log.length) return;
    const last = log.pop();
    state = engine.apply(state, {...last, dir: last.dir === "pull" ? "push" : "pull"});
    selected = last.track; quantity = last.n;
    hideHint(); save(); render(); draw(); announce("已撤销一步。");
  });
  $("hint").addEventListener("click", () => {
    const order = engine.hint(state, job.target);
    if (!order) return;
    const message = "选择 " + two(order.track + 1) + " 道，" + (order.dir === "pull" ? "牵出" : "推入") + " " + order.n + " 节。";
    $("hint-message").textContent = message;
    $("hint-message").hidden = false;
    announce(message);
  });
  $("restart").addEventListener("click", () => $("confirm-restart").showModal());
  $("accept-restart").addEventListener("click", () => { $("confirm-restart").close(); openJob(job, true); });
  $("catalog-open").addEventListener("click", catalog);
  $("editor-open").addEventListener("click", () => window.YardEditor.open(job, next => openJob(next)));
  $("console-tab").addEventListener("click", () => $("tracks").querySelector('[aria-pressed="true"]').focus());
  $("daily-play").addEventListener("click", () => { $("catalog").close(); openJob(currentDaily()); });
  $("next-level").addEventListener("click", () => {
    $("finished").close();
    const idx = engine.levels.indexOf(job);
    if (idx >= 0 && idx + 1 < engine.levels.length) openJob(engine.levels[idx + 1]);
    else catalog();
  });
  document.querySelectorAll("[data-close]").forEach(button => button.addEventListener("click", () => $(button.dataset.close).close()));
  $("sound").addEventListener("click", () => {
    book.sound = book.sound !== true;
    renderSound(); save(true); clockSound("push");
  });
  window.addEventListener("storage", event => {
    if (event.key !== storeKey) return;
    const stored = readBook();
    if (!stored) return;
    const other = stored.games[job.id];
    if (other && JSON.stringify(other.log) !== JSON.stringify(log)) {
      if ($("finished").open) $("finished").close();
      openJob(job, false, false);
    } else {
      book = stored;
      renderSound();
      render();
    }
  });
  const today = currentDaily();
  const customJob = typeof book.current === "string" && book.current.startsWith("custom-")
    ? window.YardEditor.decode(book.current.slice(7)) : null;
  openJob(customJob || [today, ...engine.levels].find(level => level.id === book.current) || engine.levels[0]);
  renderSound();
  if ("ResizeObserver" in window) {
    new ResizeObserver(() => { if (!busy) draw(); }).observe($("yard"));
  }
})();
