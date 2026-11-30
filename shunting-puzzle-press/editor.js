(() => {
  "use strict";

  const capacities = [5, 3, 3];
  const ids = [0, 1, 2, 3, 4, 5];
  const two = number => String(number).padStart(2, "0");
  const digits = row => row.map(car => car + 1).join("");
  const readRow = row => row === "0" ? [] : Array.from(row, digit => Number(digit) - 1);

  function shareCode(sidings, target) {
    const tracks = sidings.map(row => digits(row) || "0");
    return "NY-" + tracks.join(".") + "-" + digits(target);
  }

  function decode(code) {
    if (typeof code !== "string" || code.length > 18) return null;
    const match = /^NY-(0|[1-6]{1,5})\.(0|[1-6]{1,3})\.(0|[1-6]{1,3})-([1-6]{3,4})$/.exec(code);
    if (!match || match[0] !== code) return null;
    const initial = {head: [], sidings: match.slice(1, 4).map(readRow)};
    const target = readRow(match[4]);
    const engine = window.RailEngine;
    if (!engine.validState(initial) || new Set(target).size !== target.length) return null;
    const route = engine.solve(initial, target);
    return route && route.length ? {id: "custom-" + code, title: "自编班次", initial, target, par: route.length} : null;
  }

  const styles = `
    #editor {
      width:min(560px,calc(100% - 20px)); max-height:calc(100vh - 24px); max-height:calc(100dvh - 24px);
      overflow:auto; overscroll-behavior:contain; padding:0; box-sizing:border-box;
      border:1px solid #788478; border-top:5px solid #253934;
      color:#243630; background:#f8f4e8; box-shadow:0 18px 60px #13262244;
      font:14px/1.45 var(--sans,system-ui,sans-serif);
    }
    #editor * {box-sizing:border-box}
    #editor::backdrop {background:#172927aa}
    #editor .ye-sheet {padding:20px 24px}
    #editor .ye-titlebar,#editor .ye-heading,#editor .ye-actions,#editor .ye-inline {
      display:flex; gap:10px; align-items:center; justify-content:space-between;
    }
    #editor .ye-titlebar {align-items:flex-start; padding-bottom:12px; border-bottom:2px solid #374a40}
    #editor h2,#editor h3,#editor p {margin:0}
    #editor .ye-titlebar p {font:700 10px/1.3 var(--mono,monospace); color:#98422c; letter-spacing:.13em}
    #editor h2 {font-size:28px; line-height:1.3; margin-top:3px}
    #editor h3 {font-size:16px; line-height:1.4}
    #editor .ye-section {padding:14px 0; border-bottom:1px dashed #9e9d89}
    #editor .ye-aside,#editor .ye-help {color:#556258; font-size:12px}
    #editor .ye-help {margin:3px 0 8px}
    #editor button {background:#f8f4e8; color:#263a31; border:1px solid #919787; border-radius:2px; padding:4px 9px; font:inherit; cursor:pointer; min-height:34px}
    #editor button:hover:enabled {background:#e6e5d7}
    #editor button:disabled {opacity:.48; cursor:default}
    #editor :is(button,input,summary):focus-visible {outline:3px solid #a34a23; outline-offset:2px}
    #editor #ye-close {font-size:24px; line-height:1; width:36px; padding:0}
    #editor .ye-track {display:grid; grid-template-columns:65px minmax(0,1fr) auto; align-items:center; gap:8px; padding:6px 0; border-top:1px solid #d4d3c2}
    #editor .ye-track-label {font-weight:700; font-size:13px; white-space:nowrap}
    #editor .ye-track-label small {display:block; color:#687165; font:11px/1.2 var(--mono,monospace)}
    #editor .ye-cars {display:flex; flex-wrap:wrap; align-items:center; gap:4px; min-width:0}
    #editor .ye-car {font:700 14px/1 var(--mono,monospace); min-width:34px; padding:4px 5px; border-bottom:3px solid var(--stripe,#718074)}
    #editor .ye-car[aria-pressed="true"] {background:#2b4037; border-color:#2b4037; color:#fff}
    #editor [data-car="0"],#editor [data-add="0"],#editor [data-remove="0"] {--stripe:#9e503e}
    #editor [data-car="1"],#editor [data-add="1"],#editor [data-remove="1"] {--stripe:#6d8089}
    #editor [data-car="2"],#editor [data-add="2"],#editor [data-remove="2"] {--stripe:#bc9451}
    #editor [data-car="3"],#editor [data-add="3"],#editor [data-remove="3"] {--stripe:#678679}
    #editor [data-car="4"],#editor [data-add="4"],#editor [data-remove="4"] {--stripe:#8f6944}
    #editor [data-car="5"],#editor [data-add="5"],#editor [data-remove="5"] {--stripe:#788a98}
    #editor .ye-place,#editor #ye-clear {font-size:12px; white-space:nowrap}
    #editor .ye-empty {font-size:12px; color:#5a675c}
    #editor .ye-target {margin:8px 0; padding:7px; border:1px solid #bbbca6; background:#eeeada; min-height:49px}
    #editor .ye-options {display:flex; flex-wrap:wrap; align-items:center; gap:4px}
    #editor .ye-options small {margin-right:1px; font-size:12px; color:#556258}
    #editor .ye-options button:disabled {opacity:.45}
    #editor .ye-share {padding:12px 0; border-bottom:1px solid #b2b5a2}
    #editor .ye-share label,#editor summary {font-weight:650; font-size:13px}
    #editor .ye-inline {margin-top:5px; justify-content:flex-start}
    #editor input {min-width:0; flex:1; width:100%; min-height:35px; font:600 14px var(--mono,monospace); color:#263b31; background:#fffdf5; border:1px solid #a0a68e; padding:5px 8px; border-radius:1px}
    #editor [readonly] {background:#eeebdd}
    #editor details {margin-top:9px}
    #editor summary {width:fit-content; padding:4px 0; cursor:pointer; color:#87412c}
    #editor .ye-actions {padding-top:13px; flex-wrap:wrap}
    #editor .ye-actions p {font-weight:650; font-size:14px}
    #editor #ye-play {color:#fff; background:#9b402a; border-color:#9b402a; font-weight:700; min-height:39px; padding:6px 14px}
    #editor #ye-play:hover:enabled {background:#80311e}
    #editor #ye-message {font-size:12px; margin:5px 0 0; color:#7f3926; overflow-wrap:anywhere}
    #editor #ye-message:empty {display:none}
    @media (max-width:440px) {
      #editor .ye-sheet {padding:14px}
      #editor .ye-track {grid-template-columns:43px minmax(0,1fr) auto; gap:5px}
      #editor .ye-track-label {font-size:12px}
      #editor .ye-car {min-width:30px}
      #editor .ye-section {padding:11px 0}
      #editor .ye-place {padding:4px 5px}
      #editor .ye-actions {gap:6px}
    }
  `;

  const sheet = `
    <div class="ye-sheet">
      <div class="ye-titlebar"><div><p>DISPATCH WORKSHOP</p><h2 id="ye-title">自编班次</h2></div><button type="button" id="ye-close" aria-label="关闭班次编辑器" autofocus>×</button></div>
      <section class="ye-section" aria-labelledby="ye-layout-title">
        <div class="ye-heading"><h3 id="ye-layout-title">起始站场</h3><span class="ye-aside">道岔端 → 轨道深处</span></div>
        <p class="ye-help" id="ye-track-help" aria-live="polite"></p><div id="ye-tracks"></div>
      </section>
      <section class="ye-section" aria-labelledby="ye-target-title">
        <div class="ye-heading"><h3 id="ye-target-title">01 道发车顺序</h3><button type="button" id="ye-clear">清空目标</button></div>
        <p class="ye-help">从道岔端起依次选 3 或 4 节。点击已编入的车号可移除。</p>
        <div id="ye-target" class="ye-cars ye-target" role="group" aria-label="目标顺序"></div>
        <div id="ye-options" class="ye-options" role="group" aria-label="添加目标车厢"></div>
      </section>
      <div class="ye-share">
        <label for="ye-code">本班分享码</label>
        <div class="ye-inline"><input id="ye-code" readonly spellcheck="false" placeholder="有效班次将生成分享码"><button type="button" id="ye-copy">复制</button></div>
        <details><summary>导入分享码</summary><div class="ye-inline"><input id="ye-paste" aria-label="要导入的分享码" spellcheck="false" autocomplete="off" maxlength="64" placeholder="NY-23.14.56-123"><button type="button" id="ye-import">导入</button></div></details>
        <p id="ye-message" role="status" aria-live="polite"></p>
      </div>
      <div class="ye-actions"><p id="ye-status" role="status" aria-live="polite"></p><button type="button" id="ye-play">开始调度 →</button></div>
    </div>
  `;

  function open(currentJob, onPlay) {
    const dialog = document.getElementById("editor");
    if (!document.getElementById("ye-style")) {
      const style = document.createElement("style");
      style.id = "ye-style";
      style.textContent = styles;
      document.head.append(style);
    }
    dialog.setAttribute("aria-labelledby", "ye-title");
    dialog.innerHTML = sheet;
    const get = id => dialog.querySelector("#ye-" + id);
    const engine = window.RailEngine;
    const source = engine.validState(currentJob?.initial) && !currentJob.initial.head.length &&
      Array.isArray(currentJob.target) && currentJob.target.every(id => ids.includes(id)) ? currentJob : engine.levels[0];
    let sidings = source.initial.sidings.map(row => row.slice());
    let target = source.target.slice();
    let selected = null;
    let verified;

    function drawTracks() {
      get("track-help").textContent = selected === null ? "点选车厢，再点某道的「放末端」；选原道可调整顺序。" :
        "已选 " + two(selected + 1) + " 号车，请选择要放入的股道。";
      get("tracks").innerHTML = sidings.map((row, track) => {
        const nr = two(track + 1);
        const cards = row.map(car => `<button type="button" class="ye-car" data-car="${car}" aria-pressed="${selected === car}" aria-label="选择 ${nr} 道 ${two(car + 1)} 号车">${two(car + 1)}</button>`).join("");
        const allowed = selected !== null && (row.includes(selected) ? row.at(-1) !== selected : row.length < capacities[track]);
        return `<div class="ye-track"><span class="ye-track-label">${nr} 道<small>${row.length} / ${capacities[track]}</small></span>
          <div class="ye-cars" role="group" aria-label="${nr} 道车厢">${cards || '<span class="ye-empty">空道</span>'}</div>
          <button type="button" class="ye-place" data-track="${track}" aria-label="放到 ${nr} 道末端" ${allowed ? "" : "disabled"}>放末端</button></div>`;
      }).join("");
    }

    function drawTarget() {
      get("target").innerHTML = target.map((car, index) => `<button type="button" class="ye-car" data-remove="${car}" aria-label="移除第 ${index + 1} 节 ${two(car + 1)} 号车">${two(car + 1)}</button>`).join("") ||
        '<span class="ye-empty">从下方选择首节车厢</span>';
      get("options").innerHTML = '<small>添加车厢</small>' + ids.map(car => `<button type="button" class="ye-car" data-add="${car}" aria-label="添加 ${two(car + 1)} 号车" ${target.includes(car) || target.length >= 4 ? "disabled" : ""}>${two(car + 1)}</button>`).join("");
      get("clear").disabled = !target.length;
    }

    function validate() {
      const code = shareCode(sidings, target);
      verified = decode(code);
      get("code").value = verified ? code : "";
      get("copy").disabled = get("play").disabled = !verified;
      get("message").textContent = "";
      let status;
      if (verified) status = "最短 " + verified.par + " 步";
      else if (target.length < 3) status = "还需添加 " + (3 - target.length) + " 节目标车厢";
      else if (engine.solved({head: [], sidings}, target)) status = "起始站场已满足目标，请调整编组。";
      else status = "此班次无法发车，请调整编组。";
      get("status").textContent = status;
    }

    function focusControl(selector) {
      dialog.querySelector(selector)?.focus({preventScroll: true});
    }

    function loadCode() {
      const imported = decode(get("paste").value.trim());
      if (!imported) {
        get("message").textContent = "无法导入。请核对分享码及目标编组。";
        get("paste").focus();
        return;
      }
      sidings = imported.initial.sidings;
      target = imported.target;
      selected = null;
      drawTracks();
      drawTarget();
      validate();
      get("paste").value = "";
      get("message").textContent = "已导入班次，可继续编辑或开始调度。";
    }

    async function copyCode() {
      const field = get("code");
      const code = field.value;
      if (!code) return;
      try {
        await navigator.clipboard.writeText(code);
        if (field.isConnected && field.value === code) get("message").textContent = "已复制本班分享码。";
      } catch {
        if (!field.isConnected || field.value !== code) return;
        field.focus();
        field.select();
        get("message").textContent = "已选中分享码，可使用系统复制。";
      }
    }

    dialog.onclick = event => {
      const button = event.target.closest("button");
      if (!button || button.disabled) return;
      if (button.id === "ye-close") return dialog.close();
      if (button.id === "ye-play" && verified) {
        dialog.close();
        return onPlay(verified);
      }
      if (button.id === "ye-copy") return void copyCode();
      if (button.id === "ye-import") return loadCode();
      if (button.hasAttribute("data-car")) {
        const car = Number(button.dataset.car);
        selected = selected === car ? null : car;
        drawTracks();
        return focusControl('[data-car="' + car + '"]');
      }
      if (button.hasAttribute("data-track") && selected !== null) {
        const car = selected;
        const track = Number(button.dataset.track);
        sidings = sidings.map(row => row.filter(id => id !== car));
        sidings[track].push(car);
        selected = null;
        drawTracks();
        validate();
        return focusControl('[data-car="' + car + '"]');
      }
      let focusAfter;
      if (button.id === "ye-clear") {
        target = [];
        focusAfter = "[data-add]";
      } else if (button.hasAttribute("data-add")) {
        const car = Number(button.dataset.add);
        target.push(car);
        focusAfter = target.length === 4 ? '[data-remove="' + car + '"]' : "[data-add]:enabled";
      } else if (button.hasAttribute("data-remove")) {
        const car = Number(button.dataset.remove);
        target = target.filter(id => id !== car);
        focusAfter = '[data-add="' + car + '"]';
      } else return;
      drawTarget();
      validate();
      focusControl(focusAfter);
    };
    get("paste").onkeydown = event => {
      if (event.key === "Enter" && !event.isComposing) {
        event.preventDefault();
        loadCode();
      }
    };
    drawTracks();
    drawTarget();
    validate();
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
  }

  window.YardEditor = {open, decode};
})();
