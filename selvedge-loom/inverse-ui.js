(function () {
  "use strict";

  function element(tag, className, value) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value !== undefined) node.textContent = value;
    return node;
  }

  function mount(dialog, { getDraft, onSave }) {
    dialog.classList.add("inverse-editor");
    dialog.innerHTML = `
      <div class="dialog-header"><h2 id="inverse-title">反推织谱</h2>
        <button type="button" class="iv-close" aria-label="关闭反推织谱">关闭</button></div>
      <div class="iv-body">
        <section class="iv-drawing" aria-labelledby="iv-pattern-title">
          <h3 id="iv-pattern-title">目标组织图</h3>
          <p class="iv-intro">把想织的经纬交点画下来，看四综织机能否复现。</p>
          <div class="iv-templates" role="group" aria-label="载入起始图案">
            <button type="button" data-pattern="source">当前织样</button>
            <button type="button" data-pattern="plain">平纹</button>
            <button type="button" data-pattern="satin">五枚缎纹</button>
          </div>
          <div class="iv-tools"><div class="iv-size"><label>经线数 <select data-axis="x"></select></label>
            <label>纬线数 <select data-axis="y"></select></label></div>
            <div class="iv-history" role="group" aria-label="目标组织图历史">
              <button type="button" data-history="undo" title="撤销图案修改（Ctrl / ⌘ + Z）">撤销</button>
              <button type="button" data-history="redo" title="重做图案修改（Ctrl / ⌘ + Shift + Z）">重做</button>
            </div></div>
          <div class="iv-viewport" role="region" aria-label="目标组织图滚动区域"><table class="iv-table" role="grid" aria-label="编辑经纬交点" aria-describedby="iv-grid-help"><thead></thead><tbody></tbody></table></div>
          <div class="iv-key"><span><i></i>经线在上</span><span><i></i>纬线在上</span></div>
          <p id="iv-grid-help" class="iv-help">点按格子翻转交点。鼠标可拖涂。方向键移格，空格或回车翻转。</p>
        </section>
        <section class="iv-solution" aria-labelledby="iv-analysis-title">
          <h3 id="iv-analysis-title">最低织机配置</h3>
          <div class="iv-metrics" aria-live="polite" aria-atomic="true"><div><strong data-metric="shafts"></strong><span>片综框</span></div><div><strong data-metric="treadles"></strong><span>块踏板</span></div></div>
          <div class="iv-verdict" role="status" aria-live="polite"></div>
          <div class="iv-evidence"></div>
          <div class="iv-save">
            <label for="iv-name">织样名称</label><input id="iv-name" maxlength="100" required autocomplete="off" aria-describedby="iv-name-error">
            <div class="iv-error" id="iv-name-error" role="status"></div>
            <button type="button" class="button primary iv-submit">生成并保存织样</button>
          </div>
        </section>
      </div>`;
    const find = selector => dialog.querySelector(selector);
    const table = find(".iv-table"), header = find("thead"), body = find("tbody");
    const view = find(".iv-viewport"), verdict = find(".iv-verdict"), evidence = find(".iv-evidence");
    const nameInput = find("#iv-name"), save = find(".iv-submit"), error = find(".iv-error");
    const xSize = find('[data-axis="x"]'), ySize = find('[data-axis="y"]');
    const undo = find('[data-history="undo"]'), redo = find('[data-history="redo"]');
    const past = [], future = [];
    let matrix, source, result, cells, cursorX = 0, cursorY = 0;
    let baseTitle = "", customTitle = false;
    let drag = null;
    let ignoreClick = false;

    for (const select of [xSize, ySize]) {
      for (let size = 1; size <= 24; size++) {
        const option = element("option", "", String(size));
        option.value = String(size);
        select.append(option);
      }
      select.addEventListener("change", () => {
        const old = matrix;
        changeMatrix(Array.from({ length: +ySize.value }, (_, y) =>
          Array.from({ length: +xSize.value }, (_, x) => old[y]?.[x] ?? false)));
      });
    }

    function buildGrid() {
      const width = matrix[0].length, height = matrix.length;
      const row = element("tr");
      row.append(element("th", "iv-origin", "纬／经"));
      for (let x = 0; x < width; x++) {
        const label = element("th", "", String(x + 1));
        label.scope = "col";
        row.append(label);
      }
      header.replaceChildren(row);
      const rows = document.createDocumentFragment();
      cells = [];
      for (let y = 0; y < height; y++) {
        const row = element("tr");
        const label = element("th", "iv-row-number", String(y + 1));
        label.scope = "row";
        row.append(label);
        cells[y] = [];
        for (let x = 0; x < width; x++) {
          const slot = element("td"), cell = element("button", "iv-cell");
          cell.type = "button";
          cell.dataset.x = String(x);
          cell.dataset.y = String(y);
          cell.tabIndex = x === cursorX && y === cursorY ? 0 : -1;
          cell.setAttribute("aria-label", "第" + (y + 1) + "纬，第" + (x + 1) + "经，经线在上");
          cell.setAttribute("aria-pressed", String(matrix[y][x]));
          slot.append(cell);
          row.append(slot);
          cells[y].push(cell);
        }
        rows.append(row);
      }
      body.replaceChildren(rows);
    }

    function loadMatrix(next) {
      matrix = next;
      drag = null;
      ignoreClick = false;
      cursorX = Math.min(cursorX, matrix[0].length - 1);
      cursorY = Math.min(cursorY, matrix.length - 1);
      xSize.value = String(matrix[0].length);
      ySize.value = String(matrix.length);
      buildGrid();
      analyze();
    }

    function generatedTitle(base) {
      return base.slice(0, 95).replace(/[\uD800-\uDBFF]$/u, "") + " · 反推";
    }

    function updateHistory() {
      undo.disabled = !past.length;
      redo.disabled = !future.length;
    }

    function snapshot() {
      return { matrix: matrix.map(row => row.slice()), title: baseTitle };
    }

    function record() {
      past.push(snapshot());
      if (past.length > 40) past.shift();
      future.length = 0;
      updateHistory();
    }

    function changeMatrix(next, nextTitle = baseTitle) {
      const changed = JSON.stringify(next) !== JSON.stringify(matrix) || nextTitle !== baseTitle;
      if (changed) record();
      baseTitle = nextTitle;
      if (!customTitle) nameInput.value = generatedTitle(baseTitle);
      loadMatrix(next);
    }

    function traverse(from, to) {
      if (!from.length) return false;
      const needsFocus = table.contains(document.activeElement);
      to.push(snapshot());
      const next = from.pop();
      baseTitle = next.title;
      if (!customTitle) nameInput.value = generatedTitle(baseTitle);
      loadMatrix(next.matrix);
      updateHistory();
      if (needsFocus) setCursor(cursorX, cursorY, true);
      return true;
    }
    undo.addEventListener("click", () => traverse(past, future));
    redo.addEventListener("click", () => traverse(future, past));
    dialog.addEventListener("keydown", event => {
      if (!(event.ctrlKey || event.metaKey) || event.altKey || event.key.toLowerCase() !== "z") return;
      if (event.target.closest("input,textarea,select,[contenteditable=true]")) return;
      const changed = event.shiftKey ? traverse(future, past) : traverse(past, future);
      if (changed) event.preventDefault();
    });

    function groupSection(label, groups, axis) {
      const block = element("div", "iv-groups"), list = element("ol");
      block.append(element("h4", "", label));
      groups.forEach((indices, i) => {
        const li = element("li");
        li.append(element("b", "", String(i + 1)), element("span", "", axis + " " + indices.map(v => v + 1).join("、")));
        list.append(li);
      });
      block.append(list);
      return block;
    }

    function conflict(groups, axis, machinePart) {
      const positions = groups.slice(0, 5).map(indices => indices[0] + 1);
      return element("p", "iv-proof", axis + " " + positions.join("、") +
        " 的升降序列互不相同，仅这五根就至少需要五" + machinePart + "。");
    }

    function nameMessage() {
      const title = nameInput.value.trim();
      if (!title) return "请为新织样取一个名字。";
      if (title.length > 100 || /[\u0000-\u001f\u007f]/.test(title)) return "名称须为 1 至 100 个可显示字符。";
      return "";
    }

    function checkName() {
      const message = nameMessage();
      nameInput.setCustomValidity(message);
      nameInput.setAttribute("aria-invalid", String(Boolean(message)));
      error.textContent = message;
      save.disabled = !result?.feasible || !!message;
    }

    function analyze() {
      result = InverseLoom.analyze(matrix);
      for (const key of ["shafts", "treadles"]) {
        const metric = find('[data-metric="' + key + '"]');
        if (metric.textContent !== String(result[key])) metric.textContent = String(result[key]);
      }
      const message = result.feasible ? "四综四踏可织" : "超出四综四踏容量";
      if (verdict.textContent !== message) verdict.textContent = message;
      verdict.classList.toggle("iv-impossible", !result.feasible);
      evidence.replaceChildren();
      if (result.feasible) {
        evidence.append(groupSection("综框穿经", result.warpGroups, "经"),
          groupSection("踏板织纬", result.pickGroups, "纬"));
      } else {
        evidence.append(element("h4", "", "无法合并的交织序列"));
        if (result.shafts > 4) evidence.append(conflict(result.warpGroups, "经线", "片综框"));
        if (result.treadles > 4) evidence.append(conflict(result.pickGroups, "纬线", "块踏板"));
      }
      checkName();
    }

    function setCursor(x, y, focus) {
      cells[cursorY][cursorX].tabIndex = -1;
      cursorX = Math.max(0, Math.min(x, matrix[0].length - 1));
      cursorY = Math.max(0, Math.min(y, matrix.length - 1));
      const cell = cells[cursorY][cursorX];
      cell.tabIndex = 0;
      if (focus) cell.focus();
    }

    function paint(cell, value, stroke) {
      const x = +cell.dataset.x, y = +cell.dataset.y;
      if (value === matrix[y][x]) return;
      if (!stroke?.recorded) {
        record();
        if (stroke) stroke.recorded = true;
      }
      matrix[y][x] = value;
      cell.setAttribute("aria-pressed", String(value));
      analyze();
    }

    function eventCell(event) {
      const cell = event.target.closest(".iv-cell");
      return cell && table.contains(cell) ? cell : null;
    }

    table.addEventListener("pointerdown", event => {
      const cell = eventCell(event);
      ignoreClick = false;
      if (!cell || event.pointerType !== "mouse" || event.button !== 0) return;
      const x = +cell.dataset.x, y = +cell.dataset.y;
      setCursor(x, y, true);
      drag = { value: !matrix[y][x], cell };
    });
    table.addEventListener("pointerover", event => {
      if (!drag || !(event.buttons & 1)) { drag = null; return; }
      const cell = eventCell(event);
      if (!cell || cell === drag.cell) return;
      paint(drag.cell, drag.value, drag);
      paint(cell, drag.value, drag);
      drag.cell = cell;
      ignoreClick = true;
    });
    document.addEventListener("pointerup", () => { drag = null; });
    table.addEventListener("pointercancel", () => { drag = null; });
    table.addEventListener("click", event => {
      const cell = eventCell(event);
      if (!cell) return;
      if (ignoreClick && event.detail) { ignoreClick = false; return; }
      const x = +cell.dataset.x, y = +cell.dataset.y;
      setCursor(x, y, false);
      paint(cell, !matrix[y][x]);
    });
    table.addEventListener("keydown", event => {
      const cell = eventCell(event);
      if (!cell) return;
      const x = +cell.dataset.x, y = +cell.dataset.y;
      const moves = { ArrowLeft: [x - 1, y], ArrowRight: [x + 1, y],
        ArrowUp: [x, y - 1], ArrowDown: [x, y + 1], Home: [0, event.ctrlKey ? 0 : y],
        End: [matrix[0].length - 1, event.ctrlKey ? matrix.length - 1 : y] };
      if (!moves[event.key]) return;
      event.preventDefault();
      setCursor(...moves[event.key], true);
    });
    dialog.querySelectorAll("[data-pattern]").forEach(button => {
      button.addEventListener("click", () => {
        const pattern = button.dataset.pattern;
        let next;
        if (pattern === "source") next = InverseLoom.fromDraft(source);
        else {
          const size = pattern === "satin" ? 5 : 4;
          next = Array.from({ length: size }, (_, y) => Array.from({ length: size }, (_, x) =>
            pattern === "satin" ? x !== (2 * y) % 5 : (x + y) % 2 === 0));
        }
        cursorX = cursorY = 0;
        const title = pattern === "source" ? source.name : pattern === "satin" ? "五枚缎纹" : "平纹";
        changeMatrix(next, title);
        view.scrollLeft = view.scrollTop = 0;
      });
    });
    nameInput.addEventListener("input", () => {
      customTitle = nameInput.value !== generatedTitle(baseTitle);
      checkName();
    });
    save.addEventListener("click", () => {
      if (!result.feasible || nameMessage()) return;
      const repeat = (colors, count) => Array.from({ length: count }, (_, i) => colors[i % colors.length]);
      try {
        const next = InverseLoom.synthesize(matrix, { name: nameInput.value.trim(),
          warpColors: repeat(source.warpColors, matrix[0].length),
          weftColors: repeat(source.weftColors, matrix.length) });
        onSave(next);
        dialog.close();
      } catch (reason) {
        error.textContent = reason.message || "生成失败，请重试。";
      }
    });
    find(".iv-close").addEventListener("click", () => dialog.close());
    return {
      open() {
        source = getDraft();
        cursorX = cursorY = 0;
        past.length = future.length = 0;
        updateHistory();
        baseTitle = source.name;
        customTitle = false;
        nameInput.value = generatedTitle(baseTitle);
        loadMatrix(InverseLoom.fromDraft(source));
        dialog.showModal();
        view.scrollTop = view.scrollLeft = 0;
      }
    };
  }

  window.InverseEditor = { mount };
})();
