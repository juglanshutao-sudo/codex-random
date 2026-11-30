(() => {
  "use strict";

  const $ = id => document.getElementById(id);
  const english = {
    houndstooth: "Houndstooth", "pine-tartan": "Pine Tartan",
    chevron: "Chevron Twill", "basket-check": "Sea Salt Check"
  };
  let storage;
  try { storage = window.localStorage; } catch { storage = null; }
  const book = Workbook.create(Loom, storage);
  const getDraft = () => book.draft;
  const zooms = [1, 2, 4];
  let zoomIndex = 0;
  let face = "front";
  let frame = 0;
  let statusTimer;
  const thumbnails = new Map();

  function announce(message, duration = 3500) {
    clearTimeout(statusTimer);
    $("status").textContent = message;
    statusTimer = setTimeout(() => { $("status").textContent = ""; }, duration);
  }

  function edit(draft) {
    if (book.edit(draft)) refresh();
  }

  const editor = DraftEditor.mount($("draft-editor"), { getDraft, onChange: edit });
  const yarns = YarnEditor.mount($("yarn-editor"), { getDraft, onChange: edit });

  const inverse = InverseEditor.mount($("inverse-dialog"), {
    getDraft,
    onSave(draft) {
      book.addGenerated(draft);
      face = "front";
      zoomIndex = 0;
      refresh();
      announce("已生成并保存「" + draft.name + "」");
    }
  });
  $("open-inverse").addEventListener("click", () => inverse.open());
  $("edit-crossings").addEventListener("click", () => inverse.open());

  function renderCloth() {
    frame = 0;
    const canvas = $("cloth");
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (width < 1 || height < 1) return;
    const scale = Math.min(1.75, window.devicePixelRatio || 1, 1280 / width);
    const pixels = Math.round(width * scale), rows = Math.round(height * scale);
    if (canvas.width !== pixels) canvas.width = pixels;
    if (canvas.height !== rows) canvas.height = rows;
    Textile.render(canvas, book.draft, { face, zoom: zooms[zoomIndex], fringe: true });
  }

  function scheduleCloth() {
    if (!frame) frame = requestAnimationFrame(renderCloth);
  }

  function refreshView() {
    $("magnification").value = zooms[zoomIndex] + "×";
    $("zoom-in").disabled = zoomIndex === zooms.length - 1;
    $("zoom-out").disabled = zoomIndex === 0;
    $("faces").querySelectorAll("button").forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.face === face));
    });
    $("cloth").setAttribute("aria-label", book.draft.name + "布样，" + (face === "front" ? "正面" : "反面") + "，" + zooms[zoomIndex] + " 倍");
    scheduleCloth();
    updatePocket();
  }

  function checkIcon() {
    const ns = "http://www.w3.org/2000/svg";
    const icon = document.createElementNS(ns, "svg");
    icon.setAttribute("class", "ico");
    icon.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(ns, "use");
    use.setAttribute("href", "#icon-check");
    icon.append(use);
    return icon;
  }

  function createSampleRow(entry) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "catalog-item";
    const thumb = document.createElement("canvas");
    thumb.width = 182;
    thumb.height = 108;
    thumb.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    const name = document.createElement("b");
    const secondary = document.createElement("small");
    text.append(name, secondary);
    button.append(thumb, text, checkIcon());
    button.addEventListener("click", () => {
      if (entry.id === book.currentId) return;
      book.select(entry.id);
      refresh();
    });
    $("catalog").append(button);
    return { button, thumb, name, secondary, signature: "" };
  }

  function refreshCatalog(entries) {
    $("count").textContent = String(entries.length).padStart(2, "0") + " 款";
    for (const entry of entries) {
      if (!thumbnails.has(entry.id)) thumbnails.set(entry.id, createSampleRow(entry));
      const row = thumbnails.get(entry.id);
      row.button.setAttribute("aria-pressed", String(entry.id === book.currentId));
      row.button.setAttribute("aria-label", entry.name + (entry.modified ? "，已修改" : ""));
      row.button.title = entry.description;
      row.name.textContent = entry.name;
      if (entry.modified) {
        const modified = document.createElement("span");
        modified.className = "modified";
        modified.textContent = "已改";
        row.name.append(modified);
      }
      row.secondary.textContent = english[entry.id] || (entry.parallel ? "跨页保留" : entry.generated ? "反推织样" : "WIF 导入");
      row.secondary.lang = english[entry.id] ? "en" : "zh-CN";
      const signature = JSON.stringify(entry.draft);
      if (row.signature !== signature) {
        Textile.render(row.thumb, entry.draft, { face: "front", zoom: 2, fringe: false });
        row.signature = signature;
      }
    }
  }

  function renderCrossings(draft) {
    const canvas = $("crossings");
    const ends = draft.threading.length, picks = draft.treadling.length;
    const cell = 12;
    canvas.width = ends * cell;
    canvas.height = picks * cell;
    canvas.style.width = Math.min(140, ends * cell, 140 * ends / picks) + "px";
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#c7c8bd";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < picks; y++) {
      for (let x = 0; x < ends; x++) {
        ctx.fillStyle = Loom.warpOnTop(draft, x, y) ? "#334039" : "#faf9f4";
        ctx.fillRect(x * cell + 1, y * cell + 1, cell - 1, cell - 1);
      }
    }
    canvas.setAttribute("aria-label", draft.name + "正面交织图，" + ends + " 经 × " + picks + " 纬");
  }

  function updatePocket() {
    const pocket = $("pocket-preview");
    const show = window.matchMedia("(max-width: 660px)").matches &&
      $("cloth").closest(".stage").getBoundingClientRect().bottom < 0;
    pocket.hidden = !show;
    if (show) {
      $("pocket-name").textContent = book.draft.name;
      Textile.render($("pocket-cloth"), book.draft, { face, zoom: zooms[zoomIndex], fringe: false });
    }
  }

  function refresh() {
    const entries = book.entries;
    const index = entries.findIndex(entry => entry.id === book.currentId);
    const active = entries[index], draft = active.draft;
    const floats = Loom.analyzeFloats(draft);
    const floatText = n => Number.isFinite(n) ? n + " 根" : "∞";
    $("sample-name").textContent = active.name;
    $("sample-en").textContent = english[active.id] || "";
    $("spec-code").textContent = "SWATCH / " + String(index + 1).padStart(2, "0");
    const minimum = InverseLoom.analyze(InverseLoom.fromDraft(draft));
    $("min-loom").textContent = minimum.shafts + " 综 · " + minimum.treadles + " 踏";
    $("repeat").textContent = draft.threading.length + " 经 × " + draft.treadling.length + " 纬";
    $("float-warp").textContent = floatText(floats.warp);
    $("float-weft").textContent = floatText(floats.weft);
    $("undo").disabled = !book.canUndo;
    $("redo").disabled = !book.canRedo;
    $("reset").disabled = !book.canReset;
    $("saved").textContent = book.storageFailed ? "浏览器存档不可用，可导出 WIF 保存" : "织样保存在此浏览器";
    renderCrossings(draft);
    refreshCatalog(entries);
    editor.render();
    yarns.render();
    refreshView();
  }

  function moveHistory(action) {
    if (!book[action]()) return;
    refresh();
    announce(action === "undo" ? "已撤销上一步" : "已重做");
  }

  $("undo").addEventListener("click", () => moveHistory("undo"));
  $("redo").addEventListener("click", () => moveHistory("redo"));
  $("reset").addEventListener("click", () => {
    if (book.reset()) { refresh(); announce("已还原这块织样，可撤销"); }
  });
  document.addEventListener("keydown", event => {
    if (!(event.ctrlKey || event.metaKey) || event.altKey || document.querySelector("dialog[open]")) return;
    if (event.target.closest?.("input,textarea,select,[contenteditable=true]")) return;
    const key = event.key.toLowerCase();
    if (key !== "z" && key !== "y") return;
    const action = key === "y" || event.shiftKey ? "redo" : "undo";
    if (action === "undo" ? book.canUndo : book.canRedo) {
      event.preventDefault();
      moveHistory(action);
    }
  });

  $("faces").addEventListener("click", event => {
    const choice = event.target.closest("button[data-face]");
    if (!choice) return;
    face = choice.dataset.face;
    refreshView();
  });
  $("zoom-out").addEventListener("click", () => { zoomIndex = Math.max(0, zoomIndex - 1); refreshView(); });
  $("zoom-in").addEventListener("click", () => { zoomIndex = Math.min(zooms.length - 1, zoomIndex + 1); refreshView(); });
  $("jump-editor").addEventListener("click", () => {
    $("design-title").scrollIntoView({ block: "start" });
    editor.focus();
  });

  $("manual").addEventListener("click", () => $("guide-dialog").showModal());
  $("export-sample").addEventListener("click", () => {
    $("export-summary").textContent = book.draft.name + " · " + $("repeat").textContent;
    $("export-dialog").showModal();
  });
  [$("guide-dialog"), $("export-dialog")].forEach(dialog => {
    dialog.querySelector(".dismiss").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => {
      if (event.target !== dialog) return;
      const bounds = dialog.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
    });
  });

  $("import-wif").addEventListener("click", () => $("file").click());
  $("file").addEventListener("change", async () => {
    const file = $("file").files[0];
    if (!file) return;
    try {
      if (file.size > 262144) throw new Error("请选择 256 KB 以内的 WIF 文件。");
      const draft = Loom.fromWif(await file.text());
      book.addImported(draft);
      face = "front";
      zoomIndex = 0;
      refresh();
      thumbnails.get(book.currentId).button.scrollIntoView({ block: "nearest" });
      announce("已导入「" + draft.name + "」");
    } catch (error) {
      announce("导入失败。" + error.message, 7000);
    } finally {
      $("file").value = "";
    }
  });

  function download(blob, name) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name.replace(/[<>:"/\\|?*]/g, "_");
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  $("save-wif").addEventListener("click", () => {
    const draft = book.draft;
    const wif = new Blob([Loom.toWif(draft)], { type: "text/plain;charset=utf-8" });
    download(wif, draft.name + ".wif");
    $("export-dialog").close();
    announce("已生成 WIF 织造文件");
  });
  $("save-png").addEventListener("click", async () => {
    const draft = book.draft, selectedFace = face, zoom = zooms[zoomIndex];
    const trigger = $("save-png");
    trigger.disabled = true;
    $("export-summary").textContent = "正在生成布样图像…";
    try {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const canvas = document.createElement("canvas");
      canvas.width = 2200;
      canvas.height = Math.round(canvas.width * $("cloth").clientHeight / $("cloth").clientWidth);
      Textile.render(canvas, draft, { face: selectedFace, zoom, fringe: true });
      const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
      if (!blob) throw new Error("图像生成失败");
      download(blob, draft.name + "-" + (selectedFace === "front" ? "正面" : "反面") + "-" + zoom + "x.png");
      $("export-dialog").close();
      announce("已生成 PNG 布样图像");
    } catch {
      $("export-summary").textContent = "图像生成失败，请重试。";
    } finally {
      trigger.disabled = false;
    }
  });

  const stage = $("cloth").closest(".stage");
  $("pocket-preview").addEventListener("click", () => {
    stage.scrollIntoView({ block: "center" });
    $("faces").querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
  });
  if (window.IntersectionObserver) {
    new IntersectionObserver(updatePocket).observe(stage);
  } else {
    window.addEventListener("scroll", updatePocket, { passive: true });
  }
  window.matchMedia("(max-width: 660px)").addEventListener("change", updatePocket);
  refresh();
  if (window.ResizeObserver) new ResizeObserver(scheduleCloth).observe($("cloth").parentElement);
  else window.addEventListener("resize", scheduleCloth);
})();
