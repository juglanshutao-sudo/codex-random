(function () {
  "use strict";

  const views = {
    threading: {
      tab: "穿综", column: "经线", row: "综框", count: draft => draft.threading.length,
      help: "每列是一根经线。点选方格，把它穿入对应的综框。",
      active: (draft, x, shaft) => draft.threading[x] === shaft,
      change: (draft, x, shaft) => { draft.threading[x] = shaft; }
    },
    tieUp: {
      tab: "绑综", column: "踏板", row: "综框", count: () => 4,
      help: "每列是一块踏板。点选方格，连接或松开它要提起的综框。",
      active: (draft, x, shaft) => draft.tieUp[x][shaft],
      change: (draft, x, shaft) => { draft.tieUp[x][shaft] = !draft.tieUp[x][shaft]; }
    },
    treadling: {
      tab: "踏序", column: "纬线", row: "踏板", count: draft => draft.treadling.length,
      help: "从左到右读纬线的织入次序。点选方格，为这一纬选择踏板。",
      active: (draft, x, pedal) => draft.treadling[x] === pedal,
      change: (draft, x, pedal) => { draft.treadling[x] = pedal; }
    }
  };
  const viewNames = Object.keys(views);
  let instances = 0;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function mount(container, { getDraft, onChange }) {
    const id = "weaving-draft-" + (++instances);
    const root = element("div", "draft-editor");
    const bar = element("div", "de-bar");
    const tabs = element("div", "de-tabs");
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "意匠图编辑模式");
    const measure = element("span", "de-measure");
    bar.append(tabs, measure);

    const panel = element("div", "de-panel");
    panel.id = id + "-panel";
    panel.setAttribute("role", "tabpanel");
    const scroll = element("div", "de-scroll");
    const grid = element("table", "de-grid");
    grid.setAttribute("role", "grid");
    const head = element("thead");
    const body = element("tbody");
    grid.append(head, body);
    scroll.append(grid);
    const help = element("p", "de-help");
    help.id = id + "-help";
    grid.setAttribute("aria-describedby", help.id);
    panel.append(scroll, help);
    root.append(bar, panel);
    container.replaceChildren(root);

    let mode = "threading";
    let builtMode = "";
    let columns = 0;
    let cells = [];
    const positions = Object.fromEntries(viewNames.map(key => [key, { x: 0, y: 0 }]));
    const buttons = {};

    function activateTab(key, takeFocus) {
      mode = key;
      render();
      if (takeFocus) buttons[key].focus();
    }

    for (const [index, key] of viewNames.entries()) {
      const button = element("button", "de-tab", views[key].tab);
      button.type = "button";
      button.id = id + "-" + key;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-controls", panel.id);
      button.addEventListener("click", () => activateTab(key, false));
      button.addEventListener("keydown", event => {
        const destination = {
          ArrowLeft: (index + viewNames.length - 1) % viewNames.length,
          ArrowRight: (index + 1) % viewNames.length, Home: 0, End: viewNames.length - 1
        }[event.key];
        if (destination === undefined) return;
        event.preventDefault();
        activateTab(viewNames[destination], true);
      });
      buttons[key] = button;
      tabs.append(button);
    }

    function selectCell(x, y, focus) {
      const position = positions[mode];
      cells[position.y][position.x].tabIndex = -1;
      position.x = Math.max(0, Math.min(columns - 1, x));
      position.y = Math.max(0, Math.min(3, y));
      const cell = cells[position.y][position.x];
      cell.tabIndex = 0;
      if (focus) cell.focus();
    }

    function buildGrid(view, count) {
      const wasFocused = grid.contains(document.activeElement);
      builtMode = mode;
      columns = count;
      grid.style.setProperty("--de-cols", String(count));
      const position = positions[mode];
      position.x = Math.min(position.x, count - 1);
      const headers = element("tr");
      const corner = element("th", "de-corner", view.row);
      corner.scope = "col";
      headers.append(corner);
      for (let x = 0; x < count; x++) {
        const cell = element("th", "de-col-num", String(x + 1));
        cell.scope = "col";
        cell.setAttribute("aria-label", view.column + " " + (x + 1));
        headers.append(cell);
      }
      head.replaceChildren(headers);

      const rows = document.createDocumentFragment();
      cells = [];
      for (let y = 0; y < 4; y++) {
        const row = element("tr");
        const label = element("th", "de-row-num", String(4 - y));
        label.scope = "row";
        label.setAttribute("aria-label", view.row + " " + (4 - y));
        row.append(label);
        cells[y] = [];
        for (let x = 0; x < count; x++) {
          const slot = element("td");
          const cell = element("button", "de-cell");
          cell.type = "button";
          cell.dataset.x = String(x);
          cell.dataset.y = String(y);
          cell.setAttribute("aria-label", view.column + " " + (x + 1) + "，" + view.row + " " + (4 - y));
          cell.tabIndex = position.x === x && position.y === y ? 0 : -1;
          slot.append(cell);
          row.append(slot);
          cells[y].push(cell);
        }
        rows.append(row);
      }
      body.replaceChildren(rows);
      scroll.scrollLeft = 0;
      if (wasFocused) cells[position.y][position.x].focus();
    }

    function render() {
      const draft = getDraft();
      const view = views[mode];
      const count = view.count(draft);
      for (const key of viewNames) {
        buttons[key].setAttribute("aria-selected", String(key === mode));
        buttons[key].tabIndex = key === mode ? 0 : -1;
      }
      panel.setAttribute("aria-labelledby", buttons[mode].id);
      help.textContent = view.help;
      grid.setAttribute("aria-label", view.tab + "图，列为" + view.column + "，行为" + view.row);
      if (count !== columns || builtMode !== mode) buildGrid(view, count);
      for (let y = 0; y < 4; y++) {
        for (let x = 0; x < count; x++) {
          cells[y][x].setAttribute("aria-pressed", String(view.active(draft, x, 3 - y)));
        }
      }
      updateMeasure();
    }

    function updateMeasure() {
      const overflow = scroll.scrollWidth > scroll.clientWidth + 1;
      measure.textContent = views[mode].column + " × " + columns + (overflow ? " · 可横滑" : "");
    }

    grid.addEventListener("click", event => {
      const cell = event.target.closest(".de-cell");
      if (!cell) return;
      const x = Number(cell.dataset.x);
      const y = Number(cell.dataset.y);
      selectCell(x, y, false);
      const draft = getDraft();
      const view = views[mode];
      if (mode !== "tieUp" && view.active(draft, x, 3 - y)) return;
      const next = window.Loom.clone(draft);
      view.change(next, x, 3 - y);
      onChange(next);
      render();
    });

    grid.addEventListener("keydown", event => {
      if (!event.target.matches(".de-cell")) return;
      const x = Number(event.target.dataset.x);
      const y = Number(event.target.dataset.y);
      const moves = {
        ArrowLeft: [x - 1, y], ArrowRight: [x + 1, y],
        ArrowUp: [x, y - 1], ArrowDown: [x, y + 1],
        Home: [0, event.ctrlKey ? 0 : y], End: [columns - 1, event.ctrlKey ? 3 : y]
      };
      if (!moves[event.key]) return;
      event.preventDefault();
      selectCell(...moves[event.key], true);
    });

    render();
    if ("ResizeObserver" in window) new ResizeObserver(updateMeasure).observe(scroll);
    return { render, focus: () => selectCell(0, 0, true) };
  }

  window.DraftEditor = { mount };
})();
