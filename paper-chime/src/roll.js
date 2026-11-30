(() => {
  "use strict";

  const pitchNames = ["C4", "D4", "E4", "F4", "G4", "A4", "B4",
    "C5", "D5", "E5", "F5", "G5", "A5", "B5", "C6"];
  const stepsPerBar = 8;
  let rollCount = 0;

  function node(tag, className, attributes = {}) {
    const item = document.createElement(tag);
    item.className = className;
    for (const [key, value] of Object.entries(attributes)) item.setAttribute(key, value);
    return item;
  }

  function mount(element, { onToggle, onSeek, onPreview } = {}) {
    const id = "chime-roll-" + (++rollCount);
    const root = node("div", "chime-roll");
    const hint = node("span", "chime-roll__sr", { id: id + "-hint" });
    hint.textContent = "用方向键在纸带上移动，空格或回车打孔或补孔。点音名可试听，点小节编号可定位。";
    const status = node("span", "chime-roll__sr", { role: "status", "aria-atomic": "true" });
    const rail = node("div", "chime-roll__rail", { role: "group", "aria-label": "音阶试听" });
    const pitchHeader = node("div", "chime-roll__corner", { "aria-hidden": "true" });
    pitchHeader.textContent = "音阶";
    rail.append(pitchHeader);
    const viewport = node("div", "chime-roll__viewport");
    const paper = node("div", "chime-roll__paper");
    const ruler = node("div", "chime-roll__ruler", { role: "group", "aria-label": "小节定位" });
    const grid = node("div", "chime-roll__grid", {
      role: "grid", "aria-label": "可编辑打孔纸带", "aria-describedby": hint.id,
      "aria-rowcount": pitchNames.length, "aria-multiselectable": "true"
    });
    const edge = node("div", "chime-roll__edge", { "aria-hidden": "true" });
    const head = node("div", "chime-roll__head", { "aria-hidden": "true" });
    head.hidden = true;
    const tip = node("div", "chime-roll__tip", { "aria-hidden": "true" });
    tip.hidden = true;
    paper.append(ruler, grid, edge, head, tip);
    viewport.append(paper);
    const overview = node("div", "chime-roll__overview");
    overview.hidden = true;
    const caption = node("div", "chime-roll__caption");
    const mapLabel = node("span", "chime-roll__map-label");
    mapLabel.textContent = "全卷导航";
    const range = node("span", "chime-roll__range");
    caption.append(mapLabel, range);
    const map = node("div", "chime-roll__map", {
      role: "slider", tabindex: "0", "aria-orientation": "horizontal", "aria-valuemin": "1",
      "aria-label": "全卷导航，移动可见范围", title: "点击或拖动定位，用方向键逐格移动"
    });
    const contour = node("div", "chime-roll__contour", { "aria-hidden": "true" });
    const frame = node("div", "chime-roll__map-frame", { "aria-hidden": "true" });
    map.append(contour, frame);
    overview.append(caption, map);
    root.append(rail, viewport, overview, hint, status);
    element.replaceChildren(root);

    const keys = [];
    let stepCount = 0;
    let playhead = 0;
    let activeStep = 0;
    let activePitch = 7;
    let cells = [];
    let punched = new Set();
    const miniNotes = new Map();
    let hoveredCell = null;
    let crossCell = null;
    let touchCell = null;
    let touchStart = null;
    let handledTouch = null;
    let tipTimer;
    let repairBar = null;
    let hintedCells = [];

    function position(step) {
      const bar = Math.floor(step / stepsPerBar) + 1;
      const beat = Math.floor((step % stepsPerBar) / 2) + 1;
      return "第" + bar + "小节第" + beat + "拍" + (step % 2 ? "后半拍" : "正拍");
    }

    function updateCrosshair() {
      const focus = document.activeElement;
      const focusedCell = grid.contains(focus) && focus.matches('[role="gridcell"]:focus-visible') ? focus : null;
      const candidate = touchCell || hoveredCell || focusedCell;
      const next = candidate?.getAttribute("aria-disabled") === "true" ? null : candidate;
      if (crossCell === next) return;
      if (crossCell) {
        crossCell.removeAttribute("data-cross");
        keys[Number(crossCell.dataset.pitch)].removeAttribute("data-cross");
      }
      crossCell = next;
      grid.toggleAttribute("data-cross", !!next);
      if (!next) return;
      const pitch = Number(next.dataset.pitch);
      next.setAttribute("data-cross", "");
      keys[pitch].setAttribute("data-cross", "");
      grid.style.setProperty("--roll-cross-row", 14 - pitch);
      grid.style.setProperty("--roll-cross-step", next.dataset.step);
    }

    function dismissTouch() {
      clearTimeout(tipTimer);
      touchCell = null;
      tip.hidden = true;
      updateCrosshair();
    }

    function positionTip() {
      if (!touchCell) return;
      const cell = touchCell.getBoundingClientRect();
      const view = viewport.getBoundingClientRect();
      if (cell.right <= view.left || cell.left >= view.right) {
        dismissTouch();
        return;
      }
      const sheet = paper.getBoundingClientRect();
      const minX = viewport.scrollLeft + 4;
      tip.style.maxWidth = (viewport.clientWidth - 8) + "px";
      const maxX = viewport.scrollLeft + viewport.clientWidth - tip.offsetWidth - 4;
      const centerX = cell.left + cell.width / 2 - sheet.left;
      tip.style.left = Math.max(minX, Math.min(maxX, centerX - tip.offsetWidth / 2)) + "px";
      const above = cell.top - sheet.top - tip.offsetHeight - 5;
      tip.style.top = (above < ruler.offsetHeight ? cell.bottom - sheet.top + 5 : above) + "px";
    }

    function showTouch(cell) {
      clearTimeout(tipTimer);
      touchCell = cell;
      tip.textContent = pitchNames[Number(cell.dataset.pitch)] + " · " + position(Number(cell.dataset.step));
      tip.hidden = false;
      positionTip();
      updateCrosshair();
      tipTimer = setTimeout(dismissTouch, 1100);
    }

    function paintCell(step, pitch, hasHole) {
      const cell = cells[pitch][step];
      cell.setAttribute("aria-selected", String(hasHole));
      cell.setAttribute("aria-label", pitchNames[pitch] + "，" + position(step) + (hasHole ? "，已打孔" : "，未打孔"));
      const index = pitch * stepCount + step;
      if (hasHole && !miniNotes.has(index)) {
        const dot = node("i", "chime-roll__mini-note");
        dot.style.left = (step + 0.5) * 100 / stepCount + "%";
        dot.style.top = (14.5 - pitch) * 100 / 15 + "%";
        miniNotes.set(index, dot);
        contour.append(dot);
      } else if (!hasHole && miniNotes.has(index)) {
        miniNotes.get(index).remove();
        miniNotes.delete(index);
      }
    }

    function chooseKey(pitch) {
      for (const [index, key] of keys.entries()) key.tabIndex = index === pitch ? 0 : -1;
    }

    for (let pitch = pitchNames.length - 1; pitch >= 0; pitch--) {
      const name = pitchNames[pitch];
      const key = node("button", "chime-roll__key", {
        type: "button", "aria-label": "试听 " + name, title: "试听 " + name
      });
      key.textContent = name;
      key.tabIndex = pitch === 7 ? 0 : -1;
      if (name.startsWith("C")) key.classList.add("chime-roll__key--root");
      key.addEventListener("click", () => {
        chooseKey(pitch);
        onPreview?.(pitch);
      });
      key.addEventListener("keydown", event => {
        const move = { ArrowUp: pitch + 1, ArrowDown: pitch - 1, Home: 14, End: 0 };
        if (!(event.key in move)) return;
        event.preventDefault();
        const next = Math.max(0, Math.min(14, move[event.key]));
        chooseKey(next);
        keys[next].focus({ preventScroll: true });
      });
      keys[pitch] = key;
      rail.append(key);
    }
    rail.append(node("div", "chime-roll__foot", { "aria-hidden": "true" }));

    function build(steps) {
      const restoreFocus = grid.contains(document.activeElement);
      hoveredCell = null;
      dismissTouch();
      clearHint();
      stepCount = steps;
      if (repairBar !== null && repairBar * stepsPerBar >= steps) repairBar = null;
      activeStep = Math.min(activeStep, steps - 1);
      root.style.setProperty("--roll-steps", steps);
      root.style.setProperty("--roll-bars", steps / stepsPerBar);
      contour.replaceChildren();
      miniNotes.clear();
      grid.setAttribute("aria-colcount", steps);
      const marks = document.createDocumentFragment();
      for (let start = 0; start < steps; start += stepsPerBar) {
        const index = Math.floor(start / stepsPerBar) + 1;
        const mark = node("button", "chime-roll__bar", {
          type: "button", "aria-label": "定位到第" + index + "小节", title: "定位到第" + index + "小节"
        });
        const length = Math.min(stepsPerBar, steps - start);
        if (length < 2) mark.classList.add("chime-roll__bar--short");
        mark.style.gridColumn = "span " + length;
        mark.style.gridTemplateColumns = "repeat(" + length + ", 1fr)";
        for (let beat = 0; beat * 2 < length; beat++) {
          const label = node(beat === 0 ? "strong" : "span", "chime-roll__ruler-mark", { "aria-hidden": "true" });
          label.style.gridColumnStart = String(beat * 2 + 1);
          label.textContent = beat === 0 ? String(index).padStart(2, "0") : String(beat + 1);
          mark.append(label);
        }
        mark.addEventListener("click", () => onSeek?.(start));
        marks.append(mark);
      }
      ruler.replaceChildren(marks);
      const rows = document.createDocumentFragment();
      cells = [];
      for (let pitch = 14; pitch >= 0; pitch--) {
        const row = node("div", "chime-roll__row", { role: "row", "aria-label": pitchNames[pitch] });
        if (pitch % 7 === 0) row.classList.add("chime-roll__row--c");
        cells[pitch] = [];
        for (let step = 0; step < steps; step++) {
          const cell = node("div", "chime-roll__cell", {
            role: "gridcell", tabindex: step === activeStep && pitch === activePitch ? 0 : -1,
            "data-step": step, "data-pitch": pitch
          });
          cells[pitch].push(cell);
          paintCell(step, pitch, false);
          row.append(cell);
        }
        rows.append(row);
      }
      grid.replaceChildren(rows);
      punched.clear();
      applyRepair();
      if (restoreFocus) cells[activePitch][activeStep].focus({ preventScroll: true });
    }

    function clearHint() {
      for (const cell of hintedCells) {
        cell.removeAttribute("data-hint");
        cell.removeAttribute("aria-description");
      }
      hintedCells = [];
    }

    function markHint(step, pitch = null) {
      clearHint();
      if (!Number.isInteger(step) || step < 0 || step >= stepCount) return;
      if (pitch !== null && (!Number.isInteger(pitch) || !cells[pitch])) return;
      hintedCells = pitch === null ? cells.map(row => row[step]) : [cells[pitch][step]];
      for (const cell of hintedCells) {
        cell.dataset.hint = pitch === null ? "column" : "note";
        cell.setAttribute("aria-description", pitch === null ? "修复提示，检查这一列" : "修复提示，检查这一格");
      }
      status.textContent = "修复提示，" + position(step) + (pitch === null ? "。" : "，音高 " + pitchNames[pitch] + "。");
      reveal(step);
    }

    function isLocked(step) {
      return repairBar !== null && Math.floor(step / stepsPerBar) !== repairBar;
    }

    function applyRepair() {
      if (!stepCount) return;
      root.toggleAttribute("data-repair", repairBar !== null);
      for (const [index, bar] of Array.from(ruler.children).entries()) {
        bar.toggleAttribute("data-repair", index === repairBar);
        bar.toggleAttribute("data-locked", repairBar !== null && index !== repairBar);
        bar.setAttribute("aria-label", "定位到第" + (index + 1) + "小节" + (index === repairBar ? "，待修小节" : ""));
      }
      for (const row of cells) {
        for (const [step, cell] of row.entries()) {
          if (isLocked(step)) cell.setAttribute("aria-disabled", "true");
          else cell.removeAttribute("aria-disabled");
        }
      }
      if (isLocked(activeStep)) select(repairBar * stepsPerBar, activePitch, grid.contains(document.activeElement));
      updateCrosshair();
    }

    function setRepairBar(bar) {
      const next = Number.isInteger(bar) && bar >= 0 && (!stepCount || bar * stepsPerBar < stepCount) ? bar : null;
      if (repairBar === next) return;
      repairBar = next;
      clearHint();
      dismissTouch();
      applyRepair();
    }

    function syncOverview() {
      const width = paper.clientWidth;
      const visible = viewport.clientWidth;
      overview.hidden = !stepCount || !visible || width <= visible + 1;
      if (overview.hidden) return;
      const unit = width / stepCount;
      const offset = Math.max(0, Math.min(width - visible, viewport.scrollLeft));
      frame.style.left = (100 * offset / width) + "%";
      frame.style.width = (100 * visible / width) + "%";
      const barWidth = unit * stepsPerBar;
      const first = 1 + Math.floor(offset / barWidth);
      const last = Math.ceil((offset + visible) / barWidth - 0.000001);
      const view = first === last ? String(first) : first + "–" + last;
      const rangeText = "可见 " + view + " / 共 " + Math.ceil(stepCount / stepsPerBar) + " 小节";
      if (range.textContent !== rangeText) range.textContent = rangeText;
      map.setAttribute("aria-valuemax", 1 + Math.round((width - visible) / unit));
      map.setAttribute("aria-valuenow", 1 + Math.round(offset / unit));
      map.setAttribute("aria-valuetext", "从第" + (1 + Math.floor(offset / unit)) + "格开始，" + rangeText);
    }

    function scrollToOffset(offset) {
      viewport.scrollLeft = offset;
      syncOverview();
    }

    function syncViewport() {
      syncOverview();
      positionTip();
    }
    viewport.addEventListener("scroll", syncViewport, { passive: true });
    const observer = new ResizeObserver(syncViewport);
    observer.observe(viewport);
    observer.observe(paper);

    let grab = null;
    function mapPoint(clientX) {
      const bounds = map.getBoundingClientRect();
      return (clientX - bounds.left) * paper.clientWidth / bounds.width;
    }
    map.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0) return;
      const point = mapPoint(event.clientX);
      const local = point - viewport.scrollLeft;
      const inside = local >= 0 && local <= viewport.clientWidth;
      grab = { id: event.pointerId, start: event.clientX, offset: inside ? local : viewport.clientWidth / 2 };
      map.focus({ preventScroll: true });
      map.setPointerCapture(event.pointerId);
      if (!inside) scrollToOffset(point - grab.offset);
    });
    map.addEventListener("pointermove", event => {
      if (grab?.id === event.pointerId) scrollToOffset(mapPoint(event.clientX) - grab.offset);
    });
    map.addEventListener("pointerup", event => {
      if (grab?.id !== event.pointerId) return;
      if (Math.abs(event.clientX - grab.start) < 3) scrollToOffset(mapPoint(event.clientX) - viewport.clientWidth / 2);
      grab = null;
    });
    map.addEventListener("lostpointercapture", () => { grab = null; });
    map.addEventListener("keydown", event => {
      const unit = paper.clientWidth / stepCount;
      const offset = viewport.scrollLeft;
      const positions = {
        ArrowLeft: offset - unit, ArrowRight: offset + unit,
        ArrowDown: offset - unit, ArrowUp: offset + unit,
        PageDown: offset - stepsPerBar * unit, PageUp: offset + stepsPerBar * unit,
        Home: 0, End: paper.clientWidth
      };
      if (!(event.key in positions)) return;
      event.preventDefault();
      event.stopPropagation();
      scrollToOffset(positions[event.key]);
    });

    function reveal(step) {
      if (!stepCount || !Number.isFinite(step)) return;
      const unit = paper.clientWidth / stepCount;
      const left = Math.max(0, Math.min(stepCount - 1, Math.floor(step))) * unit;
      const right = left + unit;
      if (left < viewport.scrollLeft) scrollToOffset(left);
      else if (right > viewport.scrollLeft + viewport.clientWidth) scrollToOffset(right - viewport.clientWidth);
    }

    function setPlayhead(step, { scroll = false } = {}) {
      playhead = step;
      head.hidden = !Number.isFinite(step) || step < 0 || step >= stepCount;
      if (head.hidden) return;
      head.style.left = ((step + 0.5) * 100 / stepCount) + "%";
      if (scroll) reveal(step);
    }

    function render(score) {
      const steps = Math.max(1, Math.floor(Number(score.steps) || 1));
      if (stepCount !== steps) build(steps);
      const next = new Set();
      for (const [step, pitch] of score.notes || []) {
        if (!Number.isInteger(step) || !Number.isInteger(pitch) || !cells[pitch]?.[step]) continue;
        const index = pitch * steps + step;
        next.add(index);
        if (!punched.has(index)) paintCell(step, pitch, true);
      }
      for (const index of punched) {
        if (!next.has(index)) paintCell(index % steps, Math.floor(index / steps), false);
      }
      punched = next;
      setPlayhead(playhead);
      syncOverview();
    }

    function select(step, pitch, focus = true) {
      clearHint();
      cells[activePitch][activeStep].tabIndex = -1;
      const first = repairBar === null ? 0 : repairBar * stepsPerBar;
      const last = repairBar === null ? stepCount - 1 : Math.min(stepCount - 1, first + stepsPerBar - 1);
      activeStep = Math.max(first, Math.min(last, step));
      activePitch = Math.max(0, Math.min(14, pitch));
      const cell = cells[activePitch][activeStep];
      cell.tabIndex = 0;
      if (focus) cell.focus({ preventScroll: true });
      reveal(activeStep);
    }

    function toggle(step, pitch) {
      if (isLocked(step)) {
        status.textContent = "本次只修第" + (repairBar + 1) + "小节。";
        return;
      }
      clearHint();
      const index = pitch * stepCount + step;
      const hasHole = !punched.has(index);
      if (hasHole) punched.add(index);
      else punched.delete(index);
      paintCell(step, pitch, hasHole);
      status.textContent = pitchNames[pitch] + "，" + position(step) + (hasHole ? "，已打孔。" : "，已补孔。");
      onToggle?.(step, pitch);
    }

    function editCell(cell) {
      const step = Number(cell.dataset.step);
      const pitch = Number(cell.dataset.pitch);
      if (isLocked(step)) {
        status.textContent = "本次只修第" + (repairBar + 1) + "小节。";
        return false;
      }
      select(step, pitch);
      toggle(step, pitch);
      return true;
    }

    grid.addEventListener("pointerdown", event => {
      dismissTouch();
      handledTouch = null;
      const cell = event.target.closest('[role="gridcell"]');
      touchStart = event.pointerType === "touch" && event.isPrimary && cell
        ? { id: event.pointerId, cell, x: event.clientX, y: event.clientY }
        : null;
    });
    grid.addEventListener("pointercancel", () => { touchStart = null; });
    grid.addEventListener("pointerup", event => {
      const start = touchStart;
      touchStart = null;
      if (!start || start.id !== event.pointerId || Math.hypot(event.clientX - start.x, event.clientY - start.y) > 8) return;
      if (editCell(start.cell)) showTouch(start.cell);
      // Some browsers synthesize a click after a touch tap, others omit it on a scrollable grid.
      handledTouch = { cell: start.cell, time: performance.now() };
    });
    grid.addEventListener("pointerover", event => {
      if (event.pointerType === "touch") return;
      hoveredCell = event.target.closest('[role="gridcell"]');
      updateCrosshair();
    });
    grid.addEventListener("pointerleave", () => {
      hoveredCell = null;
      updateCrosshair();
    });
    grid.addEventListener("focusin", event => {
      if (event.target.getAttribute("aria-disabled") === "true") {
        cells[activePitch][activeStep].focus({ preventScroll: true });
        return;
      }
      updateCrosshair();
    });
    grid.addEventListener("focusout", () => queueMicrotask(updateCrosshair));
    grid.addEventListener("click", event => {
      const cell = event.target.closest('[role="gridcell"]');
      if (!cell || !grid.contains(cell)) return;
      if (handledTouch?.cell === cell && performance.now() - handledTouch.time < 700) return;
      if (editCell(cell) && event.pointerType === "touch") showTouch(cell);
    });
    grid.addEventListener("keydown", event => {
      hoveredCell = null;
      dismissTouch();
      if (event.key === " " || event.key === "Enter") {
        event.preventDefault();
        event.stopPropagation();
        if (!event.repeat) toggle(activeStep, activePitch);
        return;
      }
      const moves = {
        ArrowLeft: [activeStep - 1, activePitch], ArrowRight: [activeStep + 1, activePitch],
        ArrowUp: [activeStep, activePitch + 1], ArrowDown: [activeStep, activePitch - 1],
        Home: [0, event.ctrlKey ? 14 : activePitch], End: [stepCount - 1, event.ctrlKey ? 0 : activePitch]
      };
      const move = moves[event.key];
      if (!move) return;
      event.preventDefault();
      event.stopPropagation();
      select(...move);
    });

    return { render, setPlayhead, reveal, setRepairBar, markHint, clearHint };
  }

  globalThis.ChimeRoll = { mount };
})();
