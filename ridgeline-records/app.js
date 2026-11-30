(() => {
  "use strict";

  const terrain = window.RidgeTerrain;
  const music = window.RidgeMusic;
  const $ = id => document.getElementById(id);
  const map = $("terrain-map");
  const art = $("terrain-art");
  const chart = $("chart");
  const strip = $("score-strip");
  const seek = $("seek");
  const pins = { a: $("pin-a"), b: $("pin-b") };
  const presetButtons = Array.from(document.querySelectorAll("[data-preset]"));
  const controls = { scale: $("scale"), seed: $("seed"), bpm: $("bpm"), loop: $("loop-toggle"), play: $("play-toggle") };
  const playLabel = controls.play.querySelector("[data-play-label]");
  const titles = {
    archipelago: ["雾汐群岛", "Mist Isles"],
    caldera: ["月环火山", "Lunar Caldera"],
    ridge: ["折石山脉", "Folded Range"]
  };
  const defaults = {
    preset: "archipelago", seed: 4817, bpm: 84, scale: "pentatonic", loop: false,
    route: { a: { x: 0.18, y: 0.68 }, b: { x: 0.82, y: 0.30 } }
  };
  const storageKey = "ridgeline-records.v1";
  const margin = 0.075;
  const minDistance = 0.115;
  const clamp = (value, lo, hi) => Math.max(lo, Math.min(hi, value));
  const seedCode = seed => String(seed).padStart(6, "0");
  const fits = (point, other) => Math.hypot(point.x - other.x, point.y - other.y) >= minDistance;
  const validPoint = point => point && [point.x, point.y].every(n => Number.isFinite(n) && n >= margin && n <= 1 - margin);
  const validSeed = n => Number.isInteger(n) && n >= 1 && n <= 999999;
  const validScale = value => Array.from(controls.scale.options).some(option => option.value === value);

  function readSettings() {
    let saved;
    try {
      saved = JSON.parse(localStorage.getItem(storageKey));
    } catch { /* Offline files can run with browser storage disabled. */ }
    const initial = { ...defaults, route: { a: { ...defaults.route.a }, b: { ...defaults.route.b } } };
    if (!saved || typeof saved !== "object") return initial;
    if (Object.hasOwn(titles, saved.preset)) initial.preset = saved.preset;
    if (validSeed(saved.seed)) initial.seed = saved.seed;
    if (Number.isInteger(saved.bpm) && saved.bpm >= 48 && saved.bpm <= 150) initial.bpm = saved.bpm;
    if (validScale(saved.scale)) initial.scale = saved.scale;
    if (typeof saved.loop === "boolean") initial.loop = saved.loop;
    if (validPoint(saved.route?.a) && validPoint(saved.route?.b) && fits(saved.route.a, saved.route.b)) {
      initial.route = { a: { ...saved.route.a }, b: { ...saved.route.b } };
    }
    return initial;
  }

  const state = readSettings();
  const models = new Map();
  const player = music.createPlayer();
  const profileLayer = document.createElement("canvas");
  let model;
  let score = [];
  let heights = [];
  let current = 0;
  let mode = "ready";
  let transportId = 0;
  let stepStarted = null;
  let motionFrame = 0;
  let routeFrame = 0;
  let resizeFrame = 0;
  let messageTimer;
  let drag;
  let resumeAfterTempo = false;
  let seeking = false;
  let resumeAfterSeek = false;
  let chartDpr = 1;
  let importTicket = 0;

  function save() {
    try { localStorage.setItem(storageKey, JSON.stringify(state)); }
    catch { /* Keep the session usable if the browser denies persistent storage. */ }
  }

  function announce(message) {
    clearTimeout(messageTimer);
    $("status").textContent = message;
    messageTimer = setTimeout(() => { $("status").textContent = ""; }, 3300);
  }

  function getModel(preset) {
    if (!models.has(preset)) models.set(preset, terrain.generate(state.seed, preset));
    return models.get(preset);
  }

  function sizeCanvas(canvas) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return false;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = Math.max(1, Math.round(rect.width * dpr));
    const height = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width === width && canvas.height === height) return false;
    canvas.width = width;
    canvas.height = height;
    return true;
  }

  function drawMaps(forceMain = false, forcePreviews = false) {
    if (sizeCanvas(art) || forceMain) terrain.draw(art, model);
    for (const button of presetButtons) {
      const preview = button.querySelector("canvas");
      if (preview && (sizeCanvas(preview) || forcePreviews)) terrain.draw(preview, getModel(button.dataset.preset));
    }
  }

  function setPoint(element, point) {
    element.style.left = point.x * 100 + "%";
    element.style.top = point.y * 100 + "%";
  }

  function showRoute() {
    const { a, b } = state.route;
    const line = $("route-line");
    for (const [key, point] of Object.entries(state.route)) {
      const pin = pins[key];
      const name = key === "a" ? "起点 A" : "终点 B";
      setPoint(pin, point);
      pin.title = name + " · " + meters(model.sample(point.x, point.y)) + " m";
      pin.setAttribute("aria-label", pin.title + "，用方向键移动，按住 Shift 加大步幅");
      const number = key === "a" ? "1" : "2";
      line.setAttribute("x" + number, point.x * 1000);
      line.setAttribute("y" + number, point.y * 1000);
    }

    const { width, height } = map.getBoundingClientRect();
    if (!width || !height) return;
    const dx = (b.x - a.x) * width;
    const dy = (b.y - a.y) * height;
    const length = Math.hypot(dx, dy);
    const ticks = $("route-ticks");
    const ns = "http://www.w3.org/2000/svg";
    for (let i = 1; i <= 7; i++) {
      const x = (a.x + (b.x - a.x) * i / 8) * 1000;
      const y = (a.y + (b.y - a.y) * i / 8) * 1000;
      const half = i % 2 ? 2.5 : 4;
      const offsetX = -dy / length * half * 1000 / width;
      const offsetY = dx / length * half * 1000 / height;
      let tick = ticks.children[i - 1];
      if (!tick) {
        tick = document.createElementNS(ns, "line");
        tick.setAttribute("vector-effect", "non-scaling-stroke");
        ticks.appendChild(tick);
      }
      tick.setAttribute("x1", x - offsetX);
      tick.setAttribute("x2", x + offsetX);
      tick.setAttribute("y1", y - offsetY);
      tick.setAttribute("y2", y + offsetY);
    }
  }

  function meters(height) { return Math.round((height - terrain.seaLevel) * 2000); }

  function sampleProfile() {
    const { a, b } = state.route;
    heights = Array.from({ length: 193 }, (_, i) => {
      const t = i / 192;
      return model.sample(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t);
    });
    $("chart-max").textContent = meters(Math.max(...heights)) + " m";
    $("chart-min").textContent = meters(Math.min(...heights)) + " m";
  }

  function drawProfileLayer() {
    sizeCanvas(chart);
    const width = chart.width;
    const height = chart.height;
    profileLayer.width = width;
    profileLayer.height = height;
    const ctx = profileLayer.getContext("2d");
    const cssWidth = chart.getBoundingClientRect().width || width;
    const dpr = width / cssWidth;
    chartDpr = dpr;
    ctx.fillStyle = "#f4f2e5";
    ctx.fillRect(0, 0, width, height);
    const top = Math.max(2 * dpr, height * 0.10);
    const bottom = height - Math.max(2 * dpr, height * 0.08);
    const hi = Math.max(...heights);
    const lo = Math.min(...heights);
    const range = Math.max(hi - lo, 0.06);
    const center = (hi + lo) / 2;
    const y = h => (top + bottom) / 2 - (h - center) / range * (bottom - top);
    ctx.lineWidth = 0.65 * dpr;
    ctx.strokeStyle = "rgba(73,86,61,.23)";
    ctx.beginPath();
    for (let i = 0; i <= 16; i++) {
      const x = width * i / 16;
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
    }
    for (let i = 0; i <= 3; i++) {
      const gy = height * i / 3;
      ctx.moveTo(0, gy);
      ctx.lineTo(width, gy);
    }
    ctx.stroke();

    function trace() {
      ctx.beginPath();
      heights.forEach((h, i) => {
        const x = i / (heights.length - 1) * width;
        if (i === 0) ctx.moveTo(x, y(h));
        else ctx.lineTo(x, y(h));
      });
    }

    trace();
    ctx.lineTo(width, height);
    ctx.lineTo(0, height);
    ctx.closePath();
    ctx.save();
    ctx.clip();
    ctx.fillStyle = "rgba(100,120,80,.18)";
    ctx.fillRect(0, 0, width, height);
    ctx.strokeStyle = "rgba(48,78,51,.63)";
    ctx.lineWidth = 0.8 * dpr;
    ctx.beginPath();
    for (let x = -height; x <= width; x += 4.5 * dpr) {
      ctx.moveTo(x, height);
      ctx.lineTo(x + height, 0);
    }
    ctx.stroke();
    ctx.restore();
    trace();
    ctx.lineWidth = 1.65 * dpr;
    ctx.lineJoin = "round";
    ctx.strokeStyle = "#38553e";
    ctx.stroke();
  }

  function drawChart(progress) {
    const ctx = chart.getContext("2d");
    ctx.drawImage(profileLayer, 0, 0);
    if (mode === "ready") return;
    const x = clamp(progress * chart.width, chartDpr, chart.width - chartDpr);
    ctx.fillStyle = "#233e30";
    ctx.fillRect(x - chartDpr / 2, 0, chartDpr, chart.height);
  }

  function drawStrip() {
    const ctx = strip.getContext("2d");
    const { width, height } = strip;
    const dpr = width / (strip.clientWidth || width);
    const slot = width / score.length;
    const pitches = score.map(note => note.midi);
    const low = Math.min(...pitches);
    const high = Math.max(...pitches);
    const center = (low + high) / 2;
    const range = Math.max(high - low, 7);
    ctx.fillStyle = "#f7f6ef";
    ctx.fillRect(0, 0, width, height);
    ctx.strokeStyle = "rgba(64,81,56,.17)";
    ctx.lineWidth = 0.65 * dpr;
    ctx.beginPath();
    for (const y of [0.25, 0.5, 0.75]) {
      ctx.moveTo(0, height * y);
      ctx.lineTo(width, height * y);
    }
    for (let i = 0; i < score.length; i += 4) {
      ctx.moveTo(slot * i, 0);
      ctx.lineTo(slot * i, height);
    }
    ctx.stroke();
    const head = (current + 0.5) * slot;
    ctx.fillStyle = "#dce9ae";
    ctx.fillRect(current * slot, 0, slot, height);
    ctx.fillStyle = "#728b31";
    ctx.fillRect(head - 0.65 * dpr, 0, 1.3 * dpr, height);
    score.forEach((note, i) => {
      const x = (i + 0.5) * slot;
      const y = height * (0.5 - 0.71 * (note.midi - center) / range);
      const bar = slot * 0.70;
      ctx.fillStyle = "rgba(76,100,66,.30)";
      ctx.fillRect(x - bar / 2, y, bar, Math.min(3 * dpr, height - y));
      ctx.fillStyle = i === current ? "#253b21" : "#426047";
      ctx.fillRect(x - bar / 2, y - dpr, bar, (1.35 + note.accent) * dpr);
    });
  }

  function clock(seconds) {
    const time = Math.max(0, Math.floor(seconds + 0.0001));
    return String(Math.floor(time / 60)).padStart(2, "0") + ":" + String(time % 60).padStart(2, "0");
  }

  function displayHead(indexPosition) {
    const progress = clamp(indexPosition / (score.length - 1), 0, 1);
    const { a, b } = state.route;
    $("needle").hidden = mode === "ready";
    if (mode !== "ready") setPoint($("needle"), {
      x: a.x + (b.x - a.x) * progress,
      y: a.y + (b.y - a.y) * progress
    });
    const value = clock(indexPosition * 30 / state.bpm);
    if ($("elapsed").textContent !== value) $("elapsed").textContent = value;
    drawChart(progress);
  }

  function updateTransport() {
    controls.play.setAttribute("aria-pressed", String(mode === "playing"));
    playLabel.textContent = { ready: "试听路线", playing: "暂停播放", paused: "继续播放", selected: "从此处试听", ended: "重新播放" }[mode];
    controls.play.setAttribute("aria-label", playLabel.textContent);
    $("step-readout").textContent = String(current + 1).padStart(2, "0") + " / " + score.length;
    const pitch = score[current].midi;
    const names = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
    const note = names[pitch % 12] + (Math.floor(pitch / 12) - 1);
    $("note-readout").textContent = note;
    if (!seeking) seek.value = String(current);
    seek.setAttribute("aria-valuetext", "第 " + (current + 1) + " 个音符，共 " + score.length + " 个，" + note);
    drawStrip();
    $("duration").textContent = clock(score.length * 30 / state.bpm);
    displayHead(mode === "ended" ? score.length : current);
  }

  function stopMotion() {
    cancelAnimationFrame(motionFrame);
    motionFrame = 0;
    stepStarted = null;
  }

  function stopTransport(nextMode = "ready") {
    transportId++;
    player.stop();
    stopMotion();
    mode = nextMode;
    if (nextMode === "ready") current = 0;
  }

  function animateHead(now) {
    if (mode !== "playing" || stepStarted === null) return;
    const fraction = clamp((now - stepStarted) / (30000 / state.bpm), 0, 1);
    displayHead(current + fraction);
    motionFrame = requestAnimationFrame(animateHead);
  }

  async function play() {
    const ticket = ++transportId;
    if (mode === "ended") current = 0;
    mode = "playing";
    updateTransport();
    try {
      await player.play(score, state.bpm, {
        startIndex: current,
        loop: state.loop,
        onStep(index) {
          if (ticket !== transportId) return;
          current = index;
          stepStarted = performance.now();
          updateTransport();
          if (!motionFrame) motionFrame = requestAnimationFrame(animateHead);
        },
        onEnd() {
          if (ticket !== transportId) return;
          stopMotion();
          mode = "ended";
          current = score.length - 1;
          updateTransport();
        }
      });
    } catch {
      if (ticket !== transportId) return;
      stopTransport();
      updateTransport();
      announce("浏览器未能启动声音。请再次试听，或导出 WAV 收听。");
    }
  }

  function refreshRoute() {
    if (routeFrame) cancelAnimationFrame(routeFrame);
    routeFrame = 0;
    score = music.makeScore(model, state.route, state.scale);
    sampleProfile();
    showRoute();
    drawProfileLayer();
    updateTransport();
  }

  function renderSurvey(seedChanged) {
    if (seedChanged) models.clear();
    model = getModel(state.preset);
    controls.seed.value = seedCode(state.seed);
    $("title-zh").textContent = titles[state.preset][0];
    $("title-en").textContent = titles[state.preset][1];
    const code = seedCode(state.seed);
    $("map-id").textContent = "RG / " + code;
    if ($("map-seed")) $("map-seed").textContent = code;
    presetButtons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.preset === state.preset)));
    drawMaps(true, seedChanged);
    refreshRoute();
  }

  function commitSeed(value) {
    if (!/^\d{1,6}$/.test(value.trim()) || !validSeed(Number(value))) {
      controls.seed.value = seedCode(state.seed);
      announce("请输入 1 至 999999 之间的整数种子。");
      return;
    }
    const seed = Number(value);
    controls.seed.value = seedCode(seed);
    if (seed === state.seed) return;
    stopTransport();
    state.seed = seed;
    renderSurvey(true);
    save();
  }

  controls.seed.addEventListener("change", () => commitSeed(controls.seed.value));
  controls.seed.addEventListener("keydown", event => {
    if (event.key === "Enter") {
      event.preventDefault();
      commitSeed(controls.seed.value);
      controls.seed.blur();
    }
    if (event.key === "Escape") {
      controls.seed.value = seedCode(state.seed);
      controls.seed.blur();
    }
  });
  $("random-seed").addEventListener("click", () => {
    const offset = 1 + Math.floor(Math.random() * 999998);
    const next = (state.seed - 1 + offset) % 999999 + 1;
    commitSeed(String(next));
  });
  presetButtons.forEach(button => button.addEventListener("click", () => {
    if (button.dataset.preset === state.preset) return;
    stopTransport();
    state.preset = button.dataset.preset;
    renderSurvey(false);
    save();
  }));

  function updatePoint(key, x, y) {
    const next = { x: clamp(x, margin, 1 - margin), y: clamp(y, margin, 1 - margin) };
    if (!fits(next, state.route[key === "a" ? "b" : "a"])) return;
    if (next.x === state.route[key].x && next.y === state.route[key].y) return;
    if (mode !== "ready") stopTransport();
    state.route[key] = next;
    if (!routeFrame) routeFrame = requestAnimationFrame(refreshRoute);
  }

  for (const [key, pin] of Object.entries(pins)) {
    pin.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0 || drag) return;
      const bounds = map.getBoundingClientRect();
      if (!bounds.width || !bounds.height) return;
      const point = state.route[key];
      drag = {
        key, pointerId: event.pointerId, bounds,
        offsetX: event.clientX - (bounds.left + point.x * bounds.width),
        offsetY: event.clientY - (bounds.top + point.y * bounds.height)
      };
      pin.setPointerCapture(event.pointerId);
      pin.focus({ preventScroll: true });
      pin.classList.add("dragging");
      event.preventDefault();
    });
    pin.addEventListener("pointermove", event => {
      if (drag?.pointerId !== event.pointerId || drag.key !== key) return;
      const { bounds, offsetX, offsetY } = drag;
      updatePoint(key, (event.clientX - bounds.left - offsetX) / bounds.width, (event.clientY - bounds.top - offsetY) / bounds.height);
    });
    function finishDrag(event) {
      if (drag?.pointerId !== event.pointerId || drag.key !== key) return;
      drag = null;
      pin.classList.remove("dragging");
      if (pin.hasPointerCapture(event.pointerId)) pin.releasePointerCapture(event.pointerId);
      if (routeFrame) refreshRoute();
      save();
    }
    pin.addEventListener("pointerup", finishDrag);
    pin.addEventListener("pointercancel", finishDrag);
    pin.addEventListener("lostpointercapture", finishDrag);
    pin.addEventListener("keydown", event => {
      const direction = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
      if (!direction) return;
      event.preventDefault();
      const step = event.shiftKey ? 0.05 : 0.01;
      const point = state.route[key];
      updatePoint(key, point.x + direction[0] * step, point.y + direction[1] * step);
      if (routeFrame) refreshRoute();
      save();
    });
  }

  function showTempo() {
    $("bpm-value").textContent = state.bpm;
  }

  controls.scale.value = state.scale;
  controls.scale.addEventListener("change", () => {
    if (!validScale(controls.scale.value)) return;
    const wasPlaying = mode === "playing";
    const nextMode = mode === "ended" ? "ready" : mode;
    stopTransport(wasPlaying ? "paused" : nextMode);
    state.scale = controls.scale.value;
    score = music.makeScore(model, state.route, state.scale);
    updateTransport();
    save();
    if (wasPlaying) play();
  });
  controls.bpm.value = state.bpm;
  showTempo();
  controls.bpm.addEventListener("input", () => {
    if (mode === "playing") {
      resumeAfterTempo = true;
      stopTransport("paused");
    }
    state.bpm = clamp(Number(controls.bpm.value), 48, 150);
    showTempo();
    updateTransport();
    save();
  });
  controls.bpm.addEventListener("change", () => {
    if (!resumeAfterTempo) return;
    resumeAfterTempo = false;
    play();
  });
  controls.loop.setAttribute("aria-pressed", String(state.loop));
  controls.loop.addEventListener("click", () => {
    state.loop = !state.loop;
    controls.loop.setAttribute("aria-pressed", String(state.loop));
    player.setLoop(state.loop);
    save();
  });
  controls.play.addEventListener("click", () => {
    if (routeFrame) refreshRoute();
    if (mode === "playing") {
      stopTransport("paused");
      updateTransport();
    } else {
      play();
    }
  });

  function beginSeek() {
    if (seeking) return;
    seeking = true;
    resumeAfterSeek = mode === "playing";
    if (resumeAfterSeek) {
      stopTransport("paused");
      updateTransport();
    }
  }

  function selectStep() {
    beginSeek();
    current = clamp(Math.round(Number(seek.value)), 0, score.length - 1);
    mode = "selected";
    updateTransport();
  }

  function finishSeek() {
    if (!seeking) return;
    seeking = false;
    if (!resumeAfterSeek) return;
    resumeAfterSeek = false;
    play();
  }

  seek.addEventListener("pointerdown", event => {
    if (event.isPrimary && event.button === 0) beginSeek();
  });
  seek.addEventListener("input", selectStep);
  seek.addEventListener("change", finishSeek);
  seek.addEventListener("pointerup", () => {
    if (!seeking) return;
    selectStep();
    finishSeek();
  });
  seek.addEventListener("pointercancel", finishSeek);
  seek.addEventListener("blur", finishSeek);

  async function openRecord(file) {
    const ticket = ++importTicket;
    try {
      const record = await music.readRecord(file);
      if (ticket !== importTicket) return;
      stopTransport();
      seeking = false;
      resumeAfterSeek = false;
      resumeAfterTempo = false;
      const seedChanged = state.seed !== record.seed;
      state.preset = record.preset;
      state.seed = record.seed;
      state.route = record.route;
      state.scale = record.scale;
      state.bpm = record.bpm;
      controls.bpm.value = state.bpm;
      controls.scale.value = state.scale;
      showTempo();
      renderSurvey(seedChanged);
      save();
      announce("已还原唱片中的地形、路线和声音设置");
    } catch {
      if (ticket === importTicket) announce("打开失败。请选择由山脊唱片导出的 WAV 文件。");
    }
  }

  const recordFile = $("record-file");
  $("open-record").addEventListener("click", () => recordFile.click());
  recordFile.addEventListener("change", () => {
    const file = recordFile.files[0];
    recordFile.value = "";
    if (file) openRecord(file);
  });

  let dragDepth = 0;
  const hasFiles = event => Array.from(event.dataTransfer?.types || []).includes("Files");
  map.addEventListener("dragenter", event => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    dragDepth++;
    map.classList.add("drop-ready");
  });
  map.addEventListener("dragover", event => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
  });
  map.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (!dragDepth) map.classList.remove("drop-ready");
  });
  map.addEventListener("drop", event => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    dragDepth = 0;
    map.classList.remove("drop-ready");
    const file = event.dataTransfer.files[0];
    if (file) openRecord(file);
  });

  $("export-wav").addEventListener("click", async () => {
    const button = $("export-wav");
    if (button.disabled) return;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    if (routeFrame) refreshRoute();
    const clip = score;
    const tempo = state.bpm;
    const record = {
      version: 1, preset: state.preset, seed: state.seed, bpm: tempo, scale: state.scale,
      route: { a: { ...state.route.a }, b: { ...state.route.b } }
    };
    const name = ["ridgeline", state.preset, state.seed, state.scale, tempo + "bpm"].join("-") + ".wav";
    try {
      const blob = await music.renderWav(clip, tempo, record);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = name;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      announce("路线 WAV 已导出");
    } catch {
      announce("WAV 导出失败，请再试一次。");
    } finally {
      button.disabled = false;
      button.removeAttribute("aria-busy");
    }
  });

  const guide = $("guide");
  $("help").addEventListener("click", () => {
    if (!guide.open) guide.showModal();
  });
  $("close-guide").addEventListener("click", () => guide.close());
  guide.addEventListener("click", event => {
    if (event.target !== guide) return;
    const box = guide.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) guide.close();
  });

  function resize() {
    if (resizeFrame) return;
    resizeFrame = requestAnimationFrame(() => {
      resizeFrame = 0;
      drawMaps();
      showRoute();
      drawProfileLayer();
      sizeCanvas(strip);
      drawStrip();
      displayHead(mode === "ended" ? score.length : current);
    });
  }

  sizeCanvas(strip);
  renderSurvey(true);
  if (window.ResizeObserver) {
    const observer = new ResizeObserver(resize);
    [art, chart, strip, ...presetButtons.map(button => button.querySelector("canvas"))].filter(Boolean).forEach(el => observer.observe(el));
  }
  window.addEventListener("resize", resize);
})();
