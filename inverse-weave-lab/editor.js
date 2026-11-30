(() => {
  "use strict";

  const modes = {
    tieup: {
      title: "提综", column: "踏板", row: "综框",
      hint: "点选格子，切换对应综框的提起或落下。"
    },
    threading: {
      title: "穿综", column: "经线", row: "综框", unit: "一根经线",
      hint: "每列是一根经线，点选它穿过的综框。"
    },
    treadling: {
      title: "踏序", column: "纬线", row: "踏板", unit: "一纬",
      hint: "每列是一纬，点选引纬时踩下的踏板。"
    }
  };
  let editorCount = 0;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(className, text) {
    const node = element("button", className, text);
    node.type = "button";
    return node;
  }

  function makePanel(key, id) {
    const info = modes[key];
    const panel = element("div", "de-panel");
    panel.dataset.mode = key;
    panel.id = id + "-panel-" + key;
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", id + "-tab-" + key);
    panel.hidden = key !== "tieup";

    const plot = element("div", "de-plot");
    const axis = element("span", "de-axis-y", info.row);
    axis.setAttribute("aria-hidden", "true");
    const strip = element("div", "de-strip");
    const table = element("table", "de-table");
    table.setAttribute("role", "grid");
    table.setAttribute("aria-label", info.title + "表");
    const caption = table.createCaption();
    caption.textContent = info.column;
    strip.append(table);
    plot.append(axis, strip);
    panel.append(plot);

    let count, minus, plus;
    if (key === "tieup") {
      const legend = element("div", "de-legend");
      legend.append(element("span", "de-lifted", "提起"), element("span", "de-lowered", "落下"));
      plot.append(legend);
    } else {
      const lengths = element("div", "de-length");
      minus = button("de-adjust", "−");
      minus.dataset.adjust = "-1";
      minus.setAttribute("aria-label", "减少" + info.unit);
      plus = button("de-adjust", "+");
      plus.dataset.adjust = "1";
      plus.setAttribute("aria-label", "增加" + info.unit);
      count = element("span", "de-count");
      lengths.append(element("span", "de-length-label", "循环长度"), minus, count, plus);
      panel.append(lengths);
    }

    const hint = element("p", "de-hint", info.hint);
    hint.id = id + "-hint-" + key;
    table.setAttribute("aria-describedby", hint.id);
    panel.append(hint);
    return { panel, table, strip, count, minus, plus, columns: 0, cells: [] };
  }

  function buildCells(view, key, columns) {
    const info = modes[key];
    view.table.deleteTHead();
    if (view.table.tBodies.length) view.table.tBodies[0].remove();
    const header = view.table.createTHead().insertRow();
    header.append(element("td", "de-origin"));
    for (let column = 0; column < columns; column++) {
      const label = element("th", "de-column", column + 1);
      label.scope = "col";
      header.append(label);
    }
    const body = view.table.createTBody();
    view.cells = [];
    // Shaft 1 sits at the bottom edge of a traditional tie-up chart.
    for (let row = 3; row >= 0; row--) {
      const line = body.insertRow();
      const label = element("th", "de-row", row + 1);
      label.scope = "row";
      line.append(label);
      view.cells[row] = [];
      for (let column = 0; column < columns; column++) {
        const cell = button("de-cell");
        cell.dataset.row = row;
        cell.dataset.column = column;
        cell.tabIndex = row === 3 && column === 0 ? 0 : -1;
        cell.setAttribute("aria-label", info.column + " " + (column + 1) + "，" + info.row + " " + (row + 1));
        line.insertCell().append(cell);
        view.cells[row].push(cell);
      }
    }
    view.columns = columns;
  }

  function mount(container, onChange) {
    const id = "draft-editor-" + (++editorCount);
    const root = element("div", "de-root");
    const tablist = element("div", "de-tabs");
    const status = element("span", "de-status");
    status.setAttribute("role", "status");
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "织谱编辑方式");
    root.append(tablist);
    container.replaceChildren(root);
    const views = {};
    let active = "tieup";
    let draft;

    function render(next) {
      draft = next;
      const view = views[active];
      const columns = active === "tieup" ? 4 : draft[active].length;
      if (view.columns !== columns) {
        const focused = document.activeElement;
        const hadCellFocus = view.table.contains(focused) && focused.classList.contains("de-cell");
        buildCells(view, active, columns);
        if (hadCellFocus) {
          view.cells[Number(focused.dataset.row)][Math.min(Number(focused.dataset.column), columns - 1)].focus();
        }
      }
      view.cells.forEach((cells, row) => {
        cells.forEach((cell, column) => {
          const selected = active === "tieup" ? draft.tieup[column][row] : draft[active][column] === row;
          cell.setAttribute("aria-pressed", String(selected));
        });
      });
      if (view.count) {
        view.count.textContent = columns;
        view.minus.disabled = columns === 1;
        view.plus.disabled = columns === 64;
      }
    }

    function selectTab(key) {
      active = key;
      for (const [name, view] of Object.entries(views)) {
        const selected = name === key;
        view.tab.setAttribute("aria-selected", String(selected));
        view.tab.tabIndex = selected ? 0 : -1;
        view.panel.hidden = !selected;
      }
      if (draft) render(draft);
    }

    function revealTie(treadle, shaft) {
      if (!draft) return;
      selectTab("tieup");
      const cell = views.tieup.cells[shaft]?.[treadle];
      if (!cell) return;
      cell.classList.add("de-revealed");
      cell.focus({ preventScroll: true });
    }

    for (const [key, info] of Object.entries(modes)) {
      const view = makePanel(key, id);
      const tab = button("de-tab", info.title);
      tab.id = id + "-tab-" + key;
      tab.dataset.mode = key;
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", view.panel.id);
      view.tab = tab;
      views[key] = view;
      tablist.append(tab);
      root.append(view.panel);
    }
    root.append(status);
    selectTab(active);

    tablist.addEventListener("keydown", event => {
      const keys = Object.keys(modes);
      const index = keys.indexOf(active);
      const destinations = {
        ArrowLeft: (index + keys.length - 1) % keys.length,
        ArrowRight: (index + 1) % keys.length,
        Home: 0,
        End: keys.length - 1
      };
      if (!Object.hasOwn(destinations, event.key)) return;
      event.preventDefault();
      const key = keys[destinations[event.key]];
      selectTab(key);
      views[key].tab.focus();
    });

    root.addEventListener("click", event => {
      const control = event.target.closest("button");
      if (!control) return;
      if (control.dataset.mode) {
        selectTab(control.dataset.mode);
        return;
      }
      if (!draft) return;
      const view = views[active];
      if (control.classList.contains("de-cell")) {
        control.classList.remove("de-revealed");
        const row = Number(control.dataset.row);
        const column = Number(control.dataset.column);
        if (active !== "tieup" && draft[active][column] === row) return;
        const next = globalThis.Loom.clone(draft);
        if (active === "tieup") next.tieup[column][row] = !next.tieup[column][row];
        else next[active][column] = row;
        onChange(next);
        const info = modes[active];
        const position = info.column + " " + (column + 1) + "，" + info.row + " " + (row + 1);
        status.textContent = active === "tieup"
          ? position + (next.tieup[column][row] ? " 已提起" : " 已落下")
          : position + " 已选定";
      } else if (control.dataset.adjust && !control.disabled) {
        const next = globalThis.Loom.clone(draft);
        const sequence = next[active];
        if (control === view.plus) sequence.push(sequence[sequence.length - 1]);
        else sequence.pop();
        onChange(next);
        status.textContent = modes[active].title + "循环长度为 " + sequence.length;
        view.strip.scrollLeft = view.strip.scrollWidth;
        if (control.disabled) (control === view.plus ? view.minus : view.plus).focus();
      }
    });

    root.addEventListener("focusin", event => {
      if (!event.target.classList.contains("de-cell")) return;
      const previous = views[active].table.querySelector('button[tabindex="0"]');
      if (previous) previous.tabIndex = -1;
      event.target.tabIndex = 0;
    });
    root.addEventListener("focusout", event => {
      event.target.classList.remove("de-revealed");
    });

    root.addEventListener("keydown", event => {
      if (!event.target.classList.contains("de-cell")) return;
      const view = views[active];
      let row = Number(event.target.dataset.row);
      let column = Number(event.target.dataset.column);
      switch (event.key) {
        case "ArrowLeft": column = Math.max(0, column - 1); break;
        case "ArrowRight": column = Math.min(view.columns - 1, column + 1); break;
        case "ArrowUp": row = Math.min(3, row + 1); break;
        case "ArrowDown": row = Math.max(0, row - 1); break;
        case "Home": column = 0; if (event.ctrlKey) row = 3; break;
        case "End": column = view.columns - 1; if (event.ctrlKey) row = 0; break;
        default: return;
      }
      event.preventDefault();
      view.cells[row][column].focus();
    });
    return { render, revealTie };
  }

  globalThis.DraftEditor = { mount };
})();
