/* global Loom */
(function () {
  "use strict";

  const axes = {
    warp: { title: "经线", field: "warpColors" },
    weft: { title: "纬线", field: "weftColors" }
  };

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function picker(axis, color, index, grouped) {
    const name = axes[axis].title;
    const position = grouped ? name + "中所有 " + color.toUpperCase() + " 色纱线" :
      name + "第 " + (index + 1) + " 根，" + color.toUpperCase();
    const label = element("label", grouped ? "yarn-batch" : "yarn-thread");
    const input = element("input", "yarn-color");
    input.type = "color";
    input.value = color;
    input.dataset.axis = axis;
    input.dataset.index = String(index);
    input.dataset.original = color;
    input.dataset.batch = String(grouped);
    input.setAttribute("aria-label", "修改" + position);
    input.title = "修改" + position;
    label.append(input);
    if (!grouped) label.append(element("span", "yarn-number", String(index + 1)));
    return label;
  }

  function mount(container, { getDraft, onChange }) {
    const panel = element("div", "yarn-editor");
    const groups = {};
    for (const [key, axis] of Object.entries(axes)) {
      const row = element("div", "yarn-row");
      const colors = element("div", "yarn-colors");
      colors.setAttribute("role", "group");
      colors.setAttribute("aria-label", axis.title + "整组配色");
      row.append(element("span", "yarn-axis", axis.title), colors);
      groups[key] = colors;
      panel.append(row);
    }

    const details = element("details", "yarn-details");
    const summary = element("summary", "yarn-summary", "逐根配色");
    const controls = element("div", "yarn-controls");
    const direction = element("select", "yarn-direction");
    direction.setAttribute("aria-label", "逐根配色方向");
    for (const [key, axis] of Object.entries(axes)) {
      const option = element("option", "", axis.title);
      option.value = key;
      direction.append(option);
    }
    const count = element("span", "yarn-count");
    const threads = element("div", "yarn-threads");
    threads.setAttribute("role", "group");
    controls.append(direction, count);
    details.append(summary, controls, threads);
    panel.append(details);
    container.replaceChildren(panel);
    let lastSignature = null;

    function render() {
      const draft = getDraft();
      const signature = JSON.stringify([draft.warpColors, draft.weftColors, direction.value]);
      if (signature === lastSignature) return;
      lastSignature = signature;

      const active = document.activeElement;
      const focused = panel.contains(active) && active.matches(".yarn-color") ? active : null;
      for (const [key, axis] of Object.entries(axes)) {
        const colors = Array.from(new Set(draft[axis.field].map(value => value.toLowerCase())));
        groups[key].replaceChildren(...colors.map((color, i) => picker(key, color, i, true)));
      }
      const axis = axes[direction.value];
      const colors = draft[axis.field];
      count.textContent = colors.length + " 根" + axis.title;
      threads.setAttribute("aria-label", "逐根编辑" + axis.title);
      threads.replaceChildren(...colors.map((color, i) => picker(direction.value, color.toLowerCase(), i, false)));

      if (focused) {
        const candidates = [...panel.querySelectorAll(".yarn-color")].filter(input =>
          input.dataset.axis === focused.dataset.axis && input.dataset.batch === focused.dataset.batch);
        const byColor = focused.dataset.batch === "true" && candidates.find(input => input.value === focused.value);
        const next = byColor || candidates[Number(focused.dataset.index)] || candidates[0];
        if (next) next.focus({ preventScroll: true });
      }
    }

    direction.addEventListener("change", render);
    panel.addEventListener("change", event => {
      const input = event.target;
      if (!input.matches(".yarn-color")) return;
      const field = axes[input.dataset.axis].field;
      const original = input.dataset.original;
      const color = input.value.toLowerCase();
      if (color === original) return;

      const draft = Loom.clone(getDraft());
      if (input.dataset.batch === "true") {
        draft[field] = draft[field].map(yarn => yarn.toLowerCase() === original ? color : yarn);
      } else {
        draft[field][Number(input.dataset.index)] = color;
      }
      onChange(draft);
      render();
    });

    render();
    return { render };
  }

  window.YarnEditor = { mount };
})();
