(() => {
  "use strict";

  const defaults = { exposure: 0, grade: 2, tone: "neutral" };
  const offsets = [-1, -0.5, 0, 0.5, 1];
  const boardTitles = { print: "放大样片", strip: "曝光试条", negative: "模拟负片" };
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
  const twoDigits = value => String(value).padStart(2, "0");
  const evLabel = value => (value > 0 ? "+" : value < 0 ? "−" : "") + Math.abs(value).toFixed(1);
  let ready, resolveReady, rejectReady, failed = false;
  function startReadiness() {
    failed = false;
    ready = new Promise((resolve, reject) => {
      resolveReady = resolve;
      rejectReady = reject;
    });
    ready.catch(() => {}); // The board also presents source errors directly.
  }
  function failReadiness(message) {
    failed = true;
    rejectReady(new Error(message));
  }
  startReadiness();
  let exportPrint;
  window.DarkroomBench = {
    get ready() { return ready; },
    getPrint() { return exportPrint ? exportPrint() : ready.then(() => exportPrint()); }
  };

  function initialize() {
    const engine = window.DarkroomEngine;
    const photos = window.DarkroomPhotos || [];
    const byId = id => document.getElementById(id);
    const canvas = byId("print-canvas");
    const paper = byId("paper");
    const message = byId("bench-message");
    const cursor = byId("brush-cursor");
    const range = { exposure: byId("exposure"), grade: byId("grade"), radius: byId("radius") };
    const initialRadius = clamp(Number(range.radius.defaultValue) || 8, 2, 18);
    const negatives = byId("negatives");
    const stripValues = byId("strip-values");
    const states = photos.map(() => ({
      settings: { ...defaults }, radius: initialRadius, strokes: [], undoFloor: 0, image: null
    }));
    const cards = [];
    const stripButtons = [];
    let index = -1;
    let loadingIndex = -1;
    let requestNumber = 0;
    let pendingLoad = null;
    let mode = "print";
    let tool = "view";
    let pixels = null;
    let mask = null;
    let drawing = null;
    let renderFrame = 0;

    function signal(name) {
      document.dispatchEvent(new CustomEvent("darkroom:" + name, {
        bubbles: true,
        detail: { photo: photos[index], settings: { ...states[index].settings }, mode, tool }
      }));
    }

    function pressed(button, active) {
      button.setAttribute("aria-pressed", String(active));
      button.classList.toggle("is-active", active);
    }

    function syncCards() {
      cards.forEach((button, i) => pressed(button, i === (loadingIndex < 0 ? index : loadingIndex)));
    }

    function trials() {
      // Shift by whole half stops near either end of the slider. Integer
      // tenths keep the selected exposure in the set even at e.g. +1.7 EV.
      const base = Math.round(states[index].settings.exposure * 10);
      const minimum = Math.ceil((-20 - base) / 5);
      const maximum = Math.floor((20 - base) / 5) - 4;
      const first = clamp(-2, minimum, maximum);
      return offsets.map((_, i) => (base + 5 * (first + i)) / 10);
    }

    function hideCursor() {
      if (cursor) cursor.hidden = true;
    }

    function syncControls() {
      document.body.dataset.mode = mode;
      document.body.dataset.tool = tool;
      canvas.style.touchAction = tool === "view" ? "" : "none";
      byId("board-title").textContent = boardTitles[mode];
      byId("radius-row").hidden = tool === "view";
      stripValues.hidden = mode !== "strip";
      document.querySelectorAll("button[data-mode]").forEach(button => pressed(button, button.dataset.mode === mode));
      document.querySelectorAll("button[data-tool]").forEach(button => pressed(button, button.dataset.tool === tool));

      const state = states[index];
      const settings = state ? state.settings : defaults;
      document.querySelectorAll("button[data-tone]").forEach(button => pressed(button, button.dataset.tone === settings.tone));
      for (const [key, input] of Object.entries(range)) {
        const value = key === "radius" ? (state?.radius ?? initialRadius) : settings[key];
        input.value = String(value);
        const percent = 100 * (value - Number(input.min)) / (Number(input.max) - Number(input.min));
        input.style.setProperty("--fill", percent + "%");
        const label = key === "exposure" ? evLabel(value) + " EV" : key === "grade" ? value.toFixed(1) : value + "%";
        byId(key + "-value").textContent = label;
        input.setAttribute("aria-valuetext", label);
      }
      byId("undo").disabled = !state || state.strokes.length <= state.undoFloor;
      if (state) trials().forEach((value, i) => {
        const label = evLabel(value);
        stripButtons[i].textContent = label;
        stripButtons[i].dataset.label = label;
        stripButtons[i].setAttribute("aria-label", "采用曝光 " + label + " EV");
        pressed(stripButtons[i], value === state.settings.exposure);
      });
    }

    function readImage(image, width, height) {
      const surface = document.createElement("canvas");
      surface.width = width;
      surface.height = height;
      const context = surface.getContext("2d", { willReadFrequently: true });
      context.drawImage(image, 0, 0, width, height);
      return context.getImageData(0, 0, width, height);
    }

    function replayMask(width, height, strokes) {
      const result = new Float32Array(width * height);
      for (const stroke of strokes) {
        for (const point of stroke.points) {
          engine.paintMask(result, width, height, point.x, point.y, stroke.radius, stroke.strength);
        }
      }
      return result;
    }

    function draw() {
      renderFrame = 0;
      if (!pixels) return;
      const state = states[index];
      const localMask = state.strokes.length ? mask : null;
      const image = mode === "strip"
        ? engine.renderStrip(pixels, state.settings, trials().map(value => value - state.settings.exposure), localMask)
        : engine.processPixels(pixels, state.settings, localMask, mode);
      canvas.getContext("2d").putImageData(image, 0, 0);
    }

    function scheduleDraw() {
      if (!renderFrame) renderFrame = requestAnimationFrame(draw);
    }

    function preparePreview(nextIndex = index) {
      if (nextIndex < 0 || drawing) return;
      const state = states[nextIndex];
      const image = state.image;
      const bounds = paper.parentElement.getBoundingClientRect();
      const w = image.naturalWidth, h = image.naturalHeight;
      const ratio = window.devicePixelRatio || 1;
      const edge = Math.max(w, h);
      const fit = Math.min((bounds.width || 800) / w, (bounds.height || 600) / h);
      const scale = Math.min(1, 1120 / edge, Math.max(360 / edge, fit * ratio));
      const width = Math.max(1, Math.round(w * scale));
      const height = Math.max(1, Math.round(h * scale));
      if (nextIndex === index && pixels && pixels.width === width && pixels.height === height) return;
      const preview = readImage(image, width, height);
      pixels = preview;
      mask = replayMask(width, height, state.strokes);
      canvas.width = width;
      canvas.height = height;
      scheduleDraw();
    }

    function stopDrawing() {
      if (!drawing) return;
      const pointerId = drawing.pointerId;
      drawing = null;
      if (canvas.hasPointerCapture(pointerId)) canvas.releasePointerCapture(pointerId);
      byId("undo").disabled = false;
      signal("change");
    }

    function selectMode(value) {
      stopDrawing();
      hideCursor();
      mode = value;
      if (mode !== "print") tool = "view";
      syncControls();
      scheduleDraw();
    }

    function selectTool(value) {
      stopDrawing();
      hideCursor();
      tool = value;
      if (tool !== "view") mode = "print";
      syncControls();
      scheduleDraw();
    }

    function useTrial(band) {
      if (index < 0 || mode !== "strip") return;
      states[index].settings.exposure = trials()[clamp(band, 0, offsets.length - 1)];
      selectMode("print");
      signal("change");
    }

    function showPhoto() {
      const photo = photos[index];
      const image = states[index].image;
      byId("photo-id").textContent = twoDigits(index + 1) + " / " + twoDigits(photos.length);
      byId("photo-name").textContent = photo.title;
      byId("photo-byline").textContent = photo.author + " · " + photo.year;
      const sourceLink = byId("source-link");
      sourceLink.href = photo.source;
      sourceLink.title = [photo.caption, photo.rights].filter(Boolean).join(" ");
      canvas.setAttribute("aria-label", photo.title + "，" + photo.author + "，" + photo.year);
      byId("paper-size").textContent = image.naturalWidth + " × " + image.naturalHeight + " px";
    }

    async function loadPhoto(i, request) {
      const state = states[i];
      if (!state.image) {
        const image = new Image();
        await new Promise((resolve, reject) => {
          image.onload = resolve;
          image.onerror = () => reject(new Error("无法读取底片。"));
          image.src = photos[i].src;
        });
        state.image = image;
      }
      if (request !== requestNumber) return;
      preparePreview(i);
      index = i;
      showPhoto();
      syncControls();
      if (renderFrame) cancelAnimationFrame(renderFrame);
      draw();
      signal("ready");
      resolveReady();
    }

    async function trySources(start, request) {
      // Before the first usable print, any selection can initiate recovery.
      // Afterward a failed choice leaves the last working print on the board.
      const attempts = index < 0 ? photos.length : 1;
      for (let offset = 0; offset < attempts; offset++) {
        loadingIndex = (start + offset) % photos.length;
        syncCards();
        try {
          await loadPhoto(loadingIndex, request);
          if (request === requestNumber) message.textContent = offset ? "首选底片未能载入，已打开下一张。" : "";
          return;
        } catch {
          if (request !== requestNumber) return;
        }
      }
      message.textContent = index < 0
        ? "底片未能载入。请点选底片重试。"
        : "这张底片未能载入。请重试或选择其他底片。";
      if (index < 0) failReadiness(message.textContent);
      throw new Error(message.textContent);
    }

    function selectPhoto(start) {
      if (!engine) return;
      stopDrawing();
      hideCursor();
      const request = ++requestNumber;
      if (failed) startReadiness();
      paper.setAttribute("aria-busy", "true");
      const previous = pendingLoad;
      let settle;
      const result = new Promise(resolve => { settle = resolve; });
      pendingLoad = { result, settle };
      // An export waiting for an older selection follows its replacement,
      // even if that older image takes longer to decode.
      if (previous) previous.settle(result);
      const load = trySources(start, request).finally(() => {
        if (request !== requestNumber) return;
        loadingIndex = -1;
        pendingLoad = null;
        paper.setAttribute("aria-busy", "false");
        syncCards();
      });
      load.then(() => settle(), error => settle(error));
    }

    // Store normalized stamp centers so undo, preview resizing, and native-size
    // exports all reconstruct the same feathered marks.
    function stamp(point) {
      const { stroke } = drawing;
      stroke.points.push(point);
      engine.paintMask(mask, pixels.width, pixels.height, point.x, point.y, stroke.radius, stroke.strength);
    }

    function extendStroke(point) {
      const { stroke } = drawing;
      const last = stroke.points[stroke.points.length - 1];
      const dx = point.x - last.x, dy = point.y - last.y;
      const distance = Math.hypot(dx * pixels.width, dy * pixels.height);
      const spacing = stroke.radius * Math.min(pixels.width, pixels.height) * 0.42;
      const count = Math.floor(distance / spacing);
      for (let i = 1; i <= count; i++) {
        const fraction = i * spacing / distance;
        stamp({ x: last.x + dx * fraction, y: last.y + dy * fraction });
      }
    }

    function position(event) {
      const box = canvas.getBoundingClientRect();
      return {
        x: clamp((event.clientX - box.left) / box.width, 0, 1),
        y: clamp((event.clientY - box.top) / box.height, 0, 1)
      };
    }

    function moveCursor(event) {
      if (!cursor || tool === "view" || !pixels || event.pointerType === "touch") return;
      const box = canvas.getBoundingClientRect();
      const inside = event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
      if (!inside) { hideCursor(); return; }
      const paperBox = paper.getBoundingClientRect();
      const size = states[index].radius * 0.02 * Math.min(box.width, box.height);
      cursor.style.width = cursor.style.height = size + "px";
      cursor.style.left = event.clientX - paperBox.left - paper.clientLeft + "px";
      cursor.style.top = event.clientY - paperBox.top - paper.clientTop + "px";
      cursor.hidden = false;
    }

    canvas.addEventListener("pointerdown", event => {
      if (!pixels || loadingIndex >= 0 || drawing || !event.isPrimary || event.button !== 0 || tool === "view") return;
      event.preventDefault();
      const state = states[index];
      const stroke = { radius: state.radius / 100, strength: tool === "burn" ? 0.35 : -0.35, points: [] };
      state.strokes.push(stroke);
      state.undoFloor = Math.max(state.undoFloor, state.strokes.length - 20);
      drawing = { pointerId: event.pointerId, stroke };
      canvas.setPointerCapture(event.pointerId);
      stamp(position(event));
      moveCursor(event);
      scheduleDraw();
    });

    canvas.addEventListener("pointermove", event => {
      if (drawing && drawing.pointerId !== event.pointerId) return;
      moveCursor(event);
      if (!drawing) return;
      const samples = event.getCoalescedEvents?.() || [];
      for (const sample of samples) extendStroke(position(sample));
      extendStroke(position(event));
      scheduleDraw();
    });
    canvas.addEventListener("pointerup", event => {
      if (drawing?.pointerId !== event.pointerId) return;
      extendStroke(position(event));
      stopDrawing();
      scheduleDraw();
    });
    for (const type of ["pointercancel", "lostpointercapture"]) {
      canvas.addEventListener(type, event => {
        if (drawing?.pointerId === event.pointerId) { stopDrawing(); hideCursor(); }
      });
    }
    canvas.addEventListener("pointerleave", hideCursor);
    canvas.addEventListener("click", event => {
      if (mode === "strip" && pixels) {
        const pixel = Math.min(pixels.width - 1, Math.floor(position(event).x * pixels.width));
        useTrial(Math.floor(pixel * offsets.length / pixels.width));
      }
    });

    for (const [key, input] of Object.entries(range)) {
      input.addEventListener("input", () => {
        if (index < 0) return;
        const state = states[index];
        const value = Number(input.value);
        if (key === "radius") { state.radius = value; hideCursor(); }
        else state.settings[key] = value;
        syncControls();
        scheduleDraw();
        signal("change");
      });
    }

    document.querySelectorAll("button[data-mode]").forEach(button => {
      button.addEventListener("click", () => selectMode(button.dataset.mode));
    });
    document.querySelectorAll("button[data-tool]").forEach(button => {
      button.addEventListener("click", () => selectTool(button.dataset.tool));
    });
    document.querySelectorAll("button[data-tone]").forEach(button => {
      button.addEventListener("click", () => {
        if (index < 0) return;
        states[index].settings.tone = button.dataset.tone;
        syncControls();
        scheduleDraw();
        signal("change");
      });
    });

    byId("undo").addEventListener("click", () => {
      if (index < 0) return;
      stopDrawing();
      const state = states[index];
      if (state.strokes.length <= state.undoFloor) return;
      state.strokes.pop();
      mask = replayMask(pixels.width, pixels.height, state.strokes);
      syncControls();
      scheduleDraw();
      signal("change");
    });

    byId("reset").addEventListener("click", () => {
      if (index < 0) return;
      stopDrawing();
      const state = states[index];
      state.settings = { ...defaults };
      state.strokes = [];
      state.undoFloor = 0;
      state.radius = initialRadius;
      mask.fill(0);
      tool = "view";
      selectMode("print");
      signal("change");
    });

    photos.forEach((photo, i) => {
      const button = document.createElement("button");
      button.className = "negative-card";
      button.type = "button";
      const thumb = document.createElement("span");
      thumb.className = "negative-thumb";
      const image = document.createElement("img");
      image.alt = "";
      image.src = photo.src;
      image.draggable = false;
      thumb.append(image);
      const meta = document.createElement("span");
      meta.className = "negative-meta";
      const number = document.createElement("small");
      number.className = "negative-number";
      number.textContent = "NEG. " + twoDigits(i + 1);
      const title = document.createElement("strong");
      title.textContent = photo.title;
      const info = document.createElement("span");
      info.textContent = photo.year + " / " + photo.author;
      meta.append(number, title, info);
      button.append(thumb, meta);
      button.addEventListener("click", () => selectPhoto(i));
      cards.push(button);
      negatives.append(button);
    });

    offsets.forEach((_, i) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "strip-value";
      button.addEventListener("click", () => useTrial(i));
      stripButtons.push(button);
      stripValues.append(button);
    });

    exportPrint = async () => {
      if (!pendingLoad && index < 0) await ready;
      while (pendingLoad) {
        const error = await pendingLoad.result;
        if (error) throw error;
      }
      if (index < 0) throw new Error("没有可导出的底片。");
      const state = states[index];
      const image = state.image;
      const { title, author, year } = photos[index];
      const settings = { ...state.settings };
      const width = image.naturalWidth, height = image.naturalHeight;
      const source = readImage(image, width, height);
      const localMask = state.strokes.length ? replayMask(width, height, state.strokes) : null;
      const print = document.createElement("canvas");
      print.width = width;
      print.height = height;
      print.getContext("2d").putImageData(engine.processPixels(source, settings, localMask, "print"), 0, 0);
      return { canvas: print, title, author, year, ...settings };
    };

    syncControls();
    if (!engine || !photos.length) {
      message.textContent = "底片或冲印组件未能载入，请重新打开暗房。";
      failReadiness(message.textContent);
      return;
    }
    if (window.ResizeObserver) new ResizeObserver(() => preparePreview()).observe(paper.parentElement);
    window.addEventListener("resize", () => preparePreview());
    selectPhoto(0);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize, { once: true });
  else initialize();
})();
