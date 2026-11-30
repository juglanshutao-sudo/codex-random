(function () {
  "use strict";

  const styles = `
    .loom-editor { --le-ink:#242d38; --le-line:#b7b3a6; --le-soft:#e7e2d7; --le-rust:#9d4531; --le-cell:clamp(25px,3.5vw,34px); color:var(--le-ink); font:14px/1.5 system-ui,sans-serif; }
    .loom-editor * { box-sizing:border-box; }
    .loom-editor .le-block { min-width:0; margin:0; padding:13px 0 18px; border-top:1px solid var(--le-line); }
    .loom-editor h3 { color:var(--le-ink); font:700 17px/1.4 Georgia,serif; margin:0 0 3px; }
    .loom-editor .le-guide { margin:0 0 9px; font-size:13px; color:#555954; }
    .loom-editor .le-scroll { overflow:auto; padding:3px 2px; }
    .loom-editor .le-lower,.loom-editor .le-picks { display:flex; align-items:flex-start; gap:clamp(12px,3vw,32px); flex-wrap:wrap; }
    .loom-editor .le-lower > :first-child { flex:1; }
    .loom-editor .le-lower > :last-child { flex:2; }
    .loom-editor table { border-collapse:collapse; margin:0; width:auto; font-size:12px; font-variant-numeric:tabular-nums; }
    .loom-editor th { padding:1px; border:0; background:transparent; color:#555954; font:500 11px/1.4 ui-monospace,monospace; text-align:center; white-space:nowrap; }
    .loom-editor th[scope=row] { width:29px; padding:0 5px 0 0; text-align:right; }
    .loom-editor td { padding:0; border:1px solid var(--le-line); }
    .loom-editor td.le-fourth { border-right:2px solid #878b86; }
    .loom-editor .le-row-fourth td { border-bottom:2px solid #878b86; }
    .loom-editor .le-color-row td { border-top:3px double #878b86; }
    .loom-editor td.le-color-col { border-left:3px double #878b86; }
    .loom-editor .le-cell { width:var(--le-cell); height:var(--le-cell); margin:0; padding:3px; min-width:0; min-height:0; background:transparent; cursor:pointer; display:grid; place-items:center; border:0; border-radius:0; box-shadow:none; color:var(--le-ink); font:600 13px/1 ui-monospace,monospace; position:relative; }
    .loom-editor .le-cell:hover { background:var(--le-soft); }
    .loom-editor .le-cell:focus-visible { outline:2px solid var(--le-rust); outline-offset:-2px; z-index:1; }
    .loom-editor .le-cell[aria-pressed=true]::after { content:""; width:48%; aspect-ratio:1; background:var(--le-ink); }
    .loom-editor .le-tie .le-cell[aria-pressed=true]::after { background:var(--le-rust); }
    .loom-editor .le-chip { width:77%; height:77%; border:1px solid #0004; display:grid; place-content:center; font:600 10px/1 ui-monospace,monospace; }
    .loom-editor .le-picks { gap:clamp(8px,2vw,18px); }
    .loom-editor .le-live { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
    @media(max-width:660px) { .loom-editor .le-lower { display:block; } .loom-editor .le-cell { --le-cell:32px; } }
  `;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function render(container, draft, palette, onEdit) {
    if (!document.getElementById("loom-editor-styles")) {
      const style = element("style", "", styles);
      style.id = "loom-editor-styles";
      document.head.append(style);
    }

    const root = element("div", "loom-editor");
    const lower = element("div", "le-lower");
    const live = element("div", "le-live");
    live.setAttribute("role", "status");
    const paint = [];
    const tie = draft.tieup || draft.tieUp;
    const swatches = Array.isArray(palette) ? palette : palette.colors;
    const pretty = index => String(index + 1).padStart(2, "0");

    function section(parent, title, guide, extra = "") {
      const box = element("section", "le-block " + extra);
      box.append(element("h3", "", title), element("p", "le-guide", guide));
      const scroll = element("div", "le-scroll");
      box.append(scroll);
      parent.append(box);
      return scroll;
    }

    // A single tab stop per instrument; arrow keys follow matrix coordinates.
    function matrix(height, width) {
      const nodes = Array.from({ length: height }, () => Array(width));
      let active;
      return function register(button, row, col) {
        nodes[row][col] = button;
        button.tabIndex = active ? -1 : 0;
        if (!active) active = button;
        button.addEventListener("focus", () => {
          active.tabIndex = -1;
          button.tabIndex = 0;
          active = button;
        });
        button.addEventListener("keydown", event => {
          const destinations = {
            ArrowUp: [Math.max(0, row - 1), col],
            ArrowDown: [Math.min(height - 1, row + 1), col],
            ArrowLeft: [row, Math.max(0, col - 1)],
            ArrowRight: [row, Math.min(width - 1, col + 1)],
            Home: [event.ctrlKey ? 0 : row, 0],
            End: [event.ctrlKey ? height - 1 : row, width - 1]
          };
          const target = destinations[event.key];
          if (target) {
            event.preventDefault();
            nodes[target[0]][target[1]].focus();
          }
        });
      };
    }

    function table(parent, label, headers) {
      const node = element("table");
      node.setAttribute("aria-label", label);
      const head = node.createTHead().insertRow();
      for (const item of headers) {
        const th = element("th", "", item);
        th.scope = "col";
        head.append(th);
      }
      parent.append(node);
      return node.createTBody();
    }

    function labeledRow(body, label, className = "") {
      const row = body.insertRow();
      row.className = className;
      const th = element("th", "", label);
      th.scope = "row";
      row.append(th);
      return row;
    }

    function cell(row, cls, listen, rowIdx, colIdx, draw, mutate) {
      const td = row.insertCell();
      td.className = cls;
      const btn = element("button", "le-cell");
      btn.type = "button";
      td.append(btn);
      listen(btn, rowIdx, colIdx);
      const refresh = () => draw(btn);
      paint.push(refresh);
      btn.addEventListener("click", () => {
        mutate();
        paint.forEach(fn => fn());
        live.textContent = btn.title + (btn.hasAttribute("aria-pressed") ? (btn.getAttribute("aria-pressed") === "true" ? "，已选中" : "，已取消") : "");
        if (onEdit) onEdit();
      });
    }

    function drawToggle(label, selected) {
      return btn => {
        btn.title = label;
        btn.setAttribute("aria-label", label);
        btn.setAttribute("aria-pressed", String(Boolean(selected())));
      };
    }

    function colorCell(row, register, rowIdx, colIdx, colors, index, thread, cls) {
      const chip = element("span", "le-chip");
      chip.setAttribute("aria-hidden", "true");
      function draw(btn) {
        const n = colors[index];
        const entry = swatches[n];
        const color = typeof entry === "string" ? entry : entry.hex;
        const title = typeof entry === "string" ? String.fromCharCode(65 + n) : (entry.name || String.fromCharCode(65 + n));
        chip.style.backgroundColor = color;
        const hex = /^#?([a-f0-9]{6})$/i.exec(color);
        const rgb = hex && [0, 2, 4].map(i => parseInt(hex[1].slice(i, i + 2), 16));
        chip.style.color = rgb && rgb[0] * .299 + rgb[1] * .587 + rgb[2] * .114 < 140 ? "#fff" : "#191e23";
        chip.textContent = String.fromCharCode(65 + n);
        if (!chip.parentNode) btn.append(chip);
        btn.title = thread + " " + pretty(index) + "，色线 " + title + "，点击换色";
        btn.setAttribute("aria-label", btn.title);
      }
      cell(row, cls, register, rowIdx, colIdx, draw, () => {
        colors[index] = (colors[index] + 1) % swatches.length;
      });
    }

    const ends = draft.threading.length;
    const picks = draft.treadling.length;
    const threading = section(root, "经线穿综", "每列选一片综框。色线格按 A、B、C 轮换。");
    const threadKeys = matrix(5, ends);
    const endsBody = table(threading, "经线穿综与经线用色", ["综框", ...draft.threading.map((_, i) => pretty(i))]);
    for (let rowIdx = 0; rowIdx < 4; rowIdx++) {
      const shaft = 3 - rowIdx;
      const row = labeledRow(endsBody, String(shaft + 1));
      for (let i = 0; i < ends; i++) {
        cell(row, (i + 1) % 4 ? "" : "le-fourth", threadKeys, rowIdx, i,
          drawToggle("经线 " + pretty(i) + "，综框 " + (shaft + 1), () => draft.threading[i] === shaft),
          () => { draft.threading[i] = shaft; });
      }
    }
    const colors = labeledRow(endsBody, "色线", "le-color-row");
    for (let i = 0; i < ends; i++) colorCell(colors, threadKeys, 4, i, draft.warp, i, "经线", (i + 1) % 4 ? "" : "le-fourth");

    root.append(lower);
    const tieWrap = section(lower, "脚踏系综", "每列为一块踏板，实心格所对应的综框将被提起。", "le-tie");
    const tieKeys = matrix(4, 4);
    const tieBody = table(tieWrap, "脚踏与综框的连接", ["综框", "踏1", "踏2", "踏3", "踏4"]);
    for (let rowIdx = 0; rowIdx < 4; rowIdx++) {
      const shaft = 3 - rowIdx;
      const row = labeledRow(tieBody, String(shaft + 1));
      for (let treadle = 0; treadle < 4; treadle++) {
        cell(row, "", tieKeys, rowIdx, treadle,
          drawToggle("踏板 " + (treadle + 1) + "，综框 " + (shaft + 1), () => tie[treadle][shaft]),
          () => { tie[treadle][shaft] = !tie[treadle][shaft]; });
      }
    }

    const orderWrap = section(lower, "纬线踏序", "按纬线编号依次织入，每行选一块踏板。");
    const pairs = element("div", "le-picks");
    orderWrap.append(pairs);
    const pickKeys = matrix(picks, 5);
    const half = Math.ceil(picks / 2);
    for (let from = 0; from < picks; from += half) {
      const to = Math.min(picks, from + half);
      const body = table(pairs, "纬线 " + pretty(from) + " 至 " + pretty(to - 1) + " 的踏序与配色", ["纬线", "踏1", "踏2", "踏3", "踏4", "色线"]);
      for (let i = from; i < to; i++) {
        const row = labeledRow(body, pretty(i), (i + 1) % 4 ? "" : "le-row-fourth");
        for (let treadle = 0; treadle < 4; treadle++) {
          cell(row, "", pickKeys, i, treadle,
            drawToggle("纬线 " + pretty(i) + "，踏板 " + (treadle + 1), () => draft.treadling[i] === treadle),
            () => { draft.treadling[i] = treadle; });
        }
        colorCell(row, pickKeys, i, 4, draft.weft, i, "纬线", "le-color-col");
      }
    }
    paint.forEach(fn => fn());
    root.append(live);
    container.replaceChildren(root);
  }

  globalThis.LoomEditor = { render };
})();
