(() => {
  "use strict";

  const svgNS = "http://www.w3.org/2000/svg";
  let boardCount = 0;

  function svg(tag, attrs = {}, children = []) {
    const element = document.createElementNS(svgNS, tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    for (const child of children) element.append(child);
    return element;
  }

  function words(value, attrs) {
    return svg("text", attrs, [document.createTextNode(value)]);
  }

  function path(points) {
    return points.map((p, i) => (i ? "L" : "M") + p.x + " " + p.y).join(" ");
  }

  // Restrict all bends to 45 or 90 degrees, including on narrow panels.
  function railPoints(from, to) {
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const spread = Math.abs(dx) - Math.abs(dy);
    if (!dx || !dy || Math.abs(spread) < Math.max(2, Math.min(Math.abs(dx), Math.abs(dy)) * 0.12)) return [from, to];
    if (spread > 0) {
      const horizontal = Math.sign(dx) * spread;
      if (from.type === "switch" && to.type !== "switch") {
        return [from, {x: to.x - horizontal, y: to.y}, to];
      }
      if (to.type === "switch" && from.type !== "switch") {
        return [from, {x: from.x + horizontal, y: from.y}, to];
      }
      return [from, {x: from.x + horizontal / 2, y: from.y}, {x: to.x - horizontal / 2, y: to.y}, to];
    }
    // Both turnout blades leave their pivot immediately. The intervening
    // vertical section absorbs the additional height on compact diagrams.
    const x = (from.x + to.x) / 2;
    const offset = Math.sign(dy) * Math.abs(dx) / 2;
    return [from, {x, y: from.y + offset}, {x, y: to.y - offset}, to];
  }

  function course(points) {
    const segments = points.slice(1).map((end, index) => {
      const start = points[index];
      return {start, end, length: Math.hypot(end.x - start.x, end.y - start.y)};
    }).filter(segment => segment.length);
    const length = segments.reduce((sum, item) => sum + item.length, 0);
    function at(distance) {
      let left = Math.max(0, Math.min(length, distance));
      for (const {start, end, length: part} of segments) {
        if (left <= part) {
          const dx = (end.x - start.x) / part;
          const dy = (end.y - start.y) / part;
          return {x: start.x + dx * left, y: start.y + dy * left, dx, dy};
        }
        left -= part;
      }
      return {...points[points.length - 1], dx: 1, dy: 0};
    }
    return {at, length};
  }

  function dimensions(width) {
    const w = Math.max(410, Math.min(1000, width * 1.15));
    return {w, h: 285 + (w - 410) * 75 / 590, compact: w < 660};
  }

  function fixtureGrid(id, w, h) {
    const defs = svg("defs", {}, [
      svg("pattern", {id: id + "-grid", width: 24, height: 24, patternUnits: "userSpaceOnUse"}, [
        svg("circle", {cx: 0.9, cy: 0.9, r: 0.85, fill: "#879287", opacity: 0.36}),
      ]),
    ]);
    const group = svg("g", {"aria-hidden": "true"});
    group.append(svg("rect", {width: w, height: h, fill: "url(#" + id + "-grid)"}));
    let marks = "";
    for (const x of [19, w - 19]) {
      for (const y of [17, h - 17]) {
        marks += "M" + (x - 4) + " " + y + "h8M" + x + " " + (y - 4) + "v8";
      }
    }
    group.append(svg("path", {d: marks, fill: "none", stroke: "#747e70", opacity: 0.48, "stroke-width": 1}));
    return [defs, group];
  }

  function drawRail(from, to, active, compact) {
    const points = railPoints(from, to);
    const d = path(points);
    const rail = svg("g", {class: "tb-rail" + (active ? "" : " tb-idle"), "aria-hidden": "true"});
    const route = course(points);
    const step = compact ? 15 : 18;
    const count = Math.floor((route.length - 9) / step);
    let sleepers = "";
    for (let n = 0; n < count; n++) {
      const p = route.at((route.length - (count - 1) * step) / 2 + n * step);
      const ux = -p.dy * 4.6;
      const uy = p.dx * 4.6;
      sleepers += "M" + (p.x - ux) + " " + (p.y - uy) + "l" + (ux * 2) + " " + (uy * 2);
    }
    rail.append(
      svg("path", {d: sleepers, class: "tb-sleepers"}),
      svg("path", {d, class: "tb-bed"}),
      svg("path", {d, class: "tb-steel"}),
      svg("path", {d, class: "tb-groove"})
    );
    return rail;
  }

  function drawTerminal(node, train, compact) {
    const tint = train?.color || "#d9d2b6";
    const g = svg("g", {transform: "translate(" + node.x + " " + node.y + ")", style: "color:" + tint, class: "tb-terminal"});
    g.append(
      svg("rect", {x: -8, y: -9, width: 16, height: 18, rx: 2, class: "tb-terminal-case"}),
      svg("rect", {x: -4, y: -5, width: 8, height: 10, rx: 1, class: "tb-terminal-core"}),
      words(node.label || node.id, {x: 0, y: compact ? 27 : 34, class: "tb-stop-text", "text-anchor": "middle"})
    );
    return g;
  }

  function drawStation(node, compact) {
    const g = svg("g", {transform: "translate(" + node.x + " " + node.y + ")", class: "tb-station"});
    const length = compact ? 24 : 36;
    let hatch = "";
    for (let x = -length / 2 + 4; x <= length / 2 - 3; x += 5) hatch += "M" + x + " 11l-3 4";
    g.append(
      svg("path", {d: "M" + (-length / 2) + " 8h" + length, class: "tb-platform"}),
      svg("path", {d: hatch, class: "tb-platform-hatch"})
    );
    if (node.label) g.append(words(node.label, {x: 0, y: compact ? 32 : 38, class: "tb-station-text", "text-anchor": "middle"}));
    return g;
  }

  function drawJoint(node, signal) {
    const g = svg("g", {transform: "translate(" + node.x + " " + node.y + ")"});
    g.append(svg("circle", {r: 4, class: "tb-joint-rim"}), svg("circle", {r: 1.7, class: "tb-joint-pin"}));
    if (signal) {
      g.append(
        svg("path", {d: "M5 -7v-10h4", class: "tb-signal-post"}),
        svg("rect", {x: 8, y: -21, width: 12, height: 8, rx: 3, class: "tb-signal-case"}),
        svg("circle", {cx: 11.5, cy: -17, r: 1.7, fill: "#b0c194"}),
        svg("circle", {cx: 16.5, cy: -17, r: 1.2, fill: "#505b50"})
      );
      if (node.label) g.append(words(node.label, {x: 0, y: 24, class: "tb-station-text", "text-anchor": "middle"}));
    }
    return g;
  }

  function routeName(pivot, branch, other) {
    if (branch.label) return branch.label;
    if (branch.switchId) return branch.switchId + " 岔";
    if (branch.y !== other.y) return branch.y < other.y ? "上线" : "下线";
    return branch.x < pivot.x ? "左线" : "右线";
  }

  function switchLabels(level, nodes, w, h, compact, tapSize) {
    // A fixed label layout for each yard size keeps the controls stationary
    // through train movements. Prefer space clear of rail and other plaques.
    const samples = [];
    for (const edge of level.edges) {
      const route = course(railPoints(nodes.get(edge.a), nodes.get(edge.b)));
      for (let d = 0; d <= route.length; d += 5) samples.push(route.at(d));
    }
    const labels = new Map();
    const obstacles = [];
    for (const node of nodes.values()) {
      if (node.label) obstacles.push({x: node.x, y: node.y + 27, rx: node.label.length * 7, ry: 11});
      if (node.type === "station" || node.type === "terminal") {
        obstacles.push({x: node.x, y: node.y - 18, rx: compact ? 28 : 40, ry: 22});
      }
    }
    for (const sw of level.switches) {
      const pivot = nodes.get(sw.node);
      const side = Math.sign(nodes.get(sw.stem).x - pivot.x) || -1;
      const branches = sw.branches.map(key => nodes.get(key));
      const names = branches.map((branch, i) => routeName(pivot, branch, branches[1 - i]));
      const widths = names.map(name => [...name].reduce((sum, glyph) => {
        const unit = glyph === " " ? 0.3 : glyph.charCodeAt(0) < 256 ? 0.62 : 1;
        return sum + unit * (compact ? 14.5 : 13);
      }, 0));
      const half = (40 + Math.max(...widths)) / 2;
      const rise = compact ? 41 : 46;
      const candidates = [[side * 6, rise], [0, -rise]];
      for (const altitude of [rise, rise + 20, rise + 42, 26]) {
        for (const drift of [0, side * 24, -side * 24, side * 45, -side * 45, side * 68, -side * 68]) {
          candidates.push([drift, altitude], [drift, -altitude]);
        }
      }
      let best;
      for (const [dx, dy] of candidates) {
        const x = pivot.x + dx, y = pivot.y + dy;
        let score = Math.hypot(dx, dy) * 0.16 + Math.abs(dx) * 0.11 + (dy < 0 ? 1.3 : 0);
        for (const p of samples) {
          if (Math.abs(x - p.x) < half + 4 && Math.abs(y - p.y) < 17) score += 12;
        }
        for (const o of obstacles) {
          const minX = half + 3 + o.rx;
          const minY = (o.button ? tapSize / 2 : 16) + o.ry;
          if (Math.abs(x - o.x) < minX && Math.abs(y - o.y) < minY) score += o.button ? 900 : 200;
        }
        if (x < half + 4 || x > w - half - 4 || y < tapSize / 2 || y > h - tapSize / 2) score += 1000;
        if (!best || score < best.score) best = {dx, dy, x, y, half, names, widths, tapSize, score};
      }
      labels.set(sw.id, best);
      obstacles.push({...best, rx: half + 2, ry: tapSize / 2, button: true});
    }
    return labels;
  }

  function drawLoopLabels(level, nodes, compact) {
    const lines = level.edges.map(({a, b}) => [nodes.get(a), nodes.get(b)]).filter(([a, b]) =>
      ["track", "signal"].includes(a.type) && ["track", "signal"].includes(b.type) && a.y === b.y);
    const layer = svg("g", {"aria-hidden": "true"});
    if (lines.length !== 2) return layer;
    lines.sort(([a], [b]) => a.y - b.y);
    lines.forEach(([a, b], index) => {
      layer.append(words(index ? "下行线" : "上行线", {
        x: (a.x + b.x) / 2, y: a.y + (index ? (a.label || b.label ? 44 : compact ? 20 : 24) : -12),
        class: "tb-track-name", "text-anchor": "middle"
      }));
    });
    return layer;
  }

  function drawSwitch(turnout, node, branch, label, upperIndex, setting, locked, compact, onToggle) {
    const description = turnout.name + "（" + turnout.id + "），" + (setting ? "反位" : "正位") + "，通往" + label.names[setting] + "，切换道岔";
    const g = svg("g", {
      class: "tb-switch", "aria-disabled": !!locked,
    });
    g.append(svg("title", {}, [document.createTextNode(description)]));

    const pivot = {x: node.x, y: node.y};
    const trajectory = course(railPoints(node, branch));
    const end = trajectory.at(Math.min(trajectory.length / 2, compact ? 14 : 22));
    const switchPoints = railPoints(node, branch);
    const tip = [pivot];
    let distance = 0;
    for (let i = 1; i < switchPoints.length; i++) {
      distance += Math.hypot(switchPoints[i].x - switchPoints[i - 1].x, switchPoints[i].y - switchPoints[i - 1].y);
      if (distance >= Math.min(trajectory.length / 2, compact ? 14 : 22)) break;
      tip.push(switchPoints[i]);
    }
    tip.push(end);
    g.append(svg("path", {d: path(tip), class: "tb-blade"}));
    const mark = svg("g", {transform: "translate(" + node.x + " " + node.y + ")"});
    const {dx: plaqueX, dy: plaqueY} = label;
    const leader = course([pivot, label]);
    const leaderStart = leader.at(9);
    const leaderEnd = leader.at(leader.length - 10);
    mark.append(
      svg("path", {d: "M" + (leaderStart.x - node.x) + " " + (leaderStart.y - node.y) + "L" + (leaderEnd.x - node.x) + " " + (leaderEnd.y - node.y), class: "tb-switch-leader"}),
      svg("circle", {r: 7.8, class: "tb-switch-hub"}),
      svg("circle", {r: 3.3, class: "tb-switch-pin"}),
      svg("circle", {r: 19, fill: "transparent"})
    );
    const button = svg("g", {transform: "translate(" + plaqueX + " " + plaqueY + ")", class: "tb-pad",
      tabindex: locked ? -1 : 0, role: "button", "data-switch": turnout.id,
      "aria-label": description, "aria-pressed": setting === 1, "aria-disabled": !!locked});
    const faceHeight = compact ? 30 : 26;
    const {half, tapSize, names, widths} = label;
    const faceWidth = 40 + widths[setting];
    const left = -faceWidth / 2;
    const icon = svg("g", {transform: "translate(" + (left + 22) + " 0) scale(0.8)"}, [
      svg("path", {d: "M0 0h4l7 -6M4 0l7 6", class: "tb-switch-glyph"}),
      svg("path", {d: "M0 0h4l7 " + (setting === upperIndex ? -6 : 6), class: "tb-switch-selected"})
    ]);
    button.append(
      svg("rect", {x: -half, y: -tapSize / 2, width: half * 2, height: tapSize, fill: "transparent", class: "tb-hit"}),
      svg("rect", {x: left, y: -faceHeight / 2 + 2, width: faceWidth, height: faceHeight + 2, rx: 3.5, class: "tb-pad-shadow"}),
      svg("rect", {x: left, y: -faceHeight / 2, width: faceWidth, height: faceHeight, rx: 3.5, class: "tb-switch-face"}),
      svg("rect", {x: left + 3, y: -10, width: 15, height: 20, rx: 1.4, class: "tb-switch-key"}),
      words(turnout.id, {x: left + 10.5, y: 4.4, class: "tb-switch-id", "text-anchor": "middle"}),
      icon, words(names[setting], {x: left + 34, y: compact ? 5 : 4.3, class: "tb-switch-route"})
    );
    mark.append(button);
    g.append(mark);
    g.addEventListener("click", () => { if (!locked) onToggle?.(turnout.id); });
    g.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        if (!locked && !event.repeat) onToggle?.(turnout.id);
      }
    });
    return g;
  }

  function trainBody(variant) {
    // Silhouettes are individual painted unit profiles; the cab faces travel.
    const shapes = [
      "M-41 -16L-35 -22H22L32 -17L40 -9L40 -5H-41Z",
      "M-40 -19Q-40 -22 -36 -22H23Q29 -22 34 -15L41 -8V-5H-40Z",
      "M-41 -16L-37 -23H25L34 -17L40 -7V-5H-41Z"
    ];
    const body = svg("g", {class: "tb-rolling-stock"});
    body.append(
      svg("path", {d: "M-37 -6H35L31 -2H-33Z", class: "tb-chassis"}),
      svg("path", {d: "M-30 -23v-2h19l4 2M-4 -23v-2h12v2", class: "tb-roof"}),
      svg("path", {d: shapes[variant % 3], class: "tb-coach"}),
      svg("path", {d: "M22 -19h4l9 9h-7z", class: "tb-cab"}),
      svg("path", {d: "M-37 -9H22l6 2h9", class: "tb-livery"}),
      svg("path", {d: "M-34 -17v7m45 -8v8", class: "tb-door"}),
      svg("path", {d: "M36 -8h4", class: "tb-headlamp"})
    );
    for (const x of [-29, -19, -9, 1]) {
      body.append(svg("rect", {x, y: -18, width: variant % 2 ? 7.5 : 6.5, height: 5.2, rx: 0.8, class: "tb-window"}));
    }
    return body;
  }

  function trainVisual(spec, variant, direction, arrowAngle, held, arrived, compact, iconScale) {
    const g = svg("g", {class: "tb-train" + (arrived ? " tb-arrived" : ""), style: "color:" + spec.color});
    const label = (spec.code || spec.id) + " " + (spec.name || "");
    const name = svg("title", {}, [document.createTextNode(label + (arrived ? " 已到达" : held ? " 等待" : ""))]);
    const car = svg("g", {transform: "scale(" + direction * iconScale + " " + iconScale + ")"}, [trainBody(variant)]);
    const labelY = compact ? -34 : -40;
    const text = words(spec.code || spec.id, {x: 0, y: labelY, class: "tb-train-code", "text-anchor": "middle"});
    const width = (spec.code || spec.id).length * (compact ? 9.5 : 8.4);
    const chip = svg("g", {transform: "translate(" + (width / 2 + 7) + " " + (labelY - 4) + ")"});
    if (arrived) chip.append(svg("path", {d: "M-2 0l2 2 4 -5", class: "tb-train-indicator"}));
    else if (held) chip.append(svg("path", {d: "M-1 -3v6M3 -3v6", class: "tb-train-indicator"}));
    else chip.append(svg("path", {d: "M-3 0h6M0 -3l3 3 -3 3", transform: "rotate(" + arrowAngle + ")", class: "tb-train-indicator"}));
    g.append(name, car, text, chip);
    return g;
  }

  function mount(host, callbacks = {}) {
    const id = "track-board-" + (++boardCount);
    const root = svg("svg", {class: "tb-diagram", role: "group", "aria-label": "铁路调度线路图"});
    host.classList.add("tb-host");
    host.replaceChildren(root);
    let lastLevel, lastTick, lastWidth, lastArgs;
    let rows = new Map();
    let active = true;
    let resizeFrame;
    let trainLayer;

    function wipeTrains() {
      for (const row of rows.values()) cancelAnimationFrame(row.frame);
      rows = new Map();
      trainLayer = svg("g", {class: "tb-trains"});
    }

    function render(level, state, options = {}) {
      if (!active || !level || !state) return;
      lastArgs = [level, state, options];
      const {w, h, compact} = dimensions(host.clientWidth || 800);
      const newMap = lastLevel !== level || lastWidth !== w;
      const forward = !newMap && state.tick === lastTick + 1;
      const moving = forward && options.animate !== false && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const reset = newMap || state.tick < lastTick || options.animate === false;
      if (reset || !trainLayer) wipeTrains();

      const focusId = document.activeElement?.getAttribute("data-switch");
      const hadFocus = focusId && root.contains(document.activeElement);
      const settings = {...state.settings, ...options.switches};
      const nodes = new Map(level.nodes.map(n => [n.id, {...n, x: n.x * w / 1000, y: n.y * h / 360}]));
      const turnouts = new Map(level.switches.map(sw => [sw.node, sw]));
      const diagram = svg("g", {class: compact ? "tb-map tb-compact" : "tb-map"});
      root.classList.toggle("tb-compact", compact);
      root.setAttribute("viewBox", "0 0 " + w + " " + h);
      function enabled(from, to) {
        const sw = turnouts.get(from);
        return !sw || sw.stem === to || sw.branches[settings[sw.id]] === to;
      }

      for (const edge of level.edges) {
        diagram.append(drawRail(nodes.get(edge.a), nodes.get(edge.b), enabled(edge.a, edge.b) && enabled(edge.b, edge.a), compact));
      }
      diagram.append(drawLoopLabels(level, nodes, compact));
      for (const node of nodes.values()) {
        if (node.type === "terminal") {
          diagram.append(drawTerminal(node, level.trains.find(item => item.destination === node.id), compact));
        } else if (node.type === "station") {
          diagram.append(drawStation(node, compact));
        } else if (node.type !== "switch") {
          diagram.append(drawJoint(node, node.type === "signal"));
        }
      }
      const tapSize = Math.max(46, Math.ceil(45 * w / (host.clientWidth || 800)));
      const labels = switchLabels(level, nodes, w, h, compact, tapSize);
      for (const sw of level.switches) {
        const setting = Number(settings[sw.id] ?? sw.initial);
        const branches = sw.branches.map(key => nodes.get(key));
        const upperIndex = branches[0].y <= branches[1].y ? 0 : 1;
        diagram.append(drawSwitch(sw, nodes.get(sw.node), branches[setting], labels.get(sw.id), upperIndex, setting, options.locked, compact, callbacks.onToggle));
      }

      state.trains.forEach((train, index) => {
        const spec = level.trains.find(item => item.id === train.id);
        const target = nodes.get(train.node);
        const previous = nodes.get(train.previous || spec.previous);
        const destination = nodes.get(spec.destination);
        const firstEdge = previous ? null : level.edges.find(({a, b}) => a === target.id || b === target.id);
        const next = firstEdge ? nodes.get(firstEdge.a === target.id ? firstEdge.b : firstEdge.a) : destination;
        const dx = previous ? target.x - previous.x : next.x - target.x;
        const dy = previous ? target.y - previous.y : next.y - target.y;
        const direction = Math.sign(dx) || rows.get(train.id)?.direction || 1;
        const arrowAngle = dx === 0 && dy !== 0 ? Math.sign(dy) * 90 : direction < 0 ? 180 : 0;
        const iconScale = Math.min(compact ? 0.8 : 1.05, (Math.min(target.x, w - target.x) - 1.5) / 42);
        let row = rows.get(train.id);
        if (!row) {
          row = {group: svg("g"), x: target.x, y: target.y, node: train.node};
          rows.set(train.id, row);
          trainLayer.append(row.group);
        }
        row.direction = direction;
        row.group.setAttribute("role", "img");
        row.group.setAttribute("aria-label", spec.code + " " + spec.name + "，目的站" + destination.label + (train.arrived ? "，已到达" : ""));
        row.group.replaceChildren(trainVisual(spec, index, direction, arrowAngle, options.held?.includes(train.id), train.arrived, compact, iconScale));
        function position(point) {
          row.x = point.x;
          row.y = point.y;
          row.group.setAttribute("transform", "translate(" + row.x + " " + row.y + ")");
        }
        if (row.node !== train.node) {
          cancelAnimationFrame(row.frame);
          if (moving) {
            const route = course(railPoints({...nodes.get(row.node), x: row.x, y: row.y}, target));
            const start = performance.now();
            const step = now => {
              const progress = Math.min(1, (now - start) / 440);
              const ease = progress * progress * (3 - 2 * progress);
              position(route.at(route.length * ease));
              if (progress < 1) row.frame = requestAnimationFrame(step);
            };
            row.frame = requestAnimationFrame(step);
          } else position(target);
        } else position(row);
        row.node = train.node;
      });
      root.replaceChildren(...fixtureGrid(id, w, h), diagram, trainLayer);
      if (hadFocus) {
        const replacement = [...diagram.querySelectorAll("[data-switch]")].find(el => el.getAttribute("data-switch") === focusId);
        if (replacement && !options.locked) replacement.focus({preventScroll: true});
      }
      lastLevel = level;
      lastWidth = w;
      lastTick = state.tick;
    }

    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(resizeFrame);
      resizeFrame = requestAnimationFrame(() => {
        if (lastArgs && dimensions(host.clientWidth || 800).w !== lastWidth) render(...lastArgs);
      });
    });
    observer.observe(host);
    return {
      render,
      destroy() {
        active = false;
        cancelAnimationFrame(resizeFrame);
        observer.disconnect();
        wipeTrains();
        root.remove();
        host.classList.remove("tb-host");
      }
    };
  }

  globalThis.TrackBoard = {mount, routeName};
})();
