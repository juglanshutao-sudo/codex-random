(() => {
  "use strict";

  const phases = ["低潮", "涨潮", "高潮", "落潮"];
  const stylesheet = `
    @media screen { #print-sheet { display: none !important; } }
    @page { size: A4 landscape; margin: 8mm 9mm; }
    @media print {
      html, body {
        display: block !important;
        width: auto !important;
        height: auto !important;
        min-width: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: visible !important;
        background: white !important;
        color: black !important;
        transform: none !important;
      }
      body > :not(#print-sheet), body::before, body::after { display: none !important; }
      #print-sheet {
        display: block !important;
        position: static !important;
        box-sizing: border-box;
        width: 100%;
        margin: 0;
        padding: 0;
        color: #151918;
        background: white;
        font: 9pt/1.4 "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif;
        letter-spacing: normal;
        text-align: left;
      }
      #print-sheet *, #print-sheet *::before, #print-sheet *::after { box-sizing: border-box; }
      #print-sheet h1, #print-sheet h2, #print-sheet h3, #print-sheet p {
        position: static;
        margin: 0;
        color: inherit;
        letter-spacing: normal;
      }
      #print-sheet h1, #print-sheet h2, #print-sheet h3 {
        font-family: "Noto Serif CJK SC", "Songti SC", "SimSun", serif;
        font-weight: 700;
      }
      #print-sheet .pp-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        column-gap: 4mm;
        border-top: 1mm double currentColor;
        border-bottom: .35mm solid currentColor;
        padding: 1.8mm 0 2.1mm;
      }
      #print-sheet .pp-title { display: flex; align-items: baseline; gap: 3mm; white-space: nowrap; }
      #print-sheet h1 { font-size: 23pt; line-height: 1.25; }
      #print-sheet .pp-edition { font: 10pt/1.3 "Noto Serif CJK SC", serif; }
      #print-sheet .pp-start { min-width: 0; text-align: right; }
      #print-sheet .pp-seed {
        display: block;
        max-width: 104mm;
        overflow-wrap: anywhere;
        white-space: normal;
        font-weight: 700;
      }
      #print-sheet .pp-main {
        display: grid;
        grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
        gap: 5mm;
        margin-top: 2mm;
      }
      #print-sheet .pp-main > div { min-width: 0; }
      #print-sheet .pp-heading {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 1mm;
        padding: .3mm 0 1mm;
      }
      #print-sheet h2 { font-size: 12pt; line-height: 1.35; }
      #print-sheet .pp-note { font-size: 8pt; font-weight: 400; }
      #print-sheet .pp-chart {
        width: 100%;
        aspect-ratio: 760/460;
        border: .28mm solid #596461;
        overflow: hidden;
      }
      #print-sheet .pp-chart svg { display: block; width: 100%; height: 100%; }
      #print-sheet .pp-chart, #print-sheet .pp-chart svg {
        background: white !important;
      }
      #print-sheet .pp-chart .chart-sea { fill: white; }
      #print-sheet .pp-chart .chart-grid, #print-sheet .pp-chart .chart-sea-details { opacity: .45; }
      #print-sheet .pp-chart .chart-port-name { fill: #171717; stroke: white; }
      #print-sheet .pp-chart .chart-route.is-open { stroke: #414141; }
      #print-sheet .pp-chart .chart-route.is-closed { stroke: #777; }
      #print-sheet .pp-rules { margin: 1.5mm 0 0; padding-left: 5mm; font-size: 9pt; line-height: 1.55; }
      #print-sheet .pp-rules li { margin: 0; padding-left: .7mm; }
      #print-sheet .pp-routes { width: 100%; margin: 0; border-collapse: collapse; font-size: 8.5pt; }
      #print-sheet .pp-routes th, #print-sheet .pp-routes td {
        height: 4.7mm;
        padding: 0 1mm;
        border: 0;
        border-bottom: .17mm solid #a6ada9;
        text-align: center;
        line-height: 1.22;
        white-space: nowrap;
      }
      #print-sheet .pp-routes thead th { border-block: .3mm solid currentColor; }
      #print-sheet .pp-routes th:first-child { padding-left: 0; text-align: left; }
      #print-sheet .pp-routes tbody th { font-weight: 400; }
      #print-sheet .pp-routes td { font-size: 8pt; }
      #print-sheet .pp-mails { margin-top: 2mm; }
      #print-sheet .pp-letter { border-top: .23mm solid #596461; padding: 1.1mm 0 1.3mm; }
      #print-sheet .pp-letter-title { display: flex; justify-content: space-between; align-items: baseline; gap: 1mm; }
      #print-sheet h3 { font-size: 9.8pt; line-height: 1.4; }
      #print-sheet .pp-delivered { white-space: nowrap; font-size: 8pt; }
      #print-sheet .pp-box { display: inline-block; width: 2.7mm; height: 2.7mm; border: .26mm solid; vertical-align: -.25mm; margin-right: .8mm; }
      #print-sheet .pp-address { margin: .4mm 0; font-size: 8pt; }
      #print-sheet .pp-message { font: 9pt/1.45 "Noto Serif CJK SC", "Songti SC", serif; }
      #print-sheet .pp-log { margin-top: 2mm; break-inside: avoid; }
      #print-sheet .pp-log-grid {
        display: grid;
        grid-template-columns: repeat(10, minmax(0, 1fr));
        border-top: .25mm solid #596461;
        border-left: .25mm solid #596461;
      }
      #print-sheet .pp-log-cell {
        height: 15mm;
        padding: .6mm 1.2mm;
        border-bottom: .25mm solid #596461;
        border-right: .25mm solid #596461;
        font-size: 7.5pt;
        line-height: 1.4;
      }
      #print-sheet .pp-turn { display: inline-block; margin-right: 1mm; font: 700 8pt/1.3 monospace; }
      #print-sheet .pp-result {
        display: flex;
        justify-content: space-between;
        gap: 2mm;
        margin-top: 1mm;
        font-size: 8pt;
      }
    }`;

  function element(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = String(content);
    return node;
  }

  function heading(title, note) {
    const row = element("div", "pp-heading");
    row.append(element("h2", null, title));
    if (note) row.append(element("span", "pp-note", note));
    return row;
  }

  function makeLedger(board, ports) {
    const section = element("div");
    section.append(heading("航线潮汐表", "● 可通航　— 封航"));
    const table = element("table", "pp-routes");
    const thead = element("thead");
    const first = element("tr");
    for (const label of ["双向航线", ...phases]) {
      const th = element("th", null, label);
      th.scope = "col";
      first.append(th);
    }
    thead.append(first);
    const rows = element("tbody");
    for (const { a, b, mask } of board.edges) {
      const row = element("tr");
      const route = element("th", null, ports.get(a) + " ↔ " + ports.get(b));
      route.scope = "row";
      row.append(route);
      phases.forEach((_, phase) => row.append(element("td", null, mask & (1 << phase) ? "●" : "—")));
      rows.append(row);
    }
    table.append(thead, rows);
    section.append(table);
    return section;
  }

  function makeLetters(board, letters, ports) {
    const section = element("div", "pp-mails");
    section.append(heading("待投信件"));
    board.targets.forEach((id, i) => {
      const letter = letters[i];
      const card = element("div", "pp-letter");
      const title = element("div", "pp-letter-title");
      const mark = element("span", "pp-delivered");
      mark.append(element("span", "pp-box"), document.createTextNode("已投递"));
      title.append(element("h3", null, ports.get(id) + " · " + letter.subject), mark);
      card.append(title, element("p", "pp-address", "寄件人 " + letter.from + "　 收件人 " + letter.to),
        element("p", "pp-message", letter.body));
      section.append(card);
    });
    return section;
  }

  function makeLog(board) {
    const section = element("div", "pp-log");
    section.append(heading("航行记录", "每格写下抵达的岛名，等潮写“等”。格内标出本回合的出发潮位。"));
    const grid = element("div", "pp-log-grid");
    for (let i = 0; i < 20; i++) {
      const cell = element("div", "pp-log-cell");
      cell.append(element("span", "pp-turn", String(i + 1).padStart(2, "0")),
        document.createTextNode(phases[(board.phase + i) % phases.length]));
      grid.append(cell);
    }
    const result = element("div", "pp-result");
    result.append(element("span", null, "续航可在背面按相同潮序记录。"),
      element("strong", null, "投递用时 ______ 回合　／　最短 " + board.par + " 回合"));
    section.append(grid, result);
    return section;
  }

  function printChart(chart, board) {
    window.TideChart.render(chart, board, window.TideEngine.initial(board), () => {});
    // Recolor the vector elements directly so the printed map and type stay sharp.
    for (const attribute of ["fill", "stroke", "stop-color"]) {
      for (const node of chart.querySelectorAll("[" + attribute + '^="#"]')) {
        const color = node.getAttribute(attribute);
        if (!/^#[\da-f]{6}$/i.test(color)) continue;
        const rgb = parseInt(color.slice(1), 16);
        const gray = Math.round(0.2126 * (rgb >> 16) + 0.7152 * (rgb >> 8 & 255) + 0.0722 * (rgb & 255));
        node.setAttribute(attribute, "rgb(" + [gray, gray, gray].join(",") + ")");
      }
    }
  }

  function prepare(container, board, letters) {
    if (!document.getElementById("tide-print-style")) {
      const style = element("style", null, stylesheet);
      style.id = "tide-print-style";
      document.head.append(style);
    }
    const ports = new Map(board.ports.map(port => [port.id, port.name]));
    const head = element("div", "pp-head");
    const title = element("div", "pp-title");
    title.append(element("h1", null, "潮汐邮局"), element("span", "pp-edition", "纸上航次单"));
    const start = element("div", "pp-start");
    start.append(element("span", "pp-seed", "航次编号　" + board.seed),
      element("span", null, "从 " + ports.get(board.start) + " 起航　·　初始" + phases[board.phase]));
    head.append(title, start);

    const main = element("div", "pp-main");
    const left = element("div");
    const chart = element("div", "pp-chart");
    const rules = element("ol", "pp-rules");
    for (const rule of [
      "用硬币或笔尖标出船位。从起点带上两封信，投递顺序由你决定。",
      "每回合查出发潮位，沿一条可通航的航线去相邻岛，或原地等潮。",
      "航行和等潮都用一回合。潮位依次循环：低潮 → 涨潮 → 高潮 → 落潮。",
      "抵达收信岛就勾选该信，投信不耗回合。两封送达即收工，无需返航。"
    ]) rules.append(element("li", null, rule));
    left.append(heading("群岛航图", "初始潮位下，实线通航，虚线封航。"), chart, rules);
    const right = element("div");
    right.append(makeLedger(board, ports), makeLetters(board, letters, ports));
    main.append(left, right);
    container.id = "print-sheet";
    container.replaceChildren(head, main, makeLog(board));
    printChart(chart, board);
  }

  window.TidePrint = Object.freeze({ prepare });
})();
