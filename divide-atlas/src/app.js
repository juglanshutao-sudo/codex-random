(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const hit = byId("map-hit");
  const relief = byId("relief");
  const ink = byId("ink");
  const depthInput = byId("depth");
  const baselineCache = [];
  const layers = { contours: true, basins: false };
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let plateIndex = 0, depth = 0, selected, terrain, flow, baseline, path, basePath;
  let progress = 1, animation = 0, modelFrame = 0, messageTimer = 0;
  const plate = () => Terrain.plates[plateIndex];
  const number = n => String(n).padStart(2, "0");
  const percent = (n, total) => (100 * n / total).toFixed(1) + "%";
  const calculate = t => Hydro.solve(t.w, t.h, t.heights, t.outlets);

  function getBaseline(index) {
    if (!baselineCache[index]) {
      const original = Terrain.make(index, 0);
      baselineCache[index] = {terrain: original, flow: calculate(original)};
    }
    return baselineCache[index];
  }

  function announce(text) {
    clearTimeout(messageTimer);
    byId("live").textContent = "";
    messageTimer = setTimeout(() => { byId("live").textContent = text; }, 30);
  }

  function updateReading() {
    const original = baseline.flow.basin[selected];
    const current = flow.basin[selected];
    path = Hydro.trace(flow.next, selected);
    basePath = current !== original ? Hydro.trace(baseline.flow.next, selected) : null;
    hit.dataset.source = String(selected);
    byId("route-name").textContent = plate().outletNames[current];
    byId("out-pin").textContent = current ? "B" : "A";
    byId("out-pin").dataset.basin = String(current);

    const legendOutlet = i => (i ? "B " : "A ") + plate().outletNames[i];
    byId("map-destination").textContent = basePath
      ? legendOutlet(original) + " → " + legendOutlet(current)
      : "流向 " + legendOutlet(current);
    byId("reset-source").disabled = selected === terrain.source;
    byId("old-legend").hidden = !basePath;
    const note = byId("change-note");
    const elevation = Math.round(terrain.heights[selected]);
    const x = selected % terrain.w + 1, y = Math.floor(selected / terrain.w) + 1;
    const position = "落点第 " + x + " 列、第 " + y + " 行，海拔 " + elevation + " 米";
    hit.setAttribute("aria-label", position + "，流向" + plate().outletNames[current] + "。方向键移动，回车追踪。");
    note.classList.toggle("changed", Boolean(basePath));
    if (basePath) note.textContent = "已改流 · 原先流向" + plate().outletNames[original];
    else if (depth > 0) note.textContent = "出口与原貌相同";
    else note.textContent = "落点海拔 " + elevation + " m · 山口处于原貌";
    const total = terrain.w * terrain.h;
    byId("a-bar").style.width = percent(flow.totals[0], total);
    byId("a-pct").textContent = percent(flow.totals[0], total);
    byId("b-pct").textContent = percent(flow.totals[1], total);
    byId("area-total").textContent = (total * terrain.cellSize ** 2 / 1e6).toFixed(1) + " km²";
    byId("interval").textContent = Cartography.contourInterval(terrain) + " m";
  }

  function drawInk() {
    if (!ink.width || !ink.height) return;
    MapInk.draw(ink, terrain, flow, plate(), {
      selected, path, basePath, progress, logicalWidth: hit.clientWidth
    });
  }

  function drawMap() {
    const width = hit.clientWidth, height = hit.clientHeight;
    if (!width || !height) return;
    const pixelRatio = Math.min(devicePixelRatio || 1, 2, 1600 / width);
    const w = Math.round(width * pixelRatio), h = Math.round(height * pixelRatio);
    for (const c of [relief, ink]) {
      if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    }
    Cartography.draw(relief, terrain, flow, {...layers, logicalWidth: width});
    drawInk();
  }

  function stopRain() {
    cancelAnimationFrame(animation);
    progress = 1;
  }

  function playRain() {
    stopRain();
    if (reducedMotion.matches || path.length < 2) { drawInk(); }
    else {
      const duration = Math.min(2600, Math.max(700, path.length * 25));
      const start = performance.now();
      function frame(now) {
        progress = Math.min(1, (now - start) / duration);
        drawInk();
        if (progress < 1) animation = requestAnimationFrame(frame);
      }
      animation = requestAnimationFrame(frame);
    }
    announce("水路通往" + byId("route-name").textContent + "。");
  }

  function applyDepth(value) {
    cancelAnimationFrame(modelFrame);
    modelFrame = 0;
    stopRain();
    depth = Math.max(0, Math.min(plate().maxDepth, Math.round(value)));
    if (depth === 0) ({terrain, flow} = baseline);
    else { terrain = Terrain.make(plateIndex, depth); flow = calculate(terrain); }
    depthInput.value = String(depth);
    depthInput.style.setProperty("--travel", (depth / plate().maxDepth * 100) + "%");
    byId("depth-value").textContent = depth;
    depthInput.setAttribute("aria-valuetext", depth + " 米");
    byId("reset-depth").disabled = depth === 0;
    byId("example").disabled = depth === plate().exampleDepth;
    updateReading();
    drawMap();
  }

  function selectPlate(index) {
    plateIndex = index;
    baseline = getBaseline(index);
    selected = baseline.terrain.source;
    byId("folio").textContent = "图版 " + number(index + 1) + " / " + number(Terrain.plates.length);
    byId("plate-name").textContent = plate().name;
    byId("plate-en").textContent = plate().en;
    byId("out-a").textContent = plate().outletNames[0];
    byId("out-b").textContent = plate().outletNames[1];
    byId("plate-desc").textContent = plate().description;
    byId("limit").textContent = plate().maxDepth + " m";
    byId("example").firstChild.textContent = "试切山口 · " + plate().exampleDepth + " m ";
    depthInput.max = plate().maxDepth;
    for (const [i, btn] of Array.from(byId("plate-list").children).entries()) {
      btn.setAttribute("aria-pressed", String(i === index));
    }
    hit.style.aspectRatio = baseline.terrain.w + "/" + baseline.terrain.h;
    applyDepth(0);
  }

  function loadCollection() {
    Terrain.plates.forEach((entry, i) => {
      const button = document.createElement("button");
      button.className = "plate-button";
      const thumbnail = document.createElement("canvas");
      thumbnail.className = "thumb";
      thumbnail.width = 160; thumbnail.height = 112;
      thumbnail.setAttribute("aria-hidden", "true");
      const text = document.createElement("span");
      text.className = "plate-text";
      const label = document.createElement("small");
      label.textContent = "PL. " + number(i + 1);
      const title = document.createElement("b");
      title.textContent = entry.name;
      text.append(label, title);
      button.append(thumbnail, text);
      button.insertAdjacentHTML("beforeend", '<svg class="plate-arrow" aria-hidden="true"><use href="#i-arrow"/></svg>');
      button.addEventListener("click", () => {
        selectPlate(i);
        document.querySelector(".intro").scrollIntoView({block: "start"});
        announce("已打开" + plate().name + "，下切深度零米。");
      });
      byId("plate-list").append(button);
    });
  }

  function setSource(index) {
    stopRain();
    selected = index;
    updateReading();
    drawInk();
    announce(hit.getAttribute("aria-label").split("。")[0]);
  }

  hit.addEventListener("click", event => {
    const r = hit.getBoundingClientRect();
    const x = Math.max(0, Math.min(terrain.w - 1, Math.floor((event.clientX - r.left) / r.width * terrain.w)));
    const y = Math.max(0, Math.min(terrain.h - 1, Math.floor((event.clientY - r.top) / r.height * terrain.h)));
    setSource(y * terrain.w + x);
    playRain();
  });
  hit.addEventListener("keydown", event => {
    const step = event.shiftKey ? 5 : 1;
    const deltas = { ArrowLeft: [-step,0], ArrowRight: [step,0], ArrowUp: [0,-step], ArrowDown: [0,step] };
    const delta = deltas[event.key];
    if (delta) {
      event.preventDefault();
      const x = Math.max(0, Math.min(terrain.w - 1, selected % terrain.w + delta[0]));
      const y = Math.max(0, Math.min(terrain.h - 1, Math.floor(selected / terrain.w) + delta[1]));
      setSource(y * terrain.w + x);
    } else if (event.key === " " || event.key === "Enter") {
      event.preventDefault(); playRain();
    }
  });
  depthInput.addEventListener("input", () => {
    if (!modelFrame) modelFrame = requestAnimationFrame(() => applyDepth(Number(depthInput.value)));
  });
  depthInput.addEventListener("change", () => {
    if (modelFrame || Number(depthInput.value) !== depth) applyDepth(Number(depthInput.value));
    announce("下切 " + depth + " 米，雨点流向" + byId("route-name").textContent);
  });
  byId("example").onclick = () => { applyDepth(plate().exampleDepth); playRain(); };
  byId("reset-depth").onclick = () => { applyDepth(0); announce("已恢复原貌，雨点流向" + byId("route-name").textContent); };
  byId("reset-source").onclick = () => setSource(terrain.source);
  byId("rain").onclick = playRain;
  for (const name of ["basins","contours"]) {
    byId(name).onclick = () => {
      layers[name] = !layers[name];
      byId(name).setAttribute("aria-pressed", String(layers[name]));
      drawMap();
    };
  }
  const guide = byId("guide-dialog");
  byId("guide").onclick = () => guide.showModal();
  byId("guide-close").onclick = () => guide.close();
  guide.addEventListener("click", e => { if (e.target === guide) {
    const r = guide.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) guide.close();
  }});

  byId("export").onclick = () => {
    const btn = byId("export"), label = btn.querySelector("span");
    const state = { terrain, flow, plate: plate(), plateIndex, selected, path, basePath, depth, ...layers };
    const filename = "分水岭图志-" + state.plate.name + "-" + depth + "m.png";
    btn.disabled = true; label.textContent = "生成中…";
    const finish = (success) => {
      btn.disabled = false; label.textContent = success ? "导出图版" : "重试导出";
      announce(success ? "图版已生成。" : "图版生成失败，请重试。");
    };
    setTimeout(() => {
      try {
        AtlasPrint.make(state).toBlob(blob => {
          if (!blob) { finish(false); return; }
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url; a.download = filename; document.body.append(a); a.click(); a.remove();
          setTimeout(() => URL.revokeObjectURL(url), 10000);
          finish(true);
        }, "image/png");
      } catch { finish(false); }
    }, 30);
  };

  loadCollection();
  selectPlate(0);
  let resizeFrame = 0;
  new ResizeObserver(() => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(drawMap);
  }).observe(hit);
  // Queue the other surveys after the first map is visible.
  requestAnimationFrame(() => setTimeout(() => {
    document.querySelectorAll(".thumb").forEach((canvas, i) => {
      const snapshot = getBaseline(i);
      Cartography.draw(canvas, snapshot.terrain, snapshot.flow, {contours:true, basins:false});
    });
  }, 0));
})();
