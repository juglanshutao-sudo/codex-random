(() => {
  "use strict";

  const get = id => document.getElementById(id);
  const storageKey = "foldroom.draft.v1";
  const title = get("title");
  const body = get("body");
  const motif = get("motif");
  const stagePage = get("stage-page");
  const thumbnails = [];
  const sheetCells = [];
  const masters = [];
  const numbers = n => String(n).padStart(2, "0");
  const labelFor = index => index === 0 ? "封面" : index === 7 ? "封底" : "内页";
  let book = FoldModel.defaults();
  let current = 0;
  let previousSave = null;
  let unreadableDraft = false;
  let frame = 0;
  const dirty = new Set();

  function status(message, error = false) {
    const node = get("save-status");
    node.querySelector("span").textContent = message;
    node.toggleAttribute("data-error", error);
  }

  function notify(message, error = false) {
    const node = get("notice");
    node.textContent = message;
    node.hidden = !message;
    node.classList.toggle("error", error);
  }

  function save() {
    try {
      if (unreadableDraft || localStorage.getItem(storageKey) !== previousSave) {
        status("请备份此窗口", true);
        const guidance = unreadableDraft
          ? "浏览器中的旧稿暂时无法读取。先备份此稿，再用「导入草稿」恢复希望保留的版本。"
          : "此窗口的修改尚未存入浏览器。请先备份此稿，再刷新载入浏览器中的版本。";
        notify(guidance, true);
        return;
      }
      const nextSave = JSON.stringify({book, current});
      localStorage.setItem(storageKey, nextSave);
      previousSave = nextSave;
      status("已存到此浏览器");
    } catch {
      status("请备份草稿", true);
      notify("浏览器未能保存。可用「备份草稿」下载这一册。", true);
    }
  }

  function restore() {
    try {
      const raw = localStorage.getItem(storageKey);
      previousSave = raw;
      if (raw === null) {
        status("样刊已就绪");
        return;
      }
      const stored = JSON.parse(raw);
      if (!FoldModel.valid(stored.book)) throw new Error("invalid draft");
      book = stored.book;
      current = Number.isInteger(stored.current) && stored.current >= 0 && stored.current < 8 ? stored.current : 0;
      status("已载入本地草稿");
    } catch {
      unreadableDraft = true;
      status("已打开样刊", true);
      notify("本地草稿暂时无法读取。可从 JSON 备份恢复。", true);
    }
  }

  function canvas(width, height) {
    const node = document.createElement("canvas");
    node.width = width;
    node.height = height;
    return node;
  }

  function copyArt(source, target) {
    const ctx = target.getContext("2d");
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(source, 0, 0, target.width, target.height);
  }

  function createViews() {
    for (let i = 0; i < 8; i++) {
      const button = document.createElement("button");
      button.className = "thumb";
      const art = canvas(112, 158);
      art.setAttribute("aria-hidden", "true");
      const number = document.createElement("span");
      number.className = "thumb-number";
      number.textContent = numbers(i + 1);
      button.append(art, number);
      button.addEventListener("click", () => choose(i));
      get("strip").append(button);
      thumbnails[i] = {button, art};
    }
    const printCells = [];
    for (const [position, {page, rotation}] of FoldModel.cells().entries()) {
      const index = page - 1;
      const cell = document.createElement("button");
      cell.className = "cell";
      cell.dataset.rotation = rotation;
      const art = canvas(272, 384);
      art.setAttribute("aria-hidden", "true");
      cell.append(art);
      cell.addEventListener("click", () => {
        choose(index);
        title.focus({preventScroll: true});
      });
      get("sheet").append(cell);
      sheetCells[index] = {cell, art};

      const printed = document.createElement("div");
      printed.className = "cell";
      printed.dataset.rotation = rotation;
      const master = canvas(640, 904);
      printed.append(master);
      printed.style.gridRow = 1 + Math.floor(position / 4);
      printed.style.gridColumn = 1 + position % 4;
      printCells[index] = printed;
      masters[index] = master;
    }
    // Keep the PDF's tagged figures in reading order while the grid imposes the sheet.
    get("print-sheet").append(...printCells);
  }

  function paint(index) {
    const page = book.pages[index];
    const master = masters[index];
    FoldPage.paint(master, page, index);
    copyArt(master, thumbnails[index].art);
    copyArt(master, sheetCells[index].art);
    const description = "第 " + (index + 1) + " 页，" + labelFor(index) + "，" + (page.title || "无标题");
    thumbnails[index].button.setAttribute("aria-label", description);
    sheetCells[index].cell.setAttribute("aria-label", "编辑" + description);
    if (index === current) showPage();
  }

  function showPage() {
    copyArt(masters[current], stagePage);
    const page = book.pages[current];
    stagePage.setAttribute("role", "img");
    stagePage.setAttribute("aria-label", [labelFor(current), page.title, page.body, motif.selectedOptions[0]?.text].filter(Boolean).join("，"));
  }

  function flush() {
    cancelAnimationFrame(frame);
    frame = 0;
    for (const index of dirty) paint(index);
    dirty.clear();
  }

  function updateCounters() {
    get("title-count").textContent = title.value.length + " / 24";
    get("body-count").textContent = body.value.length + " / 100";
  }

  function refreshControls() {
    const page = book.pages[current];
    title.value = page.title;
    body.value = page.body;
    motif.value = page.motif;
    document.querySelector('input[name="theme"][value="' + page.theme + '"]').checked = true;
    updateCounters();
    get("page-heading").textContent = current === 0 || current === 7 ? "编辑" + labelFor(current) : "编辑第 " + (current + 1) + " 页";
    get("previous").disabled = current === 0;
    get("next").disabled = current === 7;
    for (let i = 0; i < thumbnails.length; i++) {
      if (i === current) thumbnails[i].button.setAttribute("aria-current", "true");
      else thumbnails[i].button.removeAttribute("aria-current");
    }
  }

  function setMode(sheet) {
    get("book-object").hidden = sheet;
    get("sheet").hidden = !sheet;
    get("read-tab").setAttribute("aria-pressed", String(!sheet));
    get("sheet-tab").setAttribute("aria-pressed", String(sheet));
    get("stage-label").textContent = sheet ? "A4  /  PRINT SHEET" : "P. " + numbers(current + 1) + "  /  08";
    get("stage-scale").textContent = sheet ? "297 × 210 mm" : "74.25 × 105 mm";
    get("sheet-hint").textContent = sheet ? "中央虚线为剪口，点选版面可编辑" : "选择缩略图切换书页";
  }

  function choose(index) {
    if (index < 0 || index > 7) return;
    flush();
    current = index;
    refreshControls();
    showPage();
    setMode(false);
    rememberPosition();
  }

  function rememberPosition() {
    try { sessionStorage.setItem(storageKey + ".page", String(current)); }
    catch { /* Browsing works even when storage is unavailable. */ }
  }

  function updatePage(event) {
    const field = event.target;
    if (field === title) title.value = title.value.replace(/[\u2028\u2029]/g, " ");
    const key = field.name === "theme" ? "theme" : field.id;
    book.pages[current][key] = field.value;
    updateCounters();
    dirty.add(current);
    if (!frame) frame = requestAnimationFrame(flush);
    save();
  }

  function downloadDraft() {
    const blob = new Blob([JSON.stringify(book, null, 2) + "\n"], {type: "application/json"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    const safeTitle = book.pages[0].title.replace(/[^\p{L}\p{N}_-]+/gu, "-").replace(/^-+|-+$/g, "");
    link.download = (safeTitle || "foldroom") + ".foldroom.json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    notify("已生成这一册的 JSON 备份。");
  }

  async function importDraft(event) {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file) return;
    let candidate;
    try {
      if (file.size > 64 * 1024) throw new Error("oversized");
      candidate = JSON.parse(await file.text());
      if (!FoldModel.valid(candidate)) throw new Error("invalid");
    } catch {
      notify("导入失败。请选择褶页导出的八页 JSON 草稿；当前书稿仍可继续编辑。", true);
      return;
    }
    if (!window.confirm("用《" + (candidate.pages[0].title || "无标题") + "》替换当前八页书稿？")) return;
    flush();
    book = candidate;
    // An explicit replacement can recover from a damaged or superseded snapshot.
    try {
      previousSave = localStorage.getItem(storageKey);
      unreadableDraft = false;
    } catch { /* save() reports blocked storage and preserves the in-memory book. */ }
    current = 0;
    rememberPosition();
    refreshControls();
    for (let i = 0; i < 8; i++) paint(i);
    setMode(false);
    notify("八页书稿已导入。");
    save();
  }

  restore();
  try {
    const position = sessionStorage.getItem(storageKey + ".page");
    if (position !== null && /^[0-7]$/.test(position)) current = Number(position);
  } catch { /* Fall back to the last edited page. */ }
  createViews();
  refreshControls();
  for (let i = 0; i < 8; i++) paint(i);
  setMode(false);
  title.addEventListener("input", updatePage);
  body.addEventListener("input", updatePage);
  motif.addEventListener("change", updatePage);
  for (const radio of document.querySelectorAll('input[name="theme"]')) radio.addEventListener("change", updatePage);
  get("previous").addEventListener("click", () => choose(current - 1));
  get("next").addEventListener("click", () => choose(current + 1));
  get("read-tab").addEventListener("click", () => setMode(false));
  get("sheet-tab").addEventListener("click", () => setMode(true));
  get("download").addEventListener("click", downloadDraft);
  get("import-open").addEventListener("click", () => get("import-file").click());
  get("import-file").addEventListener("change", importDraft);
  get("guide-open").addEventListener("click", () => get("guide").showModal());
  get("guide").querySelector("[data-close]").addEventListener("click", () => get("guide").close());
  get("print").addEventListener("click", () => { flush(); window.print(); });
  window.addEventListener("beforeprint", flush);
})();
