(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const levels = window.LightPostLevels;
  const engine = window.LightPostEngine;
  const key = "light-post.dispatch.v1";
  const pad = (number) => String(number).padStart(2, "0");
  const glyphs = {
    manual: '<path d="M4 4.5h6c1.3 0 2 .6 2 1.5 0-.9.7-1.5 2-1.5h6v14h-6c-1.3 0-2 .6-2 1.5 0-.9-.7-1.5-2-1.5H4zM12 6v13"/>',
    undo: '<path d="M8 5 3.5 9.5 8 14M4 9.5h9a6 6 0 0 1 0 12" transform="translate(0 -2)"/>',
    reset: '<path d="M4 5v5h5M4.6 9.4a8 8 0 1 1-.2 5.4"/>',
    hint: '<path d="M9 16c0-2.5-3-3.1-3-7a6 6 0 0 1 12 0c0 3.9-3 4.5-3 7zM9.5 19h5M11 22h2"/>',
    send: '<rect x="2.5" y="4.5" width="19" height="15" rx=".5"/><path d="m3 5 9 8 9-8M3 19l6.5-7M21 19l-6.5-7"/>',
    close: '<path d="m5 5 14 14M19 5 5 19"/>',
    download: '<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/>',
    check: '<path d="m4 12 5 5L20 6"/>',
  };
  function icon(name) {
    return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + glyphs[name] + '</svg>';
  }
  document.querySelectorAll("[data-icon]").forEach((node) => { node.innerHTML = icon(node.dataset.icon); });

  // Reconstruct orientations from moves so undo, counters and saved progress always agree.
  function rotatable(tile) {
    return tile && !tile.fixed && (tile.type === "mirror" || tile.type === "splitter");
  }
  function orientations(level, history) {
    const result = {};
    for (const index of history) result[index] = 1 - (result[index] ?? level.tiles[index].orientation);
    return result;
  }
  function readProgress() {
    let data;
    try { data = JSON.parse(localStorage.getItem(key)); } catch { /* Storage is optional. */ }
    const progress = { current: 0, runs: {}, best: {} };
    if (!data || typeof data !== "object") return progress;
    if (Number.isInteger(data.current) && levels[data.current]) progress.current = data.current;
    for (const level of levels) {
      const best = data.best?.[level.id];
      if (Number.isSafeInteger(best) && best >= level.par) progress.best[level.id] = best;
      const run = data.runs?.[level.id];
      if (!run || !Array.isArray(run.history)) continue;
      const history = run.history.filter((i) => Number.isInteger(i) && rotatable(level.tiles[i]));
      const delivered = run.delivered === true && progress.best[level.id] !== undefined
        && engine.trace(level, orientations(level, history)).solved;
      progress.runs[level.id] = { history, delivered };
    }
    return progress;
  }

  const state = readProgress();
  let level, run, rotations, result;
  let hintIndex = null;
  let view = "";
  let albumFocus = false;
  let storageAvailable = true;
  const board = window.LightBoard.mount($("board"), rotate);
  function save() {
    try { localStorage.setItem(key, JSON.stringify(state)); }
    catch { storageAvailable = false; }
  }
  function cancelMark(delivered, n) {
    const rings = '<circle cx="40" cy="40" r="35" fill="none" stroke-width="2"/><circle cx="40" cy="40" r="30.5" fill="none" stroke-width="1"/>';
    const waves = [25,32,39,46,53].map(y => '<path d="M70 '+y+'c13-7 17 7 30 0s16 2 22-1" fill="none" stroke-width="1.3"/>').join("");
    return '<svg viewBox="0 0 123 81" aria-hidden="true" stroke="currentColor" opacity=".85">' + waves + rings +
      '<g fill="currentColor" stroke="none" font-family="sans-serif" text-anchor="middle" font-weight="700">' +
      '<text x="40" y="29" font-size="7.6" letter-spacing="1">LIGHT POST</text><text x="40" y="46" font-size="14">' +
      (delivered ? '妥投' : '夜邮') + '</text><text x="40" y="59" font-family="monospace" font-size="7.3" letter-spacing="1">LP·' + pad(n) + '</text></g></svg>';
  }
  function updateCounter() {
    const count = Object.keys(state.best).length;
    $("total-done").textContent = pad(count);
    $("ticks").innerHTML = levels.map(item => '<i class="' + (state.best[item.id] !== undefined ? "done" : "") + '"></i>').join("");
  }
  function setStatus(message) { $("feedback").textContent = message; }
  function renderRun(message = "") {
    rotations = orientations(level, run.history);
    result = engine.trace(level, rotations);
    board.render(level, rotations, result, { hint: hintIndex, delivered: run.delivered });
    const total = level.tiles.filter(tile => tile.type === "receiver").length;
    $("targets").textContent = result.lit.length + " / " + total;
    $("moves").textContent = pad(run.history.length);
    $("undo").disabled = run.delivered || run.history.length === 0;
    $("reset").disabled = run.history.length === 0;
    $("hint").disabled = result.solved || run.delivered;
    $("signal-text").textContent = run.delivered ? "投递完成" : result.solved ? "邮路接通" : "光源接通";
    $("dispatch").classList.toggle("next", run.delivered);
    document.querySelector(".waybill").classList.toggle("delivered", run.delivered);
    $("dispatch").querySelector("[data-icon]").innerHTML = icon(run.delivered ? "check" : "send");
    $("dispatch-label").textContent = run.delivered ? (state.current === levels.length-1 ? "查看集邮册" : "领取下一封") : "投递光信";
    $("cancel-art").innerHTML = cancelMark(run.delivered, state.current+1);
    let status = message;
    if (!status && run.delivered) status = "已盖妥投戳。个人最佳 " + state.best[level.id] + " 次。";
    else if (!status && result.solved) status = "全线接通，可以投递了。";
    if (!storageAvailable) status += " 当前浏览器仅能保留本次游戏进度。";
    setStatus(status);
  }
  function loadLevel(index) {
    state.current = index;
    level = levels[index];
    run = state.runs[level.id] ??= { history: [], delivered: false };
    hintIndex = null;
    $("bill-title").textContent = level.name;
    $("bill-en").textContent = level.en;
    $("bill-number").textContent = "NO. " + String(index+1).padStart(3,"0");
    $("grid-id").textContent = "LP / " + pad(index+1);
    $("letter").textContent = level.note;
    $("stamp-art").innerHTML = window.PostArt.stamp(index);
    renderRun();
  }
  function rotate(index) {
    if (run.delivered || !rotatable(level.tiles[index])) return;
    run.history.push(index);
    hintIndex = null;
    save();
    renderRun();
  }
  $("undo").onclick = () => {
    if (!run.history.length || run.delivered) return;
    run.history.pop();
    hintIndex = null;
    save();
    renderRun("已撤销上次转动。");
  };
  $("reset").onclick = () => {
    run.history = [];
    run.delivered = false;
    hintIndex = null;
    save();
    renderRun("已恢复这份路单的初始光路。");
  };
  $("hint").onclick = () => {
    hintIndex = engine.findHint(level, rotations);
    if (hintIndex === null) return;
    const tile = level.tiles[hintIndex];
    const cell = String.fromCharCode(65 + tile.x) + pad(tile.y+1);
    renderRun("试着转动 " + cell + " 的" + (tile.type === "splitter" ? "分光镜" : "镜片") + "。");
    board.highlight(hintIndex);
  };
  $("dispatch").onclick = () => {
    if (run.delivered) {
      if (state.current === levels.length - 1) goTo("album");
      else { loadLevel(state.current + 1); save(); window.scrollTo(0, 0); }
      return;
    }
    if (!result.solved) {
      setStatus("尚有收件窗未接通。沿亮线检查镜片，或使用路线提示。");
      return;
    }
    run.delivered = true;
    const best = state.best[level.id] ?? Infinity;
    state.best[level.id] = Math.min(best, run.history.length);
    save();
    updateCounter();
    renderRun();
  };

  function showAlbum() {
    const grid = $("album-grid");
    grid.replaceChildren();
    $("print-sheet").disabled = Object.keys(state.best).length === 0;
    levels.forEach((entry, index) => {
      const best = state.best[entry.id];
      const button = document.createElement("button");
      button.className = "album-entry" + (best !== undefined ? " earned" : "");
      button.setAttribute("aria-label", "打开" + entry.name + "路单，" + (best !== undefined ? "已集邮" : "待投递"));
      button.innerHTML = '<span class="album-meta"><span>LP / '+pad(index+1)+'</span><span>'+(best !== undefined ? "已集邮" : "待投递")+'</span></span>' +
        '<span class="album-pic" aria-hidden="true">'+window.PostArt.stamp(index)+(best !== undefined ? '<span class="album-cancel">'+cancelMark(true,index+1)+'</span>' : '')+'</span><span class="album-title">'+entry.name+'</span>' +
        '<span class="record">' + (best !== undefined ? "最佳 "+best+" 次 · " : "") + '最短 '+ entry.par +' 次</span>';
      button.onclick = () => { loadLevel(index); save(); goTo("desk"); };
      grid.append(button);
    });
  }
  function saveStampSheet() {
    const count = Object.keys(state.best).length;
    if (!count) return;
    // Nest the original vector engravings so print and zoom retain the linework.
    const ns = "http://www.w3.org/2000/svg";
    const sheet = document.createElementNS(ns, "svg");
    sheet.setAttribute("viewBox", "0 0 1120 620");
    sheet.setAttribute("width", "1120");
    sheet.setAttribute("height", "620");
    sheet.innerHTML = '<title>折光邮局 · 夜班邮票小版张</title><rect width="1120" height="620" fill="#f4f0e6"/>' +
      '<g fill="#192f3b"><text x="42" y="66" font-size="38" font-family="serif" font-weight="bold">折光邮局</text>' +
      '<text x="1078" y="60" text-anchor="end" font-size="19" font-family="monospace">LIGHT POST / '+pad(count)+' OF 08</text></g>' +
      '<path d="M42 89h1036M42 575h1036" stroke="#8f9185"/>';
    levels.forEach((entry,index) => {
      const x = 42 + (index%4)*263, y = 106 + Math.floor(index/4)*228;
      const group = document.createElementNS(ns,"g");
      group.setAttribute("transform","translate("+x+" "+y+")");
      const best = state.best[entry.id];
      if (best !== undefined) {
        group.innerHTML = window.PostArt.stamp(index);
        const engraving = group.firstElementChild;
        engraving.removeAttribute("style");
        engraving.setAttribute("width", "232");
        engraving.setAttribute("height", "175");
      } else {
        group.innerHTML = '<rect x="4" y="3" width="224" height="168" fill="none" stroke="#9c9e8d" stroke-dasharray="4 5"/>' +
          '<text x="116" y="95" text-anchor="middle" fill="#6b716b" font-family="monospace" font-size="20">LP / '+pad(index+1)+'</text>';
      }
      const caption = document.createElementNS(ns,"text");
      caption.setAttribute("x","116");
      caption.setAttribute("y","201");
      caption.setAttribute("text-anchor","middle");
      caption.setAttribute("font-size","16");
      caption.setAttribute("fill","#263e47");
      caption.textContent = entry.name + (best !== undefined ? " · "+ best +" 次妥投" : " · 待投递");
      group.append(caption);
      sheet.append(group);
    });
    const xml = new XMLSerializer().serializeToString(sheet);
    const url = URL.createObjectURL(new Blob([xml], {type:"image/svg+xml;charset=utf-8"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "折光邮局-夜班邮票-"+pad(count)+".svg";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  $("print-sheet").onclick = saveStampSheet;
  function setView(name) {
    const album = name === "album";
    if (view === name) return;
    view = name;
    $("page-title").textContent = album ? "集邮册" : "折光邮局";
    $("shift").hidden = album;
    $("subtitle").textContent = album ? "翻开一份路单，投递成功后为邮票盖上妥投戳。" : "转动镜片，让光沿着邮路抵达收件窗口。";
    $("desk-view").hidden = album;
    $("album-view").hidden = !album;
    for (const tab of ["desk", "album"]) {
      const node = $("nav-"+tab);
      if (tab === name) node.setAttribute("aria-current", "page");
      else node.removeAttribute("aria-current");
    }
    if (album) showAlbum();
    document.title = album ? "集邮册 · 折光邮局" : "折光邮局 · Light Post";
    window.scrollTo(0,0);
    if (albumFocus) { $("nav-"+name).focus({preventScroll:true}); albumFocus = false; }
  }
  function goTo(name) {
    if (view === name) return;
    albumFocus = true;
    if (location.hash !== "#"+name) location.hash = name;
    setView(name);
  }
  window.addEventListener("hashchange", () => setView(location.hash === "#album" ? "album" : "desk"));
  $("nav-desk").onclick = () => goTo("desk");
  $("nav-album").onclick = () => goTo("album");
  $("brand").onclick = (event) => { event.preventDefault(); goTo("desk"); };
  $("help").onclick = () => $("handbook").showModal();
  $("close-help").onclick = $("help-ok").onclick = () => $("handbook").close();
  $("handbook").addEventListener("click", (event) => {
    if (event.target !== $("handbook")) return;
    const r = $("handbook").getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) $("handbook").close();
  });
  updateCounter();
  loadLevel(state.current);
  setView(location.hash === "#album" ? "album" : "desk");
})();
