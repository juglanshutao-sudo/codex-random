(() => {
  "use strict";

  function makeMatrix(width, height, getCell) {
    return Array.from({ length: height }, (_, y) =>
      Array.from({ length: width }, (_, x) => getCell(x, y)));
  }

  function mount(dialog, onApply) {
    dialog.innerHTML = `
      <div class="dialog-head">
        <h2 id="inverse-title" tabindex="-1" autofocus>反推织谱</h2>
        <button type="button" class="icon-button" data-action="close" aria-label="关闭反推织谱">×</button>
      </div>
      <p class="iv-intro">画出一个组织循环，反推出织它所需的穿综、提综和踏序。</p>
      <div class="iv-options">
        <label>经线数 <input type="number" min="1" max="64" step="1" inputmode="numeric" data-dim="width"></label>
        <label>纬线数 <input type="number" min="1" max="64" step="1" inputmode="numeric" data-dim="height"></label>
        <select aria-label="载入示例">
          <option value="">载入示例</option>
          <option value="stairs">四阶斜纹 · 4 × 4</option>
          <option value="diagonal">五阶斜线 · 5 × 5</option>
        </select>
      </div>
      <div class="iv-sheethead">
        <div class="iv-key"><span class="iv-warp">经在上</span><span class="iv-weft">纬在上</span></div>
        <div class="iv-tools" role="group" aria-label="画布工具">
          <button type="button" data-tool="draw" aria-pressed="true">绘制</button>
          <button type="button" data-tool="pan" aria-pressed="false">平移</button>
        </div>
      </div>
      <div class="iv-scroll" data-tool="draw">
        <table class="iv-grid" role="grid" aria-label="组织循环" aria-describedby="inverse-tip"></table>
      </div>
      <p class="iv-tip" id="inverse-tip"></p>
      <div class="iv-results">
        <div class="iv-metric"><span>最少综框</span><strong data-count="shafts"></strong><small>/ 4</small></div>
        <div class="iv-metric"><span>最少踏板</span><strong data-count="treadles"></strong><small>/ 4</small></div>
      </div>
      <p class="iv-status" role="status"></p>
      <div class="iv-actions">
        <button type="button" class="quiet" data-action="close">取消</button>
        <button type="button" class="primary" data-action="apply">应用织谱</button>
      </div>`;

    const query = selector => dialog.querySelector(selector);
    const grid = query(".iv-grid");
    const viewport = query(".iv-scroll");
    const widthInput = query('[data-dim="width"]');
    const heightInput = query('[data-dim="height"]');
    const apply = query('[data-action="apply"]');
    const sample = query("select");
    const tip = query(".iv-tip");
    const status = query(".iv-status");
    const shaftCount = query('[data-count="shafts"]');
    const treadleCount = query('[data-count="treadles"]');
    let matrix, options, result;
    let cells = [], columnHeads = [], rowHeads = [];
    let currentCell;
    let gesture = null;

    function assess() {
      result = globalThis.WeaveCompiler.compile(matrix, options);
      shaftCount.textContent = result.shafts;
      treadleCount.textContent = result.treadles;
      shaftCount.toggleAttribute("data-excess", result.shafts > 4);
      treadleCount.toggleAttribute("data-excess", result.treadles > 4);
      columnHeads.forEach((head, x) => head.toggleAttribute("data-excess", result.shaftGroups[x] >= 4));
      rowHeads.forEach((head, y) => head.toggleAttribute("data-excess", result.treadleGroups[y] >= 4));
      apply.disabled = !result.draft;
      let message = "四综可复现此图案。";
      if (result.draft) {
        const { warpFloat, weftFloat } = globalThis.Loom.analyze(result.draft);
        if (!Number.isFinite(warpFloat) || !Number.isFinite(weftFloat)) message += "含未交织的纱线。";
      }
      if (!result.draft) {
        const excess = [];
        if (result.shafts > 4) excess.push("第 " + (result.shaftGroups.indexOf(4) + 1) + " 根经线需第 5 片综框");
        if (result.treadles > 4) excess.push("第 " + (result.treadleGroups.indexOf(4) + 1) + " 纬需第 5 块踏板");
        message = excess.join("，") + "。修改标记的行列可重新计算。";
      }
      status.toggleAttribute("data-excess", !result.draft);
      if (status.textContent !== message) status.textContent = message;
    }

    function header(scope, text) {
      const node = document.createElement("th");
      node.scope = scope;
      node.textContent = text;
      return node;
    }

    function showBoard() {
      cancelGesture();
      const width = matrix[0].length;
      const height = matrix.length;
      widthInput.value = width;
      heightInput.value = height;
      const tableHead = document.createElement("thead");
      const labels = tableHead.insertRow();
      const corner = document.createElement("td");
      corner.className = "iv-origin";
      corner.textContent = "纬／经";
      labels.append(corner);
      columnHeads = Array.from({ length: width }, (_, x) => header("col", x + 1));
      labels.append(...columnHeads);
      const body = document.createElement("tbody");
      rowHeads = [];
      cells = matrix.map((row, y) => {
        const line = body.insertRow();
        const label = header("row", y + 1);
        rowHeads.push(label);
        line.append(label);
        return row.map((warp, x) => {
          const button = document.createElement("button");
          button.type = "button";
          button.dataset.x = x;
          button.dataset.y = y;
          button.setAttribute("aria-label", "经线 " + (x + 1) + "，纬线 " + (y + 1));
          button.setAttribute("aria-pressed", String(warp));
          button.tabIndex = x === 0 && y === 0 ? 0 : -1;
          line.insertCell().append(button);
          return button;
        });
      });
      grid.replaceChildren(tableHead, body);
      currentCell = cells[0][0];
      assess();
    }

    function changeSize() {
      const bounded = (field, fallback) => {
        const value = field.valueAsNumber;
        return Number.isFinite(value) ? Math.min(64, Math.max(1, Math.round(value))) : fallback;
      };
      const width = bounded(widthInput, matrix[0].length);
      const height = bounded(heightInput, matrix.length);
      matrix = makeMatrix(width, height, (x, y) => matrix[y]?.[x] ?? false);
      showBoard();
    }

    function finishDimensionEdit() {
      const focused = document.activeElement;
      if (focused === widthInput || focused === heightInput) focused.blur();
    }

    function cancelGesture() {
      if (!gesture) return;
      const id = gesture.id;
      gesture = null;
      if (viewport.hasPointerCapture(id)) viewport.releasePointerCapture(id);
    }

    function selectTool(tool) {
      viewport.dataset.tool = tool;
      for (const button of dialog.querySelectorAll(".iv-tools button")) {
        button.setAttribute("aria-pressed", String(button.dataset.tool === tool));
      }
      tip.textContent = tool === "draw" ? "点格翻面，拖动可连续绘制。" : "拖动画布，查看循环的其他部分。";
    }

    function paint(x, y, value) {
      if (matrix[y][x] === value) return false;
      matrix[y][x] = value;
      cells[y][x].setAttribute("aria-pressed", String(value));
      return true;
    }

    function drawTo(button) {
      const x = Number(button.dataset.x);
      const y = Number(button.dataset.y);
      const from = gesture.last || { x, y };
      const distance = Math.max(Math.abs(x - from.x), Math.abs(y - from.y), 1);
      let changed = false;
      // Pointer events can skip cells during a quick stroke.
      for (let i = 1; i <= distance; i++) {
        const col = from.x + Math.round((x - from.x) * i / distance);
        const row = from.y + Math.round((y - from.y) * i / distance);
        if (paint(col, row, gesture.value)) changed = true;
      }
      gesture.last = { x, y };
      if (changed) assess();
    }

    viewport.addEventListener("pointerdown", event => {
      if (gesture || event.button !== 0) return;
      let button = event.target.closest("button[data-x]");
      const pan = viewport.dataset.tool === "pan";
      if (!pan && !button) return;
      event.preventDefault();
      finishDimensionEdit();
      // Committing a size may replace the board and move even a surviving cell.
      if (!pan && !grid.contains(button)) {
        button = cells[button.dataset.y]?.[button.dataset.x];
        if (!button || document.elementFromPoint(event.clientX, event.clientY) !== button) return;
      }
      gesture = {
        id: event.pointerId, pan, startX: event.clientX, startY: event.clientY,
        left: viewport.scrollLeft, top: viewport.scrollTop
      };
      viewport.setPointerCapture(event.pointerId);
      if (pan) return;
      button.focus({ preventScroll: true });
      gesture.value = !matrix[button.dataset.y][button.dataset.x];
      drawTo(button);
    });

    viewport.addEventListener("pointermove", event => {
      if (gesture?.id !== event.pointerId) return;
      if (gesture.pan) {
        viewport.scrollLeft = gesture.left + gesture.startX - event.clientX;
        viewport.scrollTop = gesture.top + gesture.startY - event.clientY;
        return;
      }
      const button = document.elementFromPoint(event.clientX, event.clientY)?.closest("button[data-x]");
      if (button && grid.contains(button)) drawTo(button);
      else gesture.last = null;
    });

    for (const name of ["lostpointercapture", "pointercancel", "pointerup"]) {
      viewport.addEventListener(name, event => {
        if (gesture?.id === event.pointerId) cancelGesture();
      });
    }

    grid.addEventListener("focusin", event => {
      if (!event.target.matches("button[data-x]")) return;
      currentCell.tabIndex = -1;
      currentCell = event.target;
      currentCell.tabIndex = 0;
    });

    grid.addEventListener("keydown", event => {
      if (!event.target.matches("button[data-x]")) return;
      let x = Number(event.target.dataset.x);
      let y = Number(event.target.dataset.y);
      const lastX = matrix[0].length - 1, lastY = matrix.length - 1;
      switch (event.key) {
        case "ArrowLeft": x = Math.max(0, x - 1); break;
        case "ArrowRight": x = Math.min(lastX, x + 1); break;
        case "ArrowUp": y = Math.max(0, y - 1); break;
        case "ArrowDown": y = Math.min(lastY, y + 1); break;
        case "Home": x = 0; if (event.ctrlKey) y = 0; break;
        case "End": x = lastX; if (event.ctrlKey) y = lastY; break;
        default: return;
      }
      event.preventDefault();
      cells[y][x].focus();
    });

    grid.addEventListener("click", event => {
      const button = event.target.closest("button[data-x]");
      if (!button || event.detail !== 0 || viewport.dataset.tool !== "draw") return;
      finishDimensionEdit();
      if (!grid.contains(button)) return;
      const x = Number(button.dataset.x), y = Number(button.dataset.y);
      paint(x, y, !matrix[y][x]);
      assess();
    });

    for (const field of [widthInput, heightInput]) {
      field.addEventListener("change", changeSize);
      field.addEventListener("keydown", event => {
        if (event.key === "Enter") field.blur();
      });
    }
    sample.addEventListener("change", () => {
      if (!sample.value) return;
      const size = sample.value === "stairs" ? 4 : 5;
      matrix = makeMatrix(size, size, (x, y) => x === y || (size === 4 && x === (y + 1) % 4));
      sample.value = "";
      showBoard();
      viewport.scrollTo(0, 0);
    });
    dialog.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (button?.dataset.tool) selectTool(button.dataset.tool);
      if (button?.dataset.action === "close") dialog.close();
      if (button === apply && result.draft) {
        onApply(result.draft);
        dialog.close();
      }
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right ||
          event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    });
    dialog.addEventListener("close", cancelGesture);

    function open(draft) {
      options = { name: "反推织样", warp: draft.warp, weft: draft.weft };
      dialog.style.setProperty("--iv-warp", draft.warp);
      dialog.style.setProperty("--iv-weft", draft.weft);
      matrix = makeMatrix(draft.threading.length, draft.treadling.length,
        (x, y) => globalThis.Loom.warpOnTop(draft, x, y));
      selectTool("draw");
      showBoard();
      dialog.showModal();
      viewport.scrollTo(0, 0);
      dialog.scrollTop = 0;
    }
    return { open };
  }
  globalThis.InverseEditor = { mount };
})();
