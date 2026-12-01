(() => {
  "use strict";

  const { mechanics, print, editions, inks } = globalThis.Press;
  const byId = id => document.getElementById(id);
  const clone = value => JSON.parse(JSON.stringify(value));
  const key = "roulette-press.draft.v1";
  const limit = 4;
  const allowedFixed = [60, 72, 84, 96];
  const clamp = (n, low, high) => Math.max(low, Math.min(high, n));
  const two = value => String(value).padStart(2, "0");

  function validLayer(layer) {
    const integer = (n, low, high) => Number.isInteger(n) && n >= low && n <= high;
    const decimal = (n, low, high) => Number.isFinite(n) && n >= low && n <= high;
    return layer && allowedFixed.includes(layer.fixed) &&
      integer(layer.rolling, 12, layer.fixed - 1) && decimal(layer.hole, 0.1, 1) &&
      integer(layer.rotation, 0, 359) && decimal(layer.scale, 0.35, 1) &&
      ["inside", "outside"].includes(layer.mode) && inks.some(ink => ink.hex === layer.ink);
  }

  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      const p = saved?.plate;
      if (p && editions.some(e => e.name === p.name && e.english === p.english) &&
          Array.isArray(p.layers) && p.layers.length >= 1 && p.layers.length <= limit &&
          p.layers.every(validLayer) && Number.isInteger(saved.active)) {
        return {plate: p, active: clamp(saved.active, 0, p.layers.length - 1)};
      }
    } catch { /* Storage is optional for offline/local-file use. */ }
    return {plate: clone(editions[0]), active: 0};
  }

  let {plate, active} = load();
  let progress = 1;
  let playing = false;
  let frame = 0;
  let dragStart = null;
  let timer;
  const past = [];
  const future = [];
  const current = () => plate.layers[active];
  const snapshot = () => ({plate: clone(plate), active});
  const stage = byId("sheet");
  const ranges = ["rolling", "hole", "rotation", "scale"];

  function announce(message) {
    const box = byId("status");
    box.textContent = message;
    clearTimeout(timer);
    timer = setTimeout(() => { box.textContent = ""; }, 2400);
  }

  function save() {
    try {
      localStorage.setItem(key, JSON.stringify({plate, active}));
    } catch {
      document.querySelector(".save-note").textContent = "浏览器未能保存草稿，请导出印样";
    }
    byId("undo").disabled = !past.length;
    byId("redo").disabled = !future.length;
  }

  function remember(before) {
    if (JSON.stringify(before.plate) === JSON.stringify(plate)) {
      if (before.active !== active) save();
      return;
    }
    past.push(before);
    if (past.length > 60) past.shift();
    future.length = 0;
    save();
  }

  function switchHistory(backwards) {
    const source = backwards ? past : future;
    const target = backwards ? future : past;
    if (!source.length) return;
    target.push(snapshot());
    ({plate, active} = source.pop());
    resetMotion();
    render();
    save();
    announce(backwards ? "已撤销" : "已重做");
  }

  function edit(change) {
    const before = snapshot();
    change();
    resetMotion();
    remember(before);
    render();
  }

  function selectLayer(index) {
    active = index;
    resetMotion();
    render();
    save();
    byId("layer-list").children[active]?.focus({preventScroll: true});
  }

  function toggleButton(button, selected) {
    button.classList.toggle("selected", selected);
    button.setAttribute("aria-pressed", String(selected));
  }

  function controlButton(className, title, handler) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = className;
    b.title = title;
    b.setAttribute("aria-label", title);
    b.addEventListener("click", handler);
    return b;
  }

  function addSpan(container, className, value) {
    const el = document.createElement("span");
    el.className = className;
    if (value != null) el.textContent = value;
    container.append(el);
    return el;
  }

  function setupSelectors() {
    byId("fixed").replaceChildren(...allowedFixed.map(n => new Option(String(n), String(n))));
    for (const item of inks) {
      const b = controlButton("ink", item.name, () => edit(() => { current().ink = item.hex; }));
      b.style.setProperty("--ink", item.hex);
      b.dataset.color = item.hex;
      byId("inks").append(b);
    }
    for (const edition of editions) {
      const b = controlButton("edition", "载入样张 · " + edition.name, () => {
        edit(() => { plate = clone(edition); active = 0; });
        announce("已载入「" + edition.name + "」");
      });
      addSpan(b, "edition-image").innerHTML = print.thumb(edition);
      const info = addSpan(b, "edition-info");
      const title = document.createElement("strong");
      title.textContent = edition.name;
      const english = document.createElement("small");
      english.textContent = edition.english;
      info.append(title, english);
      byId("editions").append(b);
    }
  }

  function layerControls() {
    const container = byId("layer-list");
    if (container.children.length !== plate.layers.length) {
      container.replaceChildren(...plate.layers.map((layer, i) => {
        const b = controlButton("layer-tab", "编辑版层 " + (i + 1), () => selectLayer(i));
        addSpan(b, "layer-dot");
        addSpan(b, "layer-name", "版层 " + two(i + 1));
        return b;
      }));
    }
    Array.from(container.children).forEach((b, i) => {
      b.style.setProperty("--ink", plate.layers[i].ink);
      toggleButton(b, i === active);
    });
    byId("add-layer").disabled = plate.layers.length >= limit;
    byId("remove-layer").disabled = plate.layers.length === 1;
    const layer = current();
    byId("fixed").value = layer.fixed;
    byId("rolling").max = layer.fixed - 1;
    for (const id of ranges) {
      const pct = id === "hole" || id === "scale";
      const slider = byId(id);
      const value = pct ? Math.round(100 * layer[id]) : layer[id];
      slider.value = value;
      slider.style.setProperty("--fill", (100 * (value - Number(slider.min)) / (Number(slider.max) - Number(slider.min))) + "%");
      byId(id + "-value").textContent = value + (pct ? "%" : id === "rotation" ? "°" : "");
    }
    toggleButton(byId("mode-in"), layer.mode === "inside");
    toggleButton(byId("mode-out"), layer.mode === "outside");
    for (const b of byId("inks").children) toggleButton(b, b.dataset.color === layer.ink);
    const {orbits, lobes} = mechanics.stats(layer);
    byId("stats").innerHTML = '<div><strong>' + orbits + '</strong><span>公转圈数</span></div><div><strong>' + lobes + '</strong><span>对称瓣数</span></div>';
    byId("plate-name").textContent = plate.name;
    byId("layer-summary").textContent = plate.layers.length + " 个版层";
    const matches = editions.findIndex(e => JSON.stringify(e) === JSON.stringify(plate));
    Array.from(byId("editions").children).forEach((b, i) => toggleButton(b, i === matches));
  }

  let activePath, guideSlot, fullPath;
  function render() {
    layerControls();
    stage.innerHTML = print.sheet(plate);
    const svg = stage.querySelector("svg");
    activePath = svg.querySelector('[data-curve-index="' + active + '"]');
    fullPath = activePath.getAttribute("d");
    guideSlot = document.createElementNS("http://www.w3.org/2000/svg", "g");
    guideSlot.setAttribute("aria-hidden", "true");
    guideSlot.id = "mechanism-overlay";
    svg.append(guideSlot);
    drawMotion();
  }

  function drawMotion() {
    const path = progress < 1 ? mechanics.partialTrace(current(), progress) : fullPath;
    if (activePath.getAttribute("d") !== path) activePath.setAttribute("d", path);
    guideSlot.innerHTML = byId("guides").checked ? print.guide(current(), progress) : "";
    const slider = byId("progress");
    slider.value = Math.round(progress * 1000);
    slider.style.setProperty("--fill", (progress * 100) + "%");
    byId("progress-label").textContent = Math.round(progress * 100) + "%";
    const play = byId("play");
    play.setAttribute("aria-pressed", String(playing));
    play.querySelector(".button-label").textContent = playing ? "暂停" : progress >= 1 ? "走线" : "继续";
    play.setAttribute("aria-label", playing ? "暂停走线" : progress >= 1 ? "从头走线" : "继续走线");
  }

  function stop() {
    cancelAnimationFrame(frame);
    playing = false;
  }

  function resetMotion() {
    stop();
    progress = 1;
  }

  function playPause() {
    if (playing) { stop(); drawMotion(); return; }
    if (progress >= 1) progress = 0;
    const duration = Math.min(35000, 3800 + 900 * mechanics.stats(current()).orbits);
    const start = performance.now() - progress * duration;
    playing = true;
    function tick(now) {
      progress = clamp((now - start) / duration, 0, 1);
      playing = progress < 1;
      drawMotion();
      if (playing) frame = requestAnimationFrame(tick);
    }
    drawMotion();
    frame = requestAnimationFrame(tick);
  }

  // A whole pointer drag or keyboard range step is a single undoable change.
  for (const id of ranges) {
    const slider = byId(id);
    slider.addEventListener("input", () => {
      if (!dragStart) dragStart = snapshot();
      const raw = Number(slider.value);
      current()[id] = (id === "hole" || id === "scale") ? raw / 100 : raw;
      resetMotion();
      render();
    });
    const commitDrag = () => {
      if (dragStart) { remember(dragStart); dragStart = null; }
    };
    slider.addEventListener("change", commitDrag);
    slider.addEventListener("blur", commitDrag);
  }

  byId("fixed").addEventListener("change", e => edit(() => {
    current().fixed = Number(e.target.value);
    current().rolling = Math.min(current().rolling, current().fixed - 1);
  }));
  byId("mode-in").onclick = () => edit(() => { current().mode = "inside"; });
  byId("mode-out").onclick = () => edit(() => { current().mode = "outside"; });
  byId("add-layer").onclick = () => edit(() => {
    if (plate.layers.length >= limit) return;
    const prior = current();
    const nextInk = (inks.findIndex(item => item.hex === prior.ink) + 1) % inks.length;
    plate.layers.push({...prior, ink: inks[nextInk].hex, scale: Math.max(.35, Math.round(prior.scale * 80) / 100), rotation: (prior.rotation + 15) % 360});
    active = plate.layers.length - 1;
  });
  byId("remove-layer").onclick = () => edit(() => {
    if (plate.layers.length <= 1) return;
    plate.layers.splice(active, 1);
    active = Math.min(active, plate.layers.length - 1);
  });
  byId("undo").onclick = () => switchHistory(true);
  byId("redo").onclick = () => switchHistory(false);
  byId("play").onclick = playPause;
  byId("progress").oninput = event => {
    stop(); progress = Number(event.target.value) / 1000; drawMotion();
  };
  byId("guides").onchange = drawMotion;
  byId("help").onclick = () => byId("manual").showModal();
  byId("close-manual").onclick = () => byId("manual").close();
  byId("export").onclick = () => {
    const svg = '<?xml version="1.0" encoding="UTF-8"?>\n' + print.sheet(plate);
    const url = URL.createObjectURL(new Blob([svg], {type: "image/svg+xml;charset=utf-8"}));
    const a = document.createElement("a");
    a.href = url; a.download = plate.english.toLowerCase().replaceAll(" ", "-") + ".svg";
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    announce("已导出完整 SVG 版画");
  };

  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing) { stop(); drawMotion(); }
  });
  setupSelectors();
  render();
  save();
})();
