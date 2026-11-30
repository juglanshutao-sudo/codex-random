(function (global) {
  "use strict";

  const svgNS = "http://www.w3.org/2000/svg";
  const nodes = {
    west: [86, 193], s1: [247, 193], s2: [443, 115], s3: [443, 271],
    A: [695, 58], B: [695, 153], C: [695, 246], D: [695, 341], dock: [249, 332]
  };
  const stations = {
    A: { name: "灯塔", color: "#ffc274" }, B: { name: "北港", color: "#8fc8be" },
    C: { name: "鱼市", color: "#f1a7a0" }, D: { name: "船厂", color: "#b9b4df" }
  };
  const tracks = [
    { from: "west", to: "s1", d: "M86 193H247", arrow: [167, 193, 0] },
    { from: "s1", to: "s2", d: "M247 193H268Q278 193 285 186L349 122Q356 115 366 115H443", arrow: [319, 152, -45] },
    { from: "s1", to: "s3", d: "M247 193H268Q278 193 285 200L349 264Q356 271 366 271H443", arrow: [319, 234, 45] },
    { from: "s2", to: "A", d: "M443 115H465Q475 115 482 108L525 65Q532 58 542 58H695", arrow: [506, 84, -45] },
    { from: "s2", to: "B", d: "M443 115H465Q475 115 482 122L506 146Q513 153 523 153H695", arrow: [495, 135, 45] },
    { from: "s3", to: "C", d: "M443 271H474Q484 271 491 264L502 253Q509 246 519 246H695", arrow: [497, 258, -45] },
    { from: "s3", to: "D", d: "M443 271H465Q475 271 482 278L538 334Q545 341 555 341H695", arrow: [509, 305, 45] },
    { from: "dock", to: "s3", d: "M249 332H317Q327 332 334 325L381 278Q388 271 398 271H443", arrow: [358, 301, -45] }
  ];
  const switches = {
    s1: { number: "1", choices: ["s2", "s3"], names: ["二号道岔", "三号道岔"] },
    s2: { number: "2", choices: ["A", "B"], names: ["A 灯塔", "B 北港"] },
    s3: { number: "3", choices: ["C", "D"], names: ["C 鱼市", "D 船厂"] }
  };

  const styles = `
    .rail-board { display:block; width:100%; height:100%; overflow:visible; user-select:none; -webkit-user-select:none; --rb-scale:1; --rb-touch:24px; }
    .rail-board text { font-family:Inter,"Noto Sans SC","PingFang SC","Microsoft Yahei",sans-serif; }
    .rail-board .rb-track { fill:none; stroke-linejoin:round; }
    .rail-board .rb-bed { stroke:#10292d; stroke-width:9; }
    .rail-board .rb-ties { stroke:#69817f; stroke-width:8; stroke-dasharray:1.5 8; }
    .rail-board .rb-rails { stroke:#91a39c; stroke-width:4.6; }
    .rail-board .rb-center { stroke:#314849; stroke-width:1.8; }
    .rail-board .rb-selected .rb-ties { stroke:#ad9e83; }
    .rail-board .rb-selected .rb-rails { stroke:#e3d7b8; stroke-width:5.3; }
    .rail-board .rb-selected .rb-center { stroke:#6d7061; stroke-width:2; }
    .rail-board .rb-connected .rb-ties { stroke:#cfb087; }
    .rail-board .rb-connected .rb-rails { stroke:#f4d7a5; }
    .rail-board .rb-connected .rb-center { stroke:#7f745c; }
    .rail-board .rb-dir-outline,.rail-board .rb-dir { fill:none; stroke-linecap:square; stroke-linejoin:miter; }
    .rail-board .rb-dir-outline { stroke:#354342; stroke-width:5.8; }
    .rail-board .rb-dir { stroke:#eddbb4; stroke-width:2.4; }
    .rail-board .rb-switch { cursor:pointer; outline:none; touch-action:manipulation; }
    .rail-board .rb-touch { fill:transparent; pointer-events:all; r:var(--rb-touch); }
    .rail-board .rb-control,.rail-board .rb-car,.rail-board .rb-annotation,.rail-board .rb-halo-symbol { transform:scale(var(--rb-scale)); }
    .rail-board .rb-keyring { fill:none; stroke:#fff1ca; stroke-width:2; stroke-dasharray:3 3; opacity:0; }
    .rail-board .rb-switch:focus-visible .rb-keyring { opacity:1; }
    .rail-board .rb-cap { fill:#e7a15f; stroke:#302f28; stroke-width:1.3; }
    .rail-board .rb-switch:hover .rb-cap,.rail-board .rb-switch:focus-visible .rb-cap { fill:#ffd09a; }
    .rail-board .rb-switch:active .rb-cap { fill:#d68342; }
    .rail-board .rb-digit { font-size:14px; font-weight:800; fill:#263638; text-anchor:middle; }
    .rail-board .rb-label { fill:#eee8d6; font-weight:650; font-size:15px; letter-spacing:1px; paint-order:stroke; stroke:#21383a; stroke-width:3; stroke-linejoin:round; }
    .rail-board .rb-source { fill:#e1ddc7; font-size:14px; }
    .rail-board .rb-sign { transform:translate(22px,0) scale(var(--rb-scale)); }
    .rail-board .rb-name { transform:translate(38px,0); }
    .rail-board .rb-letter { font:750 13.5px/1 Inter,Arial,sans-serif; fill:#263d3d; text-anchor:middle; }
    .rail-board .rb-train { pointer-events:none; }
    .rail-board .rb-train-badge { fill:var(--rb-destination); stroke:#183233; stroke-width:1.5; }
    .rail-board .rb-train-letter { font:800 15px/1 Inter,Arial,sans-serif; fill:#193235; text-anchor:middle; }
    .rail-board .rb-id-text { font:650 12.5px/1 "IBM Plex Mono",monospace; fill:#f9ecd2; text-anchor:middle; }
    .rail-board .rb-waiting .rb-car { opacity:.75; }
    .rail-board .rb-waiting .rb-train-badge { fill:#263c3c; stroke:var(--rb-destination); stroke-dasharray:3 2; }
    .rail-board .rb-waiting .rb-train-letter { fill:var(--rb-destination); }
    .rail-board .rb-waiting .rb-id,.rail-board.rb-narrow .rb-id,.rail-board.rb-compact .rb-terminal-dot { display:none; }
    .rail-board.rb-compact .rb-sign { transform:scale(var(--rb-scale)); }
    .rail-board.rb-compact .rb-name { transform:translate(var(--rb-label-gap),0); }
    .rail-board.rb-compact .rb-label { font-size:var(--rb-name-size); letter-spacing:0; }
    .rail-board.rb-compact .rb-source { transform:translate(18px,0); text-anchor:middle; }
    .rail-board.rb-compact .rb-origin-label { transform:translate(0,var(--rb-origin-drop)); }
    .rail-board.rb-compact .rb-digit { font-size:15.5px; }
    .rail-board .rb-error-tag { transform:translate(-85px,-33px); }
    .rail-board .rb-error-text { fill:#fff0cf; font-weight:700; font-size:14px; text-anchor:middle; }
    .rail-board .rb-short-leader,.rail-board.rb-narrow .rb-wide-leader { display:none; }
    .rail-board.rb-narrow .rb-short-leader { display:inline; }
    .rail-board.rb-narrow .rb-error-tag { transform:translate(-59px,-33px); }
    `;

  function add(parent, name, attrs, value) {
    const element = document.createElementNS(svgNS, name);
    for (const [key, val] of Object.entries(attrs || {})) element.setAttribute(key, val);
    if (value !== undefined) element.textContent = value;
    parent.appendChild(element);
    return element;
  }

  function show(element, visible) {
    if (visible) element.removeAttribute("display");
    else element.setAttribute("display", "none");
  }

  function buildTrack(parent, d, selected) {
    const group = add(parent, "g", { class: selected ? "rb-track rb-selected" : "rb-track" });
    if (!selected) add(group, "path", { class: "rb-bed", d });
    add(group, "path", { class: "rb-ties", d });
    const line = add(group, "path", { class: "rb-rails", d });
    add(group, "path", { class: "rb-center", d });
    return { group, line };
  }

  function addArrow(parent, arrow) {
    const [x, y, angle] = arrow;
    const group = add(parent, "g", { transform: "translate(" + x + " " + y + ") rotate(" + angle + ")" });
    const d = "M-2.7 -3.7 1.5 0-2.7 3.7";
    add(group, "path", { class: "rb-dir-outline", d });
    add(group, "path", { class: "rb-dir", d });
    return group;
  }

  function stationMark(parent, key, data) {
    const [x, y] = nodes[key];
    const group = add(parent, "g", { transform: "translate(" + x + " " + y + ")" });
    const dot = add(group, "g", { class: "rb-terminal-dot" });
    add(dot, "circle", { r: 7.7, fill: "#152e32", stroke: "#21383a", "stroke-width": 2.2 });
    add(dot, "circle", { r: 5.7, fill: "#233d3f", stroke: data.color, "stroke-width": 2.4 });
    add(dot, "circle", { r: 2.2, fill: data.color });
    const sign = add(group, "g", { class: "rb-sign" });
    add(sign, "rect", { x: -9, y: -8.5, width: 18, height: 17, rx: 2.5, fill: data.color, stroke: "#243b3c" });
    add(sign, "text", { dy: ".35em", class: "rb-letter" }, key);
    add(group, "text", { dy: ".34em", class: "rb-label rb-name" }, data.name);
    return group;
  }

  function originMark(parent, key, name) {
    const [x, y] = nodes[key];
    const group = add(parent, "g", { transform: "translate(" + x + " " + y + ")" });
    add(group, "rect", { x: -5, y: -5, width: 10, height: 10, rx: 1.3, fill: "#243d3e", stroke: "#d4cfb4", "stroke-width": 2 });
    const label = add(group, "g", { class: "rb-origin-label" });
    add(label, "text", { x: -18, dy: ".35em", "text-anchor": "end", class: "rb-label rb-source" }, name);
    return group;
  }

  function switchMark(parent, key, onToggle) {
    const [x, y] = nodes[key];
    const number = switches[key].number;
    const interactive = typeof onToggle === "function";
    const group = add(parent, "g", {
      transform: "translate(" + x + " " + y + ")", "data-switch": key,
      ...(interactive ? { class: "rb-switch", role: "button", tabindex: 0, "aria-keyshortcuts": "Enter Space" } : { role: "img" })
    });
    const title = add(group, "title");
    if (interactive) add(group, "circle", { class: "rb-touch", r: 24 });
    const control = add(group, "g", { class: "rb-control" });
    const lever = add(control, "g");
    add(lever, "path", { d: "M9 0 28 -10", fill: "none", stroke: "#203537", "stroke-width": 5 });
    add(lever, "path", { d: "M9 0 28 -10", fill: "none", stroke: "#f0a15d", "stroke-width": 2.5 });
    add(lever, "circle", { cx: 28, cy: -10, r: 2.9, fill: "#ffc381", stroke: "#25383a", "stroke-width": 1 });
    add(control, "circle", { class: "rb-keyring", r: 17.5 });
    add(control, "circle", { cy: 1.4, r: 14, fill: "#10282b" });
    add(control, "circle", { r: 13.2, fill: "#44504b", stroke: "#c7a779", "stroke-width": 0.9 });
    add(control, "circle", { r: 10.7, class: "rb-cap" });
    add(control, "path", { d: "M-7.4 -6.1A9.5 9.5 0 0 1 5.9 -7.5", fill: "none", stroke: "#ffd39f", "stroke-width": 0.8 });
    add(control, "text", { class: "rb-digit", dy: ".34em" }, number);

    if (interactive) {
      group.addEventListener("click", () => onToggle(key));
      group.addEventListener("keydown", event => {
        if (event.key !== "Enter" && event.key !== " " && event.key !== "Spacebar") return;
        event.preventDefault();
        if (!event.repeat) onToggle(key);
      });
    }
    return { group, lever, title };
  }

  function buildTrain(parent, train) {
    const target = train.to;
    const group = add(parent, "g", { class: "rb-train", "aria-hidden": "true" });
    group.style.setProperty("--rb-destination", stations[target].color);
    const heading = add(group, "g");
    const body = add(heading, "g", { class: "rb-car" });
    add(body, "path", { d: "M-13 -4.8H7Q12.6 -4.8 14.4 -1V1Q12.6 4.8 7 4.8H-13Q-15 4.8 -15 2.8V-2.8Q-15 -4.8 -13 -4.8Z", fill: "#f4e7c7", stroke: "#172d30", "stroke-width": 1.8 });
    add(body, "path", { d: "M-12.2 -2.1H-6V2.1H-12.2ZM-3.8 -2.1H2V2.1H-3.8Z", fill: "#3b5150" });
    add(body, "path", { d: "M7.8 -3.1Q10.9 -2.8 11.7 -.7V.7Q10.9 2.8 7.8 3.1L6.3 2.1V-2.1Z", fill: "#3b5150" });
    add(body, "path", { d: "M4 -4.4V4.4", stroke: "#d18750", "stroke-width": 1.8 });
    const annotation = add(group, "g", { class: "rb-annotation" });
    const tag = add(annotation, "g", { transform: "translate(0 -20)" });
    const id = add(tag, "g", { class: "rb-id" });
    add(id, "rect", { x: -48, y: -9.5, width: 46, height: 19, rx: 3.5, fill: "#223b3d", stroke: "#adad95", "stroke-width": 1 });
    add(id, "text", { x: -29, dy: ".35em", class: "rb-id-text" }, train.id);
    add(tag, "rect", { x: -9.5, y: -9.5, width: 19, height: 19, rx: 3, class: "rb-train-badge" });
    add(tag, "text", { class: "rb-train-letter", dy: ".35em" }, target);
    return { group, heading, target };
  }

  function buildHighlight(parent) {
    const anchor = add(parent, "g", { display: "none", "pointer-events": "none", role: "img", focusable: "false" });
    const symbol = add(anchor, "g", { class: "rb-halo-symbol" });
    const guide = add(symbol, "g", { fill: "none", "stroke-dasharray": "3 3" });
    add(guide, "circle", { r: 20.5, stroke: "#253b36", "stroke-width": 3.4 });
    add(guide, "circle", { r: 20.5, stroke: "#f6deab", "stroke-width": 1.6 });
    const mistake = add(symbol, "g");
    // Leave the area directly above the train clear for its destination badge.
    const ring = "M-12.7 -16.1A20.5 20.5 0 1 0 12.7 -16.1";
    add(mistake, "path", { d: ring, fill: "none", stroke: "#243935", "stroke-width": 4.5 });
    add(mistake, "path", { d: ring, fill: "none", stroke: "#ffc57d", "stroke-width": 2.4 });
    const line = add(mistake, "g", { fill: "none", stroke: "#ffc57d", "stroke-width": 1.5, "stroke-linejoin": "round" });
    add(line, "path", { class: "rb-wide-leader", d: "M-53 -31H-50V-12L-45 -7H-19" });
    add(line, "path", { class: "rb-short-leader", d: "M-27 -31H-24V-11L-19 -7" });
    const tag = add(mistake, "g", { class: "rb-error-tag" });
    add(tag, "rect", { x: -32, y: -10.5, width: 64, height: 21, rx: 3, fill: "#30413a", stroke: "#ffc57d", "stroke-width": 1.4 });
    const label = add(tag, "text", { dy: ".35em", class: "rb-error-text" });
    const numbers = { s1: "①", s2: "②", s3: "③" };
    return function highlightSwitch(id, mode) {
      if (!Object.prototype.hasOwnProperty.call(numbers, id) || (mode !== "guide" && mode !== "mistake")) {
        show(anchor, false);
        return;
      }
      const [x, y] = nodes[id];
      anchor.setAttribute("transform", "translate(" + x + " " + y + ")");
      anchor.setAttribute("aria-label", numbers[id] + (mode === "guide" ? " 建议切换的道岔" : " 错向道岔"));
      label.textContent = numbers[id] + " 错向";
      show(guide, mode === "guide");
      show(mistake, mode === "mistake");
      show(anchor, true);
    };
  }

  function mount(root, onToggle) {
    const interactive = typeof onToggle === "function";
    const svg = add(root, "svg", { xmlns: svgNS, viewBox: "0 0 800 400", class: "rail-board", role: "group", "aria-label": interactive ? "港区线路图，点击编号道岔可切换线路" : "港区线路回放图" });
    add(svg, "style", {}, styles);
    function sizeSymbols(containerWidth, containerHeight) {
      const width = Math.min(containerWidth, containerHeight * 2);
      if (!width) return;
      const unitsPerPixel = 800 / width;
      const scale = Math.max(1, 0.85 * unitsPerPixel);
      svg.classList.toggle("rb-compact", width < 620);
      svg.classList.toggle("rb-narrow", width < 500);
      svg.style.setProperty("--rb-scale", String(scale));
      svg.style.setProperty("--rb-touch", Math.max(24, 22 * unitsPerPixel) + "px");
      svg.style.setProperty("--rb-name-size", 12.5 * unitsPerPixel + "px");
      svg.style.setProperty("--rb-label-gap", 10 * scale + 3 * unitsPerPixel + "px");
      svg.style.setProperty("--rb-origin-drop", 14 * unitsPerPixel + "px");
    }
    sizeSymbols(root.clientWidth, root.clientHeight);
    const observer = typeof ResizeObserver === "function"
      ? new ResizeObserver(([entry]) => sizeSymbols(entry.contentRect.width, entry.contentRect.height)) : null;
    if (observer) observer.observe(root);
    add(svg, "desc", {}, "箭头标出各道岔通向的线路。" + (interactive ? "使用 Tab 选中道岔，按回车或空格切换。" : ""));
    const railLayer = add(svg, "g", { "aria-hidden": "true" });
    const selectedLayer = add(svg, "g", { "aria-hidden": "true" });
    const directions = add(svg, "g", { "aria-hidden": "true" });
    const labels = add(svg, "g");
    const controls = add(svg, "g");
    const trainLayer = add(svg, "g", { "pointer-events": "none" });
    const highlightSwitch = buildHighlight(svg);
    const edges = new Map();
    for (const track of tracks) {
      const base = buildTrack(railLayer, track.d, false);
      const chosen = buildTrack(selectedLayer, track.d, true);
      edges.set(track.from + "-" + track.to, {
        track, base: base.group, line: base.line, chosen: chosen.group, arrow: addArrow(directions, track.arrow)
      });
    }
    for (const [key, data] of Object.entries(stations)) stationMark(labels, key, data);
    originMark(labels, "west", "西口");
    const dock = originMark(labels, "dock", "南栈");
    const buttons = {};
    for (const key of Object.keys(switches)) buttons[key] = switchMark(controls, key, onToggle);
    const trainMarks = new Map();
    let previousSettings = "";

    function updateRoutes(settings, hasDock) {
      const values = {};
      for (const key of Object.keys(switches)) values[key] = Number(settings[key]) === 1 ? 1 : 0;
      const signature = [values.s1, values.s2, values.s3, hasDock].join("-");
      if (signature === previousSettings) return;
      previousSettings = signature;
      show(dock, hasDock);
      for (const edge of edges.values()) {
        const { from, to } = edge.track;
        const available = from !== "dock" || hasDock;
        const selected = !switches[from] || switches[from].choices[values[from]] === to;
        const connected = from === "s2" ? values.s1 === 0 : from === "s3" ? values.s1 === 1 || hasDock : true;
        show(edge.base, available);
        show(edge.chosen, available && selected);
        show(edge.arrow, available && selected);
        edge.chosen.classList.toggle("rb-connected", connected);
      }
      for (const [key, button] of Object.entries(buttons)) {
        const index = values[key];
        const info = switches[key];
        const description = info.number + " 号道岔，当前通往" + info.names[index] + (interactive ? "，切换至" + info.names[1 - index] : "");
        button.lever.setAttribute("transform", index ? "scale(1 -1)" : "scale(1 1)");
        button.group.setAttribute("aria-label", description);
        if (interactive) button.group.setAttribute("aria-pressed", String(index === 1));
        button.title.textContent = description;
      }
    }

    function placeTrain(train, mark) {
      let [x, y] = nodes[train.from] || nodes.west;
      let angle = 0;
      const edge = edges.get(train.edgeFrom + "-" + train.edgeTo);
      if (train.status === "moving" && edge) {
        if (edge.length === undefined) edge.length = edge.line.getTotalLength();
        const distance = Math.max(0, Math.min(1, Number(train.progress) || 0)) * edge.length;
        const point = edge.line.getPointAtLength(distance);
        const before = edge.line.getPointAtLength(Math.max(0, distance - 1.5));
        const after = edge.line.getPointAtLength(Math.min(edge.length, distance + 1.5));
        x = point.x;
        y = point.y;
        angle = Math.atan2(after.y - before.y, after.x - before.x) * 180 / Math.PI;
      }
      mark.group.setAttribute("transform", "translate(" + x.toFixed(2) + " " + y.toFixed(2) + ")");
      mark.heading.setAttribute("transform", "rotate(" + angle.toFixed(2) + ")");
    }

    function updateTrains(trains, time) {
      const visible = new Map();
      const occupied = new Set();
      let nextDeparture = null;
      for (const train of trains) {
        if (!stations[train.to]) continue;
        if (train.status === "moving") {
          visible.set(train.id, train);
          if (train.edgeFrom === train.from && train.progress < 0.3) occupied.add(train.from);
        } else if (train.status === "queued" && (!nextDeparture || train.at < nextDeparture.at)) {
          nextDeparture = train;
        }
      }
      const ready = time === 0 && visible.size === 0;
      if (nextDeparture && !occupied.has(nextDeparture.from) && (ready || nextDeparture.at - time <= 4)) {
        visible.set(nextDeparture.id, nextDeparture);
      }
      for (const [id, mark] of trainMarks) {
        if (!visible.has(id) || visible.get(id).to !== mark.target) {
          mark.group.remove();
          trainMarks.delete(id);
        }
      }
      for (const [id, train] of visible) {
        if (!trainMarks.has(id)) trainMarks.set(id, buildTrain(trainLayer, train));
        const mark = trainMarks.get(id);
        mark.group.classList.toggle("rb-waiting", train.status === "queued");
        placeTrain(train, mark);
      }
    }

    function update(state, shift) {
      const trains = state.trains || [];
      const schedule = shift && (shift.trains || shift.timetable);
      const hasDock = trains.some(train => train.from === "dock") ||
        (Array.isArray(schedule) && schedule.some(train => train.from === "dock"));
      updateRoutes(state.switches || {}, Boolean(hasDock));
      updateTrains(trains, state.time || 0);
    }

    update({ switches: {}, trains: [] });
    return { update, highlightSwitch, destroy() {
      if (observer) observer.disconnect();
      svg.remove();
    } };
  }

  global.RailBoard = { mount };
})(globalThis);
