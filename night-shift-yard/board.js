(() => {
  'use strict';

  const NS = 'http://www.w3.org/2000/svg';
  const mono = '"IBM Plex Mono", "SFMono-Regular", Consolas, "Liberation Mono", monospace';
  const colors = { A: '#a5e9c0', B: '#ffaf7d', C: '#cebcf8' };
  const amber = '#ffb36c';
  const boards = new WeakMap();
  const observed = new WeakSet();
  const mobile = globalThis.matchMedia?.('(max-width:580px)');
  let sequence = 0;

  function add(parent, name, attributes = {}, content) {
    const child = document.createElementNS(NS, name);
    for (const [key, value] of Object.entries(attributes)) child.setAttribute(key, value);
    if (content !== undefined) child.textContent = content;
    parent.appendChild(child);
    return child;
  }

  function line(parent, d, stroke, width, other = {}) {
    return add(parent, 'path', { d, fill: 'none', stroke, 'stroke-width': width, ...other });
  }

  function printed(parent, x, y, content, attrs = {}) {
    return add(parent, 'text', { x, y, 'dominant-baseline': 'middle', ...attrs }, content);
  }

  function backdrop(svg, defs, prefix, width, height) {
    const minor = add(defs, 'pattern', { id: prefix + 'grid', width: 20, height: 20, patternUnits: 'userSpaceOnUse' });
    line(minor, 'M20 0H0V20', '#42644f', 0.75, { opacity: 0.29 });
    const major = add(defs, 'pattern', { id: prefix + 'major', width: 100, height: 100, patternUnits: 'userSpaceOnUse' });
    line(major, 'M100 0H0V100', '#617d68', 0.95, { opacity: 0.19 });
    add(major, 'circle', { cx: 0, cy: 0, r: 1.2, fill: '#86a08e', opacity: 0.48 });
    const hatch = add(defs, 'pattern', { id: prefix + 'hatch', width: 7, height: 7, patternUnits: 'userSpaceOnUse' });
    line(hatch, 'M-1 1L1 -1M0 7L7 0M6 8L8 6', '#71927b', 0.9);

    const g = add(svg, 'g', { 'aria-hidden': 'true', 'pointer-events': 'none' });
    add(g, 'rect', { width, height, fill: '#13251e' });
    for (const id of ['grid', 'major']) add(g, 'rect', { width, height, fill: 'url(#' + prefix + id + ')' });

    // Etched depot footprints sit beyond the operating tracks.
    const plan = add(g, 'g', { opacity: 0.21, stroke: '#70907b', 'stroke-width': 0.85, fill: 'none',
      transform: 'scale(' + width / 800 + ' ' + height / 400 + ')' });
    line(plan, 'M-6 62H124L143 43H234M-6 66H127L146 47H234M379 19H520L535 33H618', '#70907b', 0.8);
    add(plan, 'path', { d: 'M262 27h72v18h-17v9h-55z', fill: 'url(#' + prefix + 'hatch)' });
    line(plan, 'M256 21h84v29h-19v10h-65zM273 26v-6m13 6v-6m13 6v-6', '#70907b', 0.9);
    const depot = add(plan, 'g', { transform: 'translate(33 319)' });
    add(depot, 'path', { d: 'M0 11h58v27H0zM62 4h40v34H62z', fill: 'url(#' + prefix + 'hatch)' });
    line(depot, 'M-6 5h58v-7h56v46H-6zM13 12v24m15-24v24m15-24v24m22-22h34m-34 8h34', '#70907b', 0.85);
    line(plan, 'M172 395v-14l27-27h78l19 19h111m-231 22v-12l25-25h75l19 19h108', '#70907b', 0.85);
    const tanks = add(plan, 'g', { transform: 'translate(597 335)' });
    add(tanks, 'rect', { x: -16, y: -16, width: 87, height: 34, rx: 2 });
    for (const cx of [0, 27, 54]) {
      add(tanks, 'circle', { cx, cy: 0, r: 11 });
      add(tanks, 'circle', { cx, cy: 0, r: 8.8 });
      line(tanks, 'M' + (cx - 5) + ' 0h10m-5-5v10', '#70907b', 0.75);
    }
    line(plan, 'M672 332h56l24 24h54m-134-20h54l24 24h56', '#70907b', 0.9);

    const register = add(g, 'g', { stroke: '#74917d', opacity: 0.52, 'stroke-width': 0.9, fill: 'none' });
    for (const [x, y] of [[18, 17], [width-18, 17], [18, height-17], [width-18, height-17]]) {
      add(register, 'path', { d: 'M' + (x - 4) + ' ' + y + 'h8M' + x + ' ' + (y - 4) + 'v8' });
    }
    let ticks = '';
    for (let x = 40; x < width-20; x += 20) {
      const tickSize = x % 100 === 0 ? 6 : 3;
      ticks += 'M' + x + ' 0v' + tickSize + 'M' + x + ' ' + height + 'v-' + tickSize;
    }
    line(register, ticks, '#789683', 0.85);
  }

  const midpoint = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
  const point = p => p.x + ' ' + p.y;

  function toward(a, b, distance) {
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    if (!length) return a;
    return { x: a.x + (b.x - a.x) * distance / length, y: a.y + (b.y - a.y) * distance / length };
  }

  function trackGeometry(nodes) {
    const incoming = Object.fromEntries(Object.keys(nodes).map(id => [id, []]));
    for (const [id, node] of Object.entries(nodes)) {
      for (const target of node.next || []) incoming[target].push(id);
    }

    // Split each rounded bend in half so trains follow the rails across a tick boundary.
    const bends = {};
    for (const [id, node] of Object.entries(nodes)) {
      if (incoming[id].length !== 1 || node.next?.length !== 1 || node.switch || node.terminal) continue;
      const before = nodes[incoming[id][0]];
      const after = nodes[node.next[0]];
      const radius = Math.min(13, Math.hypot(before.x - node.x, before.y - node.y) / 3,
        Math.hypot(after.x - node.x, after.y - node.y) / 3);
      const start = toward(node, before, radius);
      const end = toward(node, after, radius);
      const left = midpoint(start, node);
      const right = midpoint(end, node);
      bends[id] = { start, end, left, right, middle: midpoint(left, right) };
    }

    const edges = [];
    for (const [id, node] of Object.entries(nodes)) {
      for (const target of node.next || []) {
        const start = bends[id];
        const end = bends[target];
        let d = start ? 'M' + point(start.middle) + 'Q' + point(start.right) + ' ' + point(start.end) : 'M' + point(node);
        d += 'L' + point(end ? end.start : nodes[target]);
        if (end) d += 'Q' + point(end.left) + ' ' + point(end.middle);
        edges.push({ id, target, d });
      }
    }
    return { edges, incoming, bends };
  }

  function origin(svg, node, narrow) {
    const x = narrow ? 9 : Math.max(22, node.x - 75);
    const g = add(svg, 'g', { transform: 'translate(' + x + ' ' + node.y + ')', 'pointer-events': 'none' });
    line(g, 'M1 0H' + (node.x - x), '#809b88', 2.4, { 'stroke-dasharray': '3 5', opacity: 0.67 });
    line(g, 'M0 -4l5 4-5 4m8-8 5 4-5 4', '#b6c8b8', 1.8, { 'stroke-linejoin': 'round' });
    printed(g, 0, 22, node.label || '入口', { fill: '#adc0af', 'font-size': 13, 'font-weight': 500 });
  }

  function station(svg, node) {
    const key = node.terminal;
    const color = colors[key] || colors.A;
    const g = add(svg, 'g', { transform: 'translate(' + node.x + ' ' + node.y + ')', 'pointer-events': 'none' });
    add(g, 'title', {}, key + ' 站台 ' + (node.label || ''));
    line(g, 'M-15 0H6', color, 5);
    line(g, 'M-2 -7V7', color, 2.5);
    add(g, 'rect', { x: 7, y: -16, width: 32, height: 32, rx: 3, fill: '#1c3028', stroke: color, 'stroke-width': 1.5 });
    printed(g, 23, 1, key, { fill: color, 'font-size': 20, 'font-weight': 700, 'text-anchor': 'middle', 'font-family': mono });
    printed(g, 47, 1, node.label || ({ A: '北站', B: '东站', C: '南站' }[key] || ''), {
      fill: color, 'font-size': 15, 'font-weight': 650
    });
    return g;
  }

  function createSwitch(board, svg, node, edges) {
    const targets = node.next.map(target => board.level.nodes[target]);
    const split = targets.every(next => next.y !== node.y) && targets[0].y < node.y && targets[1].y > node.y;
    const side = split ? 0 : targets.reduce((sum, next) => sum + next.y - node.y, 0) < 0 ? 1 : -1;
    const g = add(svg, 'g', { class: 'yb-switch', role: 'button', tabindex: 0, 'data-switch': node.switch,
      transform: 'translate(' + node.x + ' ' + node.y + ')', style: 'cursor:pointer;outline:none;touch-action:manipulation' });
    const title = add(g, 'title');
    add(g, 'rect', { x: -22, y: side === 0 ? -21 : side > 0 ? -16 : -43, width: 44, height: side === 0 ? 42 : 59, fill: 'transparent' });
    const tagX = split ? 42 : board.narrow ? 0 : -12;
    const tagY = side * 30;
    line(g, split ? 'M10 0h12' : 'M0 ' + (side * 8) + 'L' + tagX + ' ' + (side * 17) + 'V' + (side * 22), '#bd935e', 1);
    add(g, 'rect', { x: tagX - 22, y: tagY - 9.5, width: 44, height: 19, rx: 2, fill: '#332c20', stroke: '#b88c59', 'stroke-width': 0.9 });
    printed(g, tagX - 7, tagY + 0.65, node.switch, { fill: '#ffd099', 'font-family': mono, 'font-weight': 700, 'font-size': 13,
      'letter-spacing': 0.8, 'text-anchor': 'middle' });
    const arrowMount = add(g, 'g', { transform: 'translate(' + (tagX + 12) + ' ' + tagY + ')' });
    const arrow = line(arrowMount, 'M-4.5 0h9m-3.5-3.5L4.5 0 1 3.5', amber, 1.65, { 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
    add(g, 'circle', { class: 'yb-focus', r: 16, stroke: '#ffe5bb', 'stroke-width': 1.5, fill: 'none', 'stroke-dasharray': '2.5 2.5', opacity: 0 });
    add(g, 'circle', { r: 11.5, fill: '#17231b', stroke: '#513f28', 'stroke-width': 2 });
    add(g, 'circle', { r: 8.25, fill: '#3a2d1e', stroke: amber, 'stroke-width': 2.3 });
    const lever = add(g, 'g');
    line(lever, 'M-3 2L11 -0.5', '#181f18', 4.5, { 'stroke-linecap': 'round' });
    line(lever, 'M-3 2L11 -0.5', '#ffc18a', 2.5, { 'stroke-linecap': 'round' });
    add(lever, 'circle', { cx: 11, cy: -0.5, r: 2.35, fill: '#ff9657' });
    add(g, 'circle', { r: 2.2, fill: '#ffe4b8' });

    const activate = () => {
      if (!board.locked) board.options.onSwitch?.(node.switch);
    };
    g.addEventListener('click', activate);
    g.addEventListener('keydown', event => {
      if (!['Enter', ' ', 'Spacebar'].includes(event.key)) return;
      event.preventDefault();
      if (!event.repeat) activate();
    });
    const selected = edges.map(edge => {
      const path = line(board.selection, edge.d, amber, 4, { 'stroke-linecap': 'round', 'stroke-dasharray': '34 1200', display: 'none' });
      return path;
    });
    return { node, targets, lever, arrow, g, title, selected, side, tagX, tagY, value: null };
  }

  function locomotive(svg, train, index) {
    const color = colors[train.to] || colors.A;
    const group = add(svg, 'g', { 'pointer-events': 'none', 'aria-hidden': 'true', display: 'none' });
    const halo = add(group, 'ellipse', { rx: 24, ry: 14, fill: 'none', stroke: '#ffd9a8', opacity: 0.8, 'stroke-width': 1.3, 'stroke-dasharray': '3 3' });
    const vehicle = add(group, 'g');
    add(vehicle, 'path', { d: 'M-15 -6.5H7l7 4v8L10 8H-15l-2-2V-4z', fill: '#0c1a14', stroke: '#17251c', 'stroke-width': 3 });
    const body = add(vehicle, 'path', { d: 'M-15 -6H7l7 4v7l-3 2H-15l-1-1.5v-10z', fill: '#ff8957', stroke: '#ffba87', 'stroke-width': 1.3 });
    line(vehicle, 'M-10 -3v5m3-5v5m3-5v5', '#9e5534', 1.1);
    add(vehicle, 'path', { d: 'M0 -5.5h7L13 -2v6.5H0z', fill: color });
    add(vehicle, 'path', { d: 'M3 -3.5h4.5l3.5 2v2H3z', fill: '#26342a' });
    line(vehicle, 'M-12 4h21', color, 2.35);
    add(vehicle, 'rect', { x: 11, y: 2, width: 3, height: 2, rx: 0.7, fill: '#fff3cf' });
    const tag = add(group, 'g');
    const tagWidth = Math.max(55, 28 + String(train.id).length * 7.2);
    const leader = line(tag, 'M0 0v7', '#a5b5a5', 1);
    add(tag, 'rect', { x: -tagWidth / 2, y: -19, width: tagWidth, height: 20, rx: 2, fill: '#203128', stroke: '#748b78', 'stroke-width': 1 });
    const split = tagWidth / 2 - 17;
    add(tag, 'rect', { x: split, y: -18, width: 16, height: 18, rx: 1, fill: color });
    printed(tag, -8, -8.5, train.id, { 'font-size': 12, 'font-family': mono, fill: '#eeeada', 'text-anchor': 'middle', 'font-weight': 700 });
    printed(tag, split + 8, -8.5, train.to, { 'font-size': 12, 'font-family': mono, fill: '#1a2b20', 'text-anchor': 'middle', 'font-weight': 700 });
    return { index, group, halo, vehicle, tag, tagWidth, body, leader };
  }

  function build(svg, source, narrow) {
    const level = narrow ? { ...source, nodes: Object.fromEntries(Object.entries(source.nodes).map(([id, node]) =>
      [id, { ...node, x: 43 + (node.x - 98) * 0.494, y: 150 + (node.y - 190) * 0.78 }])) } : source;
    const width = narrow ? 420 : 800;
    const height = narrow ? 300 : 400;
    const focused = svg.contains(document.activeElement) ? document.activeElement.getAttribute('data-switch') : null;
    svg.replaceChildren();
    svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    svg.setAttribute('role', 'group');
    svg.setAttribute('aria-label', (level.name || '') + ' 铁路调度图');
    const prefix = 'yard-board-' + (++sequence) + '-';
    add(svg, 'title', {}, (level.name || '') + ' 铁路调度图');
    const defs = add(svg, 'defs');
    add(defs, 'style', {}, '.yb-switch:hover .yb-focus{opacity:.5}.yb-switch:focus-visible .yb-focus{opacity:1}');
    backdrop(svg, defs, prefix, width, height);
    const { edges, incoming, bends } = trackGeometry(level.nodes);
    const bed = add(svg, 'g', { 'pointer-events': 'none', 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    const batchPath = edges.map(edge => edge.d).join(' ');
    line(bed, batchPath, '#132019', 16);
    line(bed, batchPath, '#748a75', 13, { 'stroke-dasharray': '1.75 7', 'stroke-linecap': 'butt', opacity: 0.78 });
    line(bed, batchPath, '#a6bba6', 7.5);
    line(bed, batchPath, '#26392d', 3.4);
    const paths = new Map();
    for (const edge of edges) {
      const path = add(bed, 'path', { d: edge.d, fill: 'none', stroke: 'none' });
      const length = typeof path.getTotalLength === 'function' ? path.getTotalLength() : 0;
      paths.set(edge.id + '/' + edge.target, { path, length });
    }

    const selection = add(svg, 'g', { 'pointer-events': 'none' });
    const board = { source, level, narrow, paths, selection, switches: new Map(), cars: new Map(), options: {}, bends, labelObstacles: [] };
    const junctions = add(svg, 'g');
    const origins = new Set(level.trains.map(train => train.origin));
    for (const [id, node] of Object.entries(level.nodes)) {
      if (origins.has(id)) {
        origin(junctions, node, narrow);
        board.labelObstacles.push({ left: 7, right: 42, top: node.y + 13, bottom: node.y + 30 });
      }
      if (node.terminal) {
        station(junctions, node);
        board.labelObstacles.push({ left: node.x + 5, right: node.x + 100, top: node.y - 17, bottom: node.y + 17 });
      }
      if (node.switch) {
        const control = createSwitch(board, junctions, node, edges.filter(edge => edge.id === id));
        board.switches.set(node.switch, control);
        board.labelObstacles.push({ left: node.x + control.tagX - 23, right: node.x + control.tagX + 23,
          top: node.y + control.tagY - 10, bottom: node.y + control.tagY + 10 });
      }
      if (incoming[id].length > 1 && !node.switch && !node.terminal) {
        add(junctions, 'circle', { cx: node.x, cy: node.y, r: 4, fill: '#a6bba6', stroke: '#304436', 'stroke-width': 1.3 });
      }
    }
    const vehicles = add(svg, 'g', { 'pointer-events': 'none' });
    level.trains.forEach((train, index) => board.cars.set(train.id, locomotive(vehicles, train, index)));
    if (focused) board.switches.get(focused)?.g.focus({ preventScroll: true });
    boards.set(svg, board);
    return board;
  }

  function showSwitches(board, frame) {
    board.locked = frame.status === 'won' || frame.status === 'failed';
    for (const [id, control] of board.switches) {
      control.g.setAttribute('aria-disabled', String(board.locked));
      const value = frame.switches[id] ?? control.node.initial ?? 0;
      if (value === control.value) continue;
      control.value = value;
      const target = control.targets[value];
      const angle = Math.atan2(target.y - control.node.y, target.x - control.node.x) * 180 / Math.PI;
      control.lever.setAttribute('transform', 'rotate(' + angle + ')');
      control.arrow.setAttribute('transform', 'rotate(' + angle + ')');
      control.selected.forEach((path, index) => path.setAttribute('display', index === value ? 'inline' : 'none'));
      const direction = target.y < control.node.y ? '向上' : target.y > control.node.y ? '向下' : '直行';
      const label = id + ' 道岔，当前' + direction;
      control.title.textContent = label;
      control.g.setAttribute('aria-label', label);
      control.g.setAttribute('aria-pressed', String(Boolean(value)));
    }
  }

  function position(board, train, t, fallback) {
    const node = board.level.nodes[train.node] || fallback;
    const from = board.level.nodes[train.from] || node;
    if (from === node) return { ...(board.bends[train.node]?.middle || node), angle: 0 };
    const edge = board.paths.get(train.from + '/' + train.node);
    if (!edge?.length || typeof edge.path.getPointAtLength !== 'function') {
      return { x: from.x + (node.x - from.x) * t, y: from.y + (node.y - from.y) * t,
        angle: Math.atan2(node.y - from.y, node.x - from.x) * 180 / Math.PI };
    }
    const distance = t * edge.length;
    const p = edge.path.getPointAtLength(distance);
    const previous = edge.path.getPointAtLength(Math.max(0, distance - 0.6));
    const next = edge.path.getPointAtLength(Math.min(edge.length, distance + 0.6));
    return { x: p.x, y: p.y, angle: Math.atan2(next.y - previous.y, next.x - previous.x) * 180 / Math.PI };
  }

  function compactTag(p, width, preferred, obstacles) {
    // Keep the first clear position closest to its train. If traffic fills
    // every candidate, choose the position covering the smallest label area.
    const other = preferred < 0 ? 36 : -14;
    const outer = preferred < 0 ? preferred - 23 : preferred + 23;
    const otherOuter = other < 0 ? other - 23 : other + 23;
    let best;
    for (const dy of [preferred, other, outer, otherOuter]) {
      for (const dx of [0, -16, 16, -30, 30]) {
        const cx = Math.max(width / 2 + 3, Math.min(417 - width / 2, p.x + dx));
        const y = Math.max(22, Math.min(296, p.y + dy));
        const rect = { left: cx - width / 2 - 1, right: cx + width / 2 + 1, top: y - 20, bottom: y + 2 };
        const overlap = obstacles.reduce((sum, box) => sum +
          Math.max(0, Math.min(rect.right, box.right) - Math.max(rect.left, box.left)) *
          Math.max(0, Math.min(rect.bottom, box.bottom) - Math.max(rect.top, box.top)), 0);
        if (!best || overlap < best.overlap) best = { dx: cx - p.x, dy: y - p.y, rect, overlap };
        if (overlap === 0) break;
      }
      if (best.overlap === 0) break;
    }
    obstacles.push(best.rect);
    return best;
  }

  function showTrains(board, frame, options) {
    const t = Number.isFinite(options.progress) ? Math.max(0, Math.min(1, options.progress)) : 1;
    const activeOrigins = new Set();
    for (const train of frame.trains) {
      if (train.status === 'moving' || train.status === 'failed') {
        activeOrigins.add(train.node);
        if (t < (board.narrow ? 1 : 0.6)) activeOrigins.add(train.from);
      }
    }
    const waitingShown = new Set();
    const failedCounts = new Map();
    const obstacles = board.narrow ? board.labelObstacles.slice() : [];
    for (const train of frame.trains) {
      const car = board.cars.get(train.id);
      if (!car) continue;
      const originId = board.level.trains[car.index].origin;
      const hiddenWaiting = activeOrigins.has(originId) || waitingShown.has(originId);
      const hidden = (train.status === 'arrived' && train.deliveredAt !== frame.tick) || (train.status === 'waiting' && hiddenWaiting);
      car.group.setAttribute('display', hidden ? 'none' : 'inline');
      if (hidden) continue;
      const isWaiting = train.status === 'waiting';
      if (isWaiting) waitingShown.add(originId);
      const p = position(board, train, t, board.level.nodes[originId]);
      const failed = train.status === 'failed';
      const above = board.switches.get(board.level.nodes[train.node]?.switch)?.side === -1 && t > 0.65;
      const stack = failed ? (failedCounts.get(train.node) || 0) : 0;
      if (failed) failedCounts.set(train.node, stack + 1);
      car.group.setAttribute('transform', 'translate(' + p.x + ' ' + p.y + ')');
      car.group.setAttribute('opacity', isWaiting ? '0.72' : '1');
      car.vehicle.setAttribute('transform', 'rotate(' + p.angle + ')');
      const preferred = stack || above ? 36 : -14;
      const label = board.narrow ? compactTag(p, car.tagWidth, preferred, obstacles) : { dx: stack ? -28 : 0, dy: preferred };
      car.tag.setAttribute('transform', 'translate(' + label.dx + ' ' + label.dy + ')');
      const aboveTrain = label.dy < 0;
      car.leader.setAttribute('d', 'M0 ' + (aboveTrain ? 0 : -19) + 'L' + (-label.dx) + ' ' + ((aboveTrain ? -8 : 8) - label.dy));
      car.body.setAttribute('fill', failed ? '#ef7159' : isWaiting ? '#baa079' : '#ff8957');
      const focusID = options.focusTrain?.id ?? options.focusTrain;
      car.halo.setAttribute('display', focusID === train.id ? 'inline' : 'none');
    }
  }

  function render(svg, level, frame, options = {}) {
    if (mobile && !observed.has(svg)) {
      const resize = () => {
        if (svg.isConnected === false) {
          if (mobile.removeEventListener) mobile.removeEventListener('change', resize);
          else mobile.removeListener?.(resize);
          observed.delete(svg);
          return;
        }
        const current = boards.get(svg);
        if (current) render(svg, current.source, current.frame, current.options);
      };
      if (mobile.addEventListener) mobile.addEventListener('change', resize);
      else mobile.addListener?.(resize);
      observed.add(svg);
    }
    const cached = boards.get(svg);
    const narrow = Boolean(mobile?.matches);
    const board = cached?.source === level && cached.narrow === narrow ? cached : build(svg, level, narrow);
    board.frame = frame;
    board.options = options;
    showSwitches(board, frame);
    showTrains(board, frame, options);
  }

  globalThis.YardBoard = { render };
})();
