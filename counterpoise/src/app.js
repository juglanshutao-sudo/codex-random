(() => {
  "use strict";

  const studies = MobileStudies;
  const model = MobileModel;
  const $ = id => document.getElementById(id);
  const ns = "http://www.w3.org/2000/svg";
  const key = "counterpoise.workbench.v1";
  const sessions = new Map();
  let current = 0;
  let active = studies[0].arms[0].id;
  let guides = true;
  let swapping = false;
  let firstSlot = null;
  let drag = null;
  let toastTimer;

  function load() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(key)); } catch { /* Storage is optional. */ }
    for (const s of studies) {
      let state = model.initial(s);
      const candidate = saved?.studies?.[s.id];
      if (candidate) {
        for (const arm of s.arms) state = model.setPivot(s, state, arm.id, candidate.pivots?.[arm.id]);
        const slots = Object.keys(state.leaves);
        const leaves = slots.map(id => candidate.leaves?.[id]);
        if (new Set(leaves).size === slots.length && leaves.every(id => slots.includes(id))) {
          state.leaves = Object.fromEntries(slots.map((id, i) => [id, leaves[i]]));
        }
      }
      sessions.set(s.id, state);
    }
    const index = studies.findIndex(s => s.id === saved?.current);
    current = Math.max(0, index);
    active = studies[current].arms[0].id;
    guides = saved?.guides !== false;
  }

  function save() {
    try { localStorage.setItem(key, JSON.stringify({ current: study().id, guides, studies: Object.fromEntries(sessions) })); }
    catch { /* The workbench remains usable when storage is disabled. */ }
  }

  function study() { return studies[current]; }
  function state() { return sessions.get(study().id); }
  function part(n) { return String(n + 1).padStart(2, "0"); }
  function letter(n) { return String.fromCharCode(65 + n); }
  function angleText(degrees) {
    const value = Math.abs(degrees) < 0.05 ? 0 : degrees;
    return (value > 0 ? "+" : value < 0 ? "−" : "") + Math.abs(value).toFixed(1) + "°";
  }
  function announce(message) {
    clearTimeout(toastTimer);
    $("notice").textContent = message;
    toastTimer = setTimeout(() => { $("notice").textContent = ""; }, 3500);
  }

  function makeShelf() {
    for (const [i, s] of studies.entries()) {
      const btn = document.createElement("button");
      btn.className = "study-card";
      btn.dataset.study = s.id;
      btn.setAttribute("aria-label", s.title + "，" + s.arms.length + " 根横杆");
      btn.innerHTML = '<span class="study-thumb" aria-hidden="true"></span><span><span class="card-num"></span><span class="card-title"></span><span class="card-en" lang="en"></span></span><span class="card-end" aria-hidden="true">↗</span>';
      btn.querySelector(".card-num").textContent = "NO. " + part(i) + " / " + s.arms.length + " 杆";
      btn.querySelector(".card-title").textContent = s.title;
      btn.querySelector(".card-en").textContent = s.en;
      const thumb = document.createElementNS(ns, "svg");
      const first = model.initial(s);
      MobileDrawing.render(thumb, s, first, model.measure(s, first), {clean: true, guides: false});
      btn.firstChild.append(thumb);
      btn.addEventListener("click", () => {
        if (current === i) return;
        current = i;
        active = s.arms[0].id;
        swapping = false;
        firstSlot = null;
        save();
        openStudy();
      });
      $("studies").append(btn);
    }
  }

  function openStudy() {
    const s = study();
    $("folio").innerHTML = part(current) + ' <i>/ ' + part(studies.length - 1) + "</i>";
    $("fig").textContent = "FIG. " + part(current);
    $("study-title").textContent = s.title;
    $("study-en").textContent = s.en;
    Array.from($("studies").children).forEach((b,i) => b.setAttribute("aria-pressed", String(i === current)));
    $("arm-list").replaceChildren();
    for (const [i, rod] of s.arms.entries()) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "arm-row";
      b.dataset.arm = rod.id;
      b.innerHTML = '<span class="arm-letter"></span><span class="arm-name"></span><span class="arm-angle"></span>';
      b.children[0].textContent = letter(i);
      b.children[1].textContent = rod.name;
      b.addEventListener("click", () => selectArm(rod.id));
      $("arm-list").append(b);
    }
    makeSlots();
    render();
  }

  function makeSlots() {
    $("slots").replaceChildren();
    for (const id of Object.keys(state().leaves)) {
      const b = document.createElement("button");
      b.dataset.slot = id;
      b.addEventListener("click", () => pickSlot(id));
      $("slots").append(b);
    }
  }

  function render() {
    const s = study(), st = state(), m = model.measure(s,st);
    const focused = document.activeElement;
    const focusedSlot = $("art").contains(focused) ? focused.dataset.slot : null;
    const focusedArm = $("art").contains(focused) ? focused.dataset.pivot : null;
    MobileDrawing.render($("art"), s, st, m, {selectedArm:active, swapMode:swapping, selectedSlot:firstSlot, guides, clean:false});
    updateScale();
    if (focusedSlot || focusedArm) {
      const sel = focusedSlot ? '[data-slot="' + focusedSlot + '"][tabindex]' : '[data-pivot="' + focusedArm + '"][tabindex]';
      $("art").querySelector(sel)?.focus({preventScroll:true});
    }
    for (const b of $("arm-list").children) {
      const result = m.arms[b.dataset.arm];
      b.setAttribute("aria-pressed", String(active === b.dataset.arm));
      b.lastChild.textContent = (result.balanced ? "✓ " : "") + angleText(result.angle);
      b.lastChild.classList.toggle("ok", result.balanced);
      b.setAttribute("aria-label", b.children[0].textContent + " " + b.children[1].textContent + "，" + angleText(result.angle) + (result.balanced ? "，已平衡" : ""));
    }
    document.querySelector(".console").classList.toggle("complete", m.complete);
    $("progress").textContent = m.complete ? "全部平衡 · " + m.total + " / " + m.total : "已平衡 " + m.balanced + " / " + m.total + " 根";
    $("progress-bars").replaceChildren(...s.arms.map(a => {
      const bar = document.createElement("i");
      if (m.arms[a.id].balanced) bar.className = "ok";
      return bar;
    }));
    const v = st.pivots[active];
    $("pivot").value = v;
    $("value").textContent = v.toFixed(1);
    $("pivot").setAttribute("aria-valuetext", v.toFixed(1) + " 刻度");
    $("minus").disabled = v <= 10;
    $("plus").disabled = v >= 90;
    const arm = m.arms[active];
    $("advice").textContent = m.complete ? "所有横杆均已调平，可导出这件作品。" : arm.balanced ? "这根横杆已平衡，可以调下一根。" : (arm.angle > 0 ? "右侧偏低，将悬点向右移。" : "左侧偏低，将悬点向左移。");
    $("guides").setAttribute("aria-pressed", String(guides));
    $("swap").setAttribute("aria-pressed", String(swapping));
    $("swap").querySelector("span").textContent = swapping ? "结束交换" : "交换吊片";
    $("swap-panel").hidden = !swapping;
    if (swapping) {
      $("swap-message").textContent = firstSlot ? "已选「" + s.leaves[st.leaves[firstSlot]].name + "」，再选另一枚完成交换。" : "点选图中或下方的两枚吊片，交换它们的位置。";
      for (const b of $("slots").children) {
        const leaf = s.leaves[st.leaves[b.dataset.slot]];
        b.textContent = leaf.name + " · " + leaf.mass + " g";
        b.setAttribute("aria-pressed", String(b.dataset.slot === firstSlot));
      }
    }
  }

  function change(next, persist = true) {
    const doneBefore = model.measure(study(), state()).complete;
    sessions.set(study().id, next);
    render();
    if (persist) save();
    if (!doneBefore && model.measure(study(), next).complete) announce("《" + study().title + "》已平衡");
  }
  function movePivot(value, persist = true) {
    const next = model.setPivot(study(), state(), active, value);
    if (next.pivots[active] !== state().pivots[active]) change(next, persist);
  }
  function selectArm(id) {
    active = id;
    render();
  }
  function pickSlot(id) {
    if (!swapping) return;
    if (!firstSlot || firstSlot === id) {
      firstSlot = firstSlot === id ? null : id;
      render();
      return;
    }
    const a = firstSlot;
    const labels = [a,id].map(k => study().leaves[state().leaves[k]].name);
    firstSlot = null;
    change(model.swap(study(), state(), a,id));
    announce("已交换「" + labels.join("」与「") + "」");
  }

  $("pivot").addEventListener("input", e => movePivot(e.target.value));
  $("minus").addEventListener("click", () => movePivot(state().pivots[active] - .1));
  $("plus").addEventListener("click", () => movePivot(state().pivots[active] + .1));
  $("guides").addEventListener("click", () => { guides = !guides; render(); save(); });
  $("swap").addEventListener("click", () => { swapping = !swapping; firstSlot = null; render(); });
  $("reset").addEventListener("click", () => {
    swapping = false;
    firstSlot = null;
    active = study().arms[0].id;
    change(model.initial(study()));
    announce("已复位《" + study().title + "》");
  });

  const art = $("art");
  function updateScale() {
    const matrix = art.getScreenCTM();
    if (matrix) document.querySelector(".sheet-scale").style.width = (5 * Math.hypot(matrix.a, matrix.b)) + "px";
  }
  new ResizeObserver(updateScale).observe(art);
  art.addEventListener("click", e => {
    const slot = e.target.closest("[data-slot]");
    if (slot) {
      if (swapping) pickSlot(slot.dataset.slot);
      else if (slot.dataset.owner) selectArm(slot.dataset.owner);
      return;
    }
    const rod = e.target.closest("[data-arm]");
    if (rod && rod.dataset.arm !== active) selectArm(rod.dataset.arm);
  });
  art.addEventListener("keydown", e => {
    const pin = e.target.closest("[data-pivot]"), slot = e.target.closest("[data-slot]");
    if ((e.key === "Enter" || e.key === " ") && (pin || slot)) {
      e.preventDefault();
      if (slot && swapping) pickSlot(slot.dataset.slot);
      else selectArm(pin ? pin.dataset.pivot : slot.dataset.owner);
    }
    if (pin && ["ArrowLeft", "ArrowRight"].includes(e.key)) {
      e.preventDefault();
      if (active !== pin.dataset.pivot) selectArm(pin.dataset.pivot);
      movePivot(state().pivots[active] + (e.key === "ArrowRight" ? 1 : -1) * (e.shiftKey ? 1 : .1));
    }
  });
  art.addEventListener("pointerdown", e => {
    const pin = e.target.closest("[data-pivot]");
    if (!pin || e.button !== 0 || drag) return;
    const id = pin.dataset.pivot, matrix = art.getScreenCTM();
    if (!matrix) return;
    const vx = Number(pin.dataset.spanX), vy = Number(pin.dataset.spanY);
    if (!(vx*vx+vy*vy > 0)) return;
    const inverse = matrix.inverse();
    const from = new DOMPoint(e.clientX,e.clientY).matrixTransform(inverse);
    drag = {pointer:e.pointerId,id,study:study().id,from,inverse,vx,vy,start:state().pivots[id]};
    art.setPointerCapture(e.pointerId);
    e.preventDefault();
    selectArm(id);
  });
  art.addEventListener("pointermove", e => {
    if (!drag || drag.pointer !== e.pointerId) return;
    if (drag.id !== active || drag.study !== study().id) { endDrag(e); return; }
    const {from,inverse,vx,vy,start} = drag;
    const to = new DOMPoint(e.clientX,e.clientY).matrixTransform(inverse);
    movePivot(start + 100 * ((to.x - from.x)*vx + (to.y - from.y)*vy) / (vx*vx+vy*vy), false);
  });
  function endDrag(e) {
    if (!drag || drag.pointer !== e.pointerId) return;
    drag = null;
    if (art.hasPointerCapture(e.pointerId)) art.releasePointerCapture(e.pointerId);
    save();
  }
  art.addEventListener("pointerup",endDrag);
  art.addEventListener("pointercancel",endDrag);
  art.addEventListener("lostpointercapture",endDrag);

  $("manual-open").addEventListener("click", () => $("manual").showModal());
  $("manual-close").addEventListener("click", () => $("manual").close());
  $("manual").addEventListener("click", e => {
    if (e.target !== $("manual")) return;
    const r = $("manual").getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) $("manual").close();
  });
  $("export").addEventListener("click", () => {
    const s = study(), st = state();
    const content = MobilePrint.svg(s,st,model.measure(s,st));
    const url = URL.createObjectURL(new Blob([content], {type:"image/svg+xml;charset=utf-8"}));
    const a = document.createElement("a");
    a.href = url;
    a.download = "counterpoise-" + s.id + ".svg";
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    announce("已生成《" + s.title + "》的 SVG 图版");
  });

  load();
  makeShelf();
  openStudy();
})();
