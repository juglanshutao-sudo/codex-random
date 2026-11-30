/* Interactive rail schematic. The same graph is folded vertically on small screens. */
(() => {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const boards = new WeakMap();
  let sequence = 0;
  const compactNodes = {
    W: [64, 44], Y: [296, 44],
    A: [64, 95], D: [296, 157], B: [64, 192], C: [296, 192],
    J: [180, 238], N: [64, 269], M: [180, 269], S: [296, 269]
  };
  const switchKeys = ["A", "B", "C"];
  const origins = ["W", "Y"];
  const terminals = ["N", "M", "S"];
  const edgeID = (a, b) => a + "-" + b;
  const point = (x, y) => [x, y];
  const linePath = points => points.map(([x, y], i) => (i ? "L" : "M") + x + " " + y).join(" ");

  function add(parent, tag, attributes = {}, value) {
    const node = document.createElementNS(NS, tag);
    for (const [key, attr] of Object.entries(attributes)) node.setAttribute(key, attr);
    if (value !== undefined) node.textContent = value;
    parent.append(node);
    return node;
  }

  function background(svg, id, compact) {
    const width = compact ? 360 : 760;
    const height = compact ? 310 : 300;
    const defs = add(svg, "defs");
    const grid = add(defs, "pattern", {id: id + "grid", width: 22, height: 22, patternUnits: "userSpaceOnUse"});
    add(grid, "path", {d: "M22 0H0V22", fill: "none", stroke: "#779084", "stroke-opacity": .21, "stroke-width": .7});
    add(grid, "path", {d: "M10 11h1.4 M11 10v1.4", fill: "none", stroke: "#95aa99", "stroke-opacity": .22, "stroke-width": .65});
    const grain = add(defs, "pattern", {id: id + "grain", width: 47, height: 41, patternUnits: "userSpaceOnUse"});
    for (let i = 0; i < 34; i++) {
      add(grain, "circle", {cx: (i * 19.7 + i * i * 2.15) % 47, cy: (i * 23.1 + i * i * 1.9) % 41, r: .45, fill: i % 2 ? "#b2b69c" : "#061711", opacity: i % 2 ? .21 : .48});
    }
    const backdrop = add(svg, "g", {"aria-hidden": "true", "pointer-events": "none"});
    add(backdrop, "rect", {width, height, fill: "#192f29"});
    add(backdrop, "rect", {width, height, fill: "url(#" + id + "grid)"});
    const contours = add(backdrop, "g", {fill: "none", stroke: "#6b8476", "stroke-width": .8, opacity: .26});
    // Survey contours along the outer bank, away from the central junctions.
    for (let i = 0; i < (compact ? 6 : 9); i++) {
      const path = compact
        ? 'M' + (90 + i * 5) + ' -6q-1 22 25 29t42 1q21-8 39 2t40 3'
        : 'M' + (465 + i * 10) + ' -12q18 19 60 19t80 9q29 11 35 25t30 23q41 15 100 4';
      add(contours, "path", {d: path, transform: 'translate(0 ' + (i * 4 - (compact ? 11 : 24)) + ')'});
    }
    const sidings = add(backdrop, "g", {fill: "none", stroke: "#759082", "stroke-width": 1.15, opacity: .27,
      transform: compact ? "translate(114 190) scale(.62)" : "translate(59 131)"});
    for (let i = 0; i < 4; i++) {
      add(sidings, "path", {d: 'M0 ' + (i * 7) + 'h' + (47 - i * 4) + 'l8 -7h36'});
    }
    add(sidings, "path", {d: "M-8 28H32l38-35h45 M-6 31H34l38-35h42", "stroke-width": .65});
    const registration = add(backdrop, "g", {stroke: "#a1b6a2", opacity: .48, fill: "none", "stroke-width": .8});
    for (const x of [12, width - 12]) for (const y of [12, height - 12]) {
      add(registration, "path", {d: 'M' + (x - 3) + ' ' + y + 'h6m-3 -3v6'});
    }
    for (let x = 36; x < width - 20; x += 22) {
      const length = (x - 36) % 88 ? 2 : 4;
      add(registration, "path", {d: 'M' + x + ' 0v' + length + 'M' + x + ' ' + height + 'v-' + length});
    }
    add(backdrop, "rect", {width, height, fill: "url(#" + id + "grain)"});
  }

  function pointsFor(start, end, compact) {
    if (!compact || start[0] === end[0]) return [start, end];
    const [x, y] = start;
    const dx = end[0] - x, dy = end[1] - y;
    const sign = Math.sign(dx), first = Math.round(dy * .48);
    return [start, point(x + sign * first, y + first), point(end[0] - sign * (dy - first), y + first), end];
  }

  function routeMark(layer, points) {
    const [start, end] = points.length === 4 ? points.slice(1, 3) : points;
    if (Math.hypot(end[0] - start[0], end[1] - start[1]) < 58) return;
    const x = start[0] * .46 + end[0] * .54, y = start[1] * .46 + end[1] * .54;
    const angle = Math.atan2(end[1] - start[1], end[0] - start[0]) * 180 / Math.PI;
    add(layer, "path", {class: "direction", d: "m-4 -2 2.5 2-2.5 2m4-4 2.5 2-2.5 2", transform: 'translate(' + x + ' ' + y + ') rotate(' + angle + ')'});
  }

  function stationLabel(layer, key, name, x, y, isEntry, compact) {
    const label = add(layer, "g", {transform: 'translate(' + x + ' ' + y + ')'});
    const codeBox = {x: 0, y: -13, width: 18, height: 18, rx: 2};
    add(label, "rect", {...codeBox, fill: isEntry ? "#243c32" : "#bbcab4", stroke: isEntry ? "#8d9f8e" : "none", "stroke-width": 1});
    add(label, "text", {x: 9, y: .5, class: "place-code map-code", fill: isEntry ? "#d2d8be" : "#20382e"}, key);
    add(label, "text", {x: compact ? 23 : 25, y: 2, class: isEntry ? "place-name entry-name" : "place-name"}, name);
  }

  function createSwitch(board, layer, key) {
    const at = board.coords[key], compact = board.compact;
    const bx = compact ? (key === "C" ? 34 : -34) : 0;
    const by = compact ? 0 : (key === "C" ? 33 : -33);
    const control = add(layer, "g", {class: "turnout", role: "button", tabindex: "0", focusable: "true", "data-switch": key, transform: 'translate(' + at.join(" ") + ')'});
    const title = add(control, "title");
    add(control, "rect", {class: "switch-hit", x: Math.min(-11, bx - 24), y: Math.min(-11, by - 23),
      width: Math.max(11, bx + 24) - Math.min(-11, bx - 24), height: Math.max(11, by + 23) - Math.min(-11, by - 23)});
    add(control, "path", {d: 'M0 0L' + bx + ' ' + by, stroke: "#d9b35b", "stroke-width": 1.5, fill: "none"});
    add(control, "circle", {r: 7, fill: "#1a2e26", stroke: "#dfb65e", "stroke-width": 2});
    add(control, "circle", {r: 2.2, fill: "#edc368"});
    const badge = add(control, "g", {transform: 'translate(' + bx + ' ' + by + ')'});
    add(badge, "rect", {x: -17, y: -16, width: 34, height: 32, rx: 4, class: "focus-ring"});
    add(badge, "path", {d: "M-13 -12H8l5 5v19h-26z", class: "badge", "stroke-linejoin": "round"});
    add(badge, "text", {x: 0, y: 5.7, class: "key-letter map-code"}, key);
    function activate() {
      if (control.getAttribute("aria-disabled") === "false" && typeof board.onToggle === "function") board.onToggle(key);
    }
    control.addEventListener("click", activate);
    control.addEventListener("keydown", event => {
      if (event.key === " " || event.key === "Enter") {
        event.preventDefault();
        if (!event.repeat) activate();
      }
    });
    return {control, title};
  }

  function build(board) {
    const {element, compact} = board, nodes = window.NightRail.nodes;
    const previouslyFocused = element.contains(document.activeElement) && document.activeElement.getAttribute("data-switch");
    const holder = document.createDocumentFragment();
    board.coords = Object.fromEntries(Object.entries(nodes).map(([key, node]) => [key, compact ? compactNodes[key] : [node.x, node.y]]));
    const svg = add(holder, "svg", {class: "night-rail-map", viewBox: compact ? "0 0 360 310" : "0 0 760 300", role: "group", "aria-label": "线路图，可切换 A、B、C 道岔"});
    add(svg, "title", {}, "调度线路图");
    background(svg, board.id, compact);
    const beds = add(svg, "g", {"aria-hidden": "true"});
    const tracks = add(svg, "g", {"aria-hidden": "true"});
    const arrows = add(svg, "g", {"aria-hidden": "true"});
    const blades = add(svg, "g", {"aria-hidden": "true"});
    const places = add(svg, "g");
    const switches = add(svg, "g");
    board.trainLayer = add(svg, "g", {class: "live-trains"});
    board.routes = {};
    board.stations = {};
    board.controls = {};
    board.markers = {};
    for (const [key, node] of Object.entries(nodes)) {
      const at = board.coords[key];
      for (const next of node.next || []) {
        const points = pointsFor(at, board.coords[next], compact);
        const d = linePath(points);
        add(beds, "path", {class: "rail-bed", d});
        const rail = add(tracks, "path", {class: "rail", d});
        routeMark(arrows, points);
        let blade;
        if (switchKeys.includes(key)) {
          const angle = Math.atan2(points[1][1] - at[1], points[1][0] - at[0]);
          const end = point(at[0] + Math.cos(angle) * (compact ? 14 : 19), at[1] + Math.sin(angle) * (compact ? 14 : 19));
          blade = add(blades, "path", {class: "blade", d: linePath([at, end])});
        }
        board.routes[edgeID(key, next)] = {rail, blade, points};
      }
      const [x, y] = at;
      const entry = origins.includes(key);
      if (entry || terminals.includes(key)) {
        const place = add(places, "g");
        board.stations[key] = add(place, "circle", {cx: x, cy: y, r: entry ? 5 : 7, class: "station-rim"});
        if (!entry) add(place, "circle", {cx: x, cy: y, r: 2.3, fill: "#aebfaa"});
        const lx = compact ? x - 27 : (entry ? x - 17 : x + 18);
        const ly = compact ? (entry ? y - 20 : y + 29) : (entry ? y + 32 : y + 5);
        stationLabel(place, key, node.name, lx, ly, entry, compact);
      } else if (switchKeys.includes(key)) {
        board.controls[key] = createSwitch(board, switches, key);
      } else {
        add(places, "circle", {cx: x, cy: y, r: 3.6, fill: "#213c30", stroke: "#b7c3aa", "stroke-width": 1.4});
      }
    }
    element.replaceChildren(holder);
    if (previouslyFocused && board.controls[previouslyFocused]) board.controls[previouslyFocused].control.focus({preventScroll: true});
  }

  function activeRoutes(nodes, state) {
    const active = new Set(), seen = new Set();
    for (const source of [...origins, ...Object.values(state.positions)]) {
      let key = source;
      while (nodes[key] && !seen.has(key)) {
        seen.add(key);
        const dest = nodes[key].next?.[state.switches[key] || 0];
        if (!dest) break;
        active.add(edgeID(key, dest));
        key = dest;
      }
    }
    return {active, seen};
  }

  function trainMarker(board, id, destination) {
    const mark = add(board.trainLayer, "g", {class: "train-mark", role: "img"});
    const title = add(mark, "title");
    const codeWidth = id.length * 7.8, nameWidth = destination.length * 12;
    const half = Math.ceil((codeWidth + nameWidth + 31) / 2);
    const leader = add(mark, "path", {stroke: "#e28a65", "stroke-width": 1.6, fill: "none"});
    const hull = add(mark, "g");
    const bodyPath = board.compact
      ? 'M' + (-half + 5) + ' -12H' + (half - 5) + 'q5 0 5 5V4q0 5-5 5H7l-7 5-7-5H' + (-half + 5) + 'q-5 0-5-5V-7q0-5 5-5z'
      : 'M' + (-half + 5) + ' -12H' + (half - 8) + 'q3 0 5 3l5 7q2 3-1 6l-4 4q-2 2-6 2H' + (-half + 5) + 'q-5 0-5-5V-7q0-5 5-5z';
    add(hull, "path", {class: "train-hull", d: bodyPath});
    add(hull, "path", {d: 'M' + (-half + 5) + ' -6v12m3-12v12', stroke: "#f7be8a", "stroke-width": 1, opacity: .8});
    const textStart = -half + 12, dividerX = textStart + codeWidth + 3;
    add(hull, "text", {class: "map-code", x: textStart + codeWidth / 2, y: 4.6}, id);
    add(hull, "path", {d: "m" + dividerX + " -3 3 3-3 3", stroke: "#f8c5a1", "stroke-width": 1.2, fill: "none"});
    add(hull, "text", {class: "train-destination", x: dividerX + 7 + nameWidth / 2, y: 4}, destination);
    const lampPath = board.compact ? "M-3.8 8h7.6L0 11.2z" : 'M' + (half - 3) + ' -6l4 6h-3.5l-2-6z';
    add(hull, "path", {class: "headlamp", d: lampPath});
    return {mark, title, leader, key: null, point: null, half, destination};
  }

  function moveTrains(board, state) {
    for (const [id, marker] of Object.entries(board.markers)) {
      if (!state.positions[id] || state.delivered?.includes(id) || board.level.trains.some(t => t.id === id && window.NightRail.nodes[t.to]?.name !== marker.destination)) {
        marker.mark.remove();
        delete board.markers[id];
      }
    }
    const rows = new Map();
    for (const [id, key] of Object.entries(state.positions)) {
      if (state.delivered?.includes(id) || !board.coords[key]) continue;
      const scheduled = board.level.trains.find(train => train.id === id);
      const destination = window.NightRail.nodes[scheduled?.to]?.name || "";
      const marker = board.markers[id] || (board.markers[id] = trainMarker(board, id, destination));
      const row = rows.get(key) || 0;
      rows.set(key, row + 1);
      const [x, y] = board.coords[key];
      // The leading end stops just short of the points, keeping the turnout indication visible.
      const offset = board.compact
        ? point(switchKeys.includes(key) ? (key === "C" ? -25 : 25) : 0, origins.includes(key) ? 4 : -18)
        : point(origins.includes(key) ? -8 : -marker.half - (key === "D" ? 20 : 7), 0);
      const stackX = board.compact && row ? (x < 180 ? 100 : -100) * row : 0;
      const stackY = board.compact ? 0 : row * 28;
      const at = point(x + offset[0] + stackX, y + offset[1] + stackY);
      if (board.compact || row) {
        const dx = x - at[0], dy = y - at[1];
        const distance = Math.hypot(dx, dy), fraction = distance > 8 ? (distance - 8) / distance : 0;
        marker.leader.setAttribute("d", linePath([[0, board.compact ? 13 : 0], [dx * fraction, dy * fraction]]));
      } else marker.leader.removeAttribute("d");
      const location = window.NightRail.nodes[key].name;
      const trainLabel = id + " 开往" + destination + "，位于" + location;
      marker.title.textContent = trainLabel;
      marker.mark.setAttribute("aria-label", trainLabel);
      marker.mark.setAttribute("transform", "translate(" + at.join(" ") + ")");
      if (marker.key !== key && marker.animation) {
        marker.animation.cancel();
        marker.animation = null;
      }
      if (marker.key && marker.key !== key && marker.mark.animate && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const way = board.routes[edgeID(marker.key, key)];
        if (way) {
          const frames = [marker.point, ...way.points.slice(1, -1).map(([px, py]) => point(px + offset[0], py + offset[1])), at];
          const total = frames.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - frames[i][0], p[1] - frames[i][1]), 0);
          let distance = 0;
          marker.animation = marker.mark.animate(frames.map((p, i) => {
            if (i) distance += Math.hypot(p[0] - frames[i - 1][0], p[1] - frames[i - 1][1]);
            return {transform: "translate(" + p[0] + "px," + p[1] + "px)", offset: Math.min(1, distance / total)};
          }), {duration: 280, easing: "ease-in-out"});
        }
      }
      marker.key = key;
      marker.point = at;
    }
  }

  function refresh(board) {
    const nodes = window.NightRail.nodes, state = board.state;
    const {active, seen} = activeRoutes(nodes, state);
    const locked = state.status === "won" || state.status === "lost";
    for (const [key, node] of Object.entries(nodes)) {
      if (board.stations[key]) board.stations[key].classList.toggle("is-live", seen.has(key));
      for (const [index, dest] of (node.next || []).entries()) {
        const id = edgeID(key, dest), {rail, blade} = board.routes[id];
        rail.classList.toggle("is-live", active.has(id));
        if (blade) blade.style.display = (state.switches[key] || 0) === index ? "" : "none";
      }
      if (board.controls[key]) {
        const {control, title} = board.controls[key];
        const position = state.switches[key] || 0;
        const description = "道岔 " + key + "，" + (position ? "分岔" : "直行") + "，通往" + nodes[node.next[position]].name;
        control.setAttribute("aria-pressed", String(!!position));
        control.setAttribute("aria-label", description);
        control.setAttribute("aria-disabled", String(locked));
        control.setAttribute("tabindex", locked ? "-1" : "0");
        title.textContent = description;
      }
    }
    moveTrains(board, state);
  }

  function draw(element, level, state, onToggle) {
    let board = boards.get(element);
    if (!board) {
      board = {element, id: "night-map-" + (++sequence) + "-", compact: null};
      boards.set(element, board);
      if (typeof ResizeObserver !== "undefined") {
        board.observer = new ResizeObserver(() => {
          if (element.clientWidth && board.compact !== (element.clientWidth < 525)) draw(element, board.level, board.state, board.onToggle);
        });
        board.observer.observe(element);
      }
    }
    Object.assign(board, {level, state, onToggle});
    const compact = element.clientWidth ? element.clientWidth < 525 : window.innerWidth < 525;
    if (board.compact !== compact || !element.contains(board.trainLayer || null)) {
      board.compact = compact;
      build(board);
    }
    refresh(board);
  }

  window.NightBoard = {draw};
})();
