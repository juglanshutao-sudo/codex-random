(() => {
  "use strict";

  const views = [
    {
      key: "threading", label: "穿综", help: "点击方格，为每根经纱选择一片综框。",
      thread: "经纱", colors: "warpColors", row: "综框", column: "经纱序号", unit: "根"
    },
    {
      key: "tieup", label: "绑综", help: "点击交点，切换踏板与综框之间的连接。",
      row: "综框", column: "踏板"
    },
    {
      key: "treadling", label: "踩踏", help: "点击方格，为每一纬选择要踩下的踏板。",
      thread: "纬纱", colors: "weftColors", row: "踏板", column: "纬序", unit: "梭"
    }
  ];
  const standardColors = ["#34434d", "#e8deca", "#963f35", "#b49250", "#66775a", "#393830"];
  let nextId = 0;

  function make(tag, className, content) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (content !== undefined) element.textContent = content;
    return element;
  }

  function button(className, label, action, focusKey) {
    const el = make("button", className);
    el.type = "button";
    el.dataset.action = action;
    el.dataset.focus = focusKey;
    el.setAttribute("aria-label", label);
    el.title = label;
    return el;
  }

  function mount(host, options = {}) {
    const id = "weave-editor-" + (++nextId);
    let tab = 0;
    let draft;
    const brushes = {};
    const positions = {};
    const chipPositions = {};
    host.classList.add("weave-editor");

    const view = () => views[tab];
    const size = () => tab === 1 ? 4 : draft[view().key].length;
    const brush = () => brushes[view().key] || draft[view().colors][0];
    const modelRow = visible => tab === 2 ? visible : 3 - visible;

    function tabBar() {
      const bar = make("div", "we-tabs");
      bar.setAttribute("role", "tablist");
      bar.setAttribute("aria-label", "编辑项目");
      views.forEach((item, index) => {
        const el = button("we-tab", item.label, "tab", "tab-" + index);
        el.textContent = item.label;
        el.id = id + "-tab-" + index;
        el.dataset.index = index;
        el.setAttribute("role", "tab");
        el.setAttribute("aria-selected", String(index === tab));
        el.setAttribute("aria-controls", id + "-panel");
        el.tabIndex = index === tab ? 0 : -1;
        bar.append(el);
      });
      return bar;
    }

    function quantityControl() {
      const item = view();
      const quantity = make("div", "we-quantity");
      quantity.setAttribute("role", "group");
      quantity.setAttribute("aria-label", item.thread + "数量");
      quantity.append(make("span", "we-quantity-label", item.thread + "数量"));
      const minus = button("we-step", "减少一" + item.unit + item.thread, "shrink", "shrink");
      minus.textContent = "−";
      minus.disabled = size() <= 4;
      const numeric = make("span", "we-quantity-value", size());
      numeric.setAttribute("aria-live", "polite");
      const plus = button("we-step", "增加一" + item.unit + item.thread, "grow", "grow");
      plus.textContent = "+";
      plus.disabled = size() >= 32;
      quantity.append(minus, numeric, plus);
      return quantity;
    }

    function grid() {
      const item = view();
      const count = size();
      const wrapper = make("div", "we-grid-scroll");
      const table = make("table", "we-matrix");
      table.setAttribute("role", "grid");
      table.setAttribute("aria-label", item.label + "编辑格");
      const head = table.createTHead();
      const labels = head.insertRow();
      const corner = make("th", "we-axis", item.column);
      corner.scope = "col";
      labels.append(corner);
      for (let col = 0; col < count; col++) {
        const label = make("th", "we-index", col + 1);
        label.scope = "col";
        labels.append(label);
      }

      const body = table.createTBody();
      const cursor = positions[item.key] || [0, 0];
      const activeCol = Math.min(cursor[1], count - 1);
      for (let row = 0; row < 4; row++) {
        const tr = body.insertRow();
        const shaft = modelRow(row);
        const axis = make("th", "we-axis", item.row + " " + (shaft + 1));
        axis.scope = "row";
        tr.append(axis);
        for (let col = 0; col < count; col++) {
          const isOn = tab === 1 ? draft.tieup[col][shaft] : draft[item.key][col] === shaft;
          const name = tab === 1 ? "踏板 " + (col + 1) : "第 " + (col + 1) + " " + item.unit + item.thread;
          const el = button("we-site", name + "，" + item.row + " " + (shaft + 1), "cell", "cell-" + row + "-" + col);
          el.dataset.row = row;
          el.dataset.col = col;
          el.setAttribute("aria-pressed", String(isOn));
          el.tabIndex = row === cursor[0] && col === activeCol ? 0 : -1;
          tr.insertCell().append(el);
        }
      }
      if (tab !== 1) {
        const tr = table.createTFoot().insertRow();
        const axis = make("th", "we-axis", item.thread + "色");
        axis.scope = "row";
        tr.append(axis);
        const activeChip = Math.min(chipPositions[item.key] || 0, count - 1);
        draft[item.colors].forEach((color, col) => {
          const chip = button("we-thread-color", "为第 " + (col + 1) + " " + item.unit + item.thread + "换色，当前 " + color,
            "chip", "chip-" + col);
          chip.dataset.col = col;
          chip.style.setProperty("--we-swatch", color);
          chip.tabIndex = col === activeChip ? 0 : -1;
          tr.insertCell().append(chip);
        });
      }
      wrapper.append(table);
      return wrapper;
    }

    function palette() {
      const current = brush().toLowerCase();
      const form = make("div", "we-palette");
      const item = view();
      form.setAttribute("role", "group");
      form.setAttribute("aria-label", item.thread + "画笔");
      form.append(make("span", "we-palette-label", item.thread + "画笔"));
      const colors = new Set([...draft[item.colors], ...standardColors].map(color => color.toLowerCase()));
      const holder = make("div", "we-swatches");
      for (const color of Array.from(colors).slice(0, 8)) {
        const swatch = button("we-preset", "选择颜色 " + color, "preset", "preset-" + color);
        swatch.style.setProperty("--we-swatch", color);
        swatch.dataset.color = color;
        swatch.setAttribute("aria-pressed", String(color === current));
        holder.append(swatch);
      }
      const label = make("label", "we-custom");
      const picker = make("input");
      picker.type = "color";
      picker.dataset.focus = "picker";
      picker.setAttribute("aria-label", "自定义" + item.thread + "画笔颜色");
      picker.value = current;
      label.append(picker, document.createTextNode("自选色"));
      form.append(holder, label, make("span", "we-color-tip", "选色后，点击上方色格涂色。"));
      return form;
    }

    function focusKey(key, scroll = false) {
      if (!key) return;
      const cells = /^(cell-\d-|chip-)(\d+)$/.exec(key);
      if (cells) key = cells[1] + Math.min(Number(cells[2]), size() - 1);
      let target = Array.from(host.querySelectorAll("[data-focus]")).find(el => el.dataset.focus === key);
      if (target?.disabled) {
        const alternate = key === "grow" ? "shrink" : "grow";
        target = host.querySelector('[data-focus="' + alternate + '"]');
      }
      if (!target) return;
      target.focus({ preventScroll: true });
      const scroller = target.closest(".we-grid-scroll");
      if (scroll && scroller) {
        const edge = scroller.getBoundingClientRect();
        const rect = target.getBoundingClientRect();
        const axisWidth = scroller.querySelector(".we-axis").offsetWidth;
        if (rect.right > edge.right) scroller.scrollLeft += rect.right - edge.right;
        else if (rect.left < edge.left + axisWidth) scroller.scrollLeft += rect.left - edge.left - axisWidth;
      }
    }

    function redraw(key) {
      if (!draft) return;
      const focused = key || (host.contains(document.activeElement) && document.activeElement.dataset.focus);
      const beforeScroll = host.querySelector(".we-grid-scroll")?.scrollLeft || 0;
      const panel = make("div", "we-panel");
      panel.id = id + "-panel";
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", id + "-tab-" + tab);
      const controls = make("div", "we-controls");
      controls.append(make("p", "we-help", view().help));
      if (tab !== 1) controls.append(quantityControl());
      panel.append(controls, grid());
      if (tab !== 1) panel.append(palette());
      host.replaceChildren(tabBar(), panel);
      host.querySelector(".we-grid-scroll").scrollLeft = beforeScroll;
      focusKey(focused);
    }

    function commit(changes, key) {
      draft = { ...draft, ...changes };
      redraw(key);
      options.onChange?.(draft);
    }

    function activateTab(index) {
      tab = index;
      redraw("tab-" + tab);
    }

    host.addEventListener("click", event => {
      const el = event.target.closest("button[data-action]");
      if (!el || !host.contains(el) || el.disabled || !draft) return;
      const action = el.dataset.action;
      const item = view();
      const col = Number(el.dataset.col);
      const row = Number(el.dataset.row);
      const key = el.dataset.focus;
      if (action === "tab") {
        activateTab(Number(el.dataset.index));
      } else if (action === "preset") {
        brushes[item.key] = el.dataset.color;
        redraw(key);
      } else if (action === "chip") {
        chipPositions[item.key] = col;
        if (draft[item.colors][col].toLowerCase() === brush().toLowerCase()) {
          redraw(key);
          return;
        }
        const colors = draft[item.colors].slice();
        colors[col] = brush();
        commit({ [item.colors]: colors }, key);
      } else if (action === "cell") {
        positions[item.key] = [row, col];
        const shaft = modelRow(row);
        if (tab === 1) {
          const tieup = draft.tieup.map(pedals => pedals.slice());
          tieup[col][shaft] = !tieup[col][shaft];
          commit({ tieup }, key);
        } else {
          if (draft[item.key][col] === shaft) {
            redraw(key);
            return;
          }
          const sequence = draft[item.key].slice();
          sequence[col] = shaft;
          commit({ [item.key]: sequence }, key);
        }
      } else if (action === "shrink" || action === "grow") {
        const seq = draft[item.key].slice();
        const colors = draft[item.colors].slice();
        if (action === "shrink") {
          if (seq.length <= 4) return;
          seq.pop();
          colors.pop();
        } else {
          if (seq.length >= 32) return;
          seq.push(seq[seq.length - 1]);
          colors.push(colors[colors.length - 1]);
        }
        commit({ [item.key]: seq, [item.colors]: colors }, key);
        options.onNotice?.(item.thread + "数量已调整为 " + seq.length + "。");
      }
    });

    host.addEventListener("change", event => {
      if (event.target.dataset.focus !== "picker") return;
      brushes[view().key] = event.target.value;
      redraw("picker");
    });

    host.addEventListener("keydown", event => {
      const el = event.target;
      const action = el.dataset.action;
      if (!["tab", "cell", "chip"].includes(action)) return;
      const key = event.key;
      if (!["Home", "End", "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(key)) return;
      let row = Number(el.dataset.row) || 0;
      let col = Number(el.dataset.col) || 0;
      if (action === "tab") {
        if (["ArrowUp", "ArrowDown"].includes(key)) return;
        event.preventDefault();
        let index = tab;
        if (key === "Home") index = 0;
        if (key === "End") index = 2;
        if (key === "ArrowLeft") index = (tab + 2) % 3;
        if (key === "ArrowRight") index = (tab + 1) % 3;
        activateTab(index);
        return;
      }
      event.preventDefault();
      if (key === "Home") col = 0;
      if (key === "End") col = size() - 1;
      if (key === "ArrowLeft") col = Math.max(0, col - 1);
      if (key === "ArrowRight") col = Math.min(size() - 1, col + 1);
      let nextAction = action;
      if (key === "ArrowUp") {
        if (action === "chip") { nextAction = "cell"; row = 3; }
        else row = Math.max(0, row - 1);
      }
      if (key === "ArrowDown" && action === "cell") {
        if (row === 3 && tab !== 1) nextAction = "chip";
        else row = Math.min(3, row + 1);
      }
      const selector = nextAction === "chip" ? "chip-" + col : "cell-" + row + "-" + col;
      if (nextAction === "chip") chipPositions[view().key] = col;
      else positions[view().key] = [row, col];
      const last = host.querySelector('button[data-action="' + nextAction + '"][tabindex="0"]');
      if (last) last.tabIndex = -1;
      host.querySelector('[data-focus="' + selector + '"]').tabIndex = 0;
      focusKey(selector, true);
    });

    return {
      render(nextDraft) {
        draft = nextDraft;
        redraw();
      }
    };
  }

  globalThis.DraftEditor = { mount };
})();
