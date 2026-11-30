(() => {
  'use strict';

  const nodeWidth = 106;
  const nodeHeight = 44;
  const columnStep = 166;
  const rowStep = 60;
  let renderNumber = 0;

  function html(tag, className, text) {
    const element = document.createElement(tag);
    element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function svg(tag, attributes) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
    return element;
  }

  function layout(pages, report) {
    // The first column is the cover. Each following column takes one more choice to reach.
    const columns = [[1]];
    const placed = new Set([1]);
    for (const column of columns) {
      const next = [];
      for (const page of column) {
        for (const { to } of pages[page - 1].choices) {
          if (placed.has(to)) continue;
          placed.add(to);
          next.push(to);
        }
      }
      if (next.length) columns.push(next);
    }
    for (let i = 0; i < report.unreachable.length; i += 3) {
      columns.push(report.unreachable.slice(i, i + 3));
    }

    const points = new Map();
    const rows = Math.max(...columns.map(column => column.length));
    columns.forEach((column, depth) => {
      column.forEach((page, row) => points.set(page, {
        x: 30 + depth * columnStep,
        y: 16 + (row + (rows - column.length) / 2) * rowStep,
        depth
      }));
    });
    const edges = [];
    let overhead = 0;
    pages.forEach((page, index) => page.choices.forEach(({ label, to }, choiceIndex) => {
      const from = index + 1;
      const source = points.get(from);
      const target = points.get(to);
      // Long and backward routes travel above the nodes on separate tracks.
      const detour = from !== to && target.depth !== source.depth + 1;
      edges.push({ from, to, source, target, label, choiceIndex, lane: detour ? ++overhead : 0 });
    }));
    const extra = overhead ? 10 + overhead * 7 : 0;
    for (const point of points.values()) point.y += extra;
    return {
      points, edges,
      width: 60 + nodeWidth + (columns.length - 1) * columnStep,
      height: 32 + nodeHeight + (rows - 1) * rowStep + extra
    };
  }

  function connection(edge) {
    const { source, target, choiceIndex, lane } = edge;
    const sx = source.x + nodeWidth;
    const sy = source.y + nodeHeight / 2 + (choiceIndex ? 4 : -4);
    const tx = target.x - 2;
    const ty = target.y + nodeHeight / 2 + (source.y < target.y ? -4 : 4);
    if (edge.from === edge.to) {
      const radius = 23 + choiceIndex * 8;
      return `M ${sx} ${sy - 6} C ${sx + radius} ${sy - 16}, ${sx + radius} ${sy + 16}, ${sx + 2} ${sy + 6}`;
    }
    if (lane) {
      const offset = 10 + (lane % 4) * 4;
      const rail = 7 + (lane - 1) * 7;
      return `M ${sx} ${sy} H ${sx + offset} V ${rail} H ${tx - offset} V ${ty} H ${tx}`;
    }
    const middle = (sx + tx) / 2;
    return `M ${sx} ${sy} C ${middle} ${sy}, ${middle} ${ty}, ${tx} ${ty}`;
  }

  function drawEdges(plan, active, unreachable) {
    const layer = svg('svg', { width: plan.width, height: plan.height, 'aria-hidden': 'true' });
    const defs = svg('defs', {});
    const prefix = 'fork-map-arrow-' + ++renderNumber;
    for (const [type, color] of Object.entries({ normal: '#687b68', active: '#ac442d', absent: '#8b8e80' })) {
      const marker = svg('marker', {
        id: prefix + '-' + type, viewBox: '0 0 8 8', refX: 7, refY: 4,
        markerWidth: 7, markerHeight: 7, orient: 'auto', markerUnits: 'userSpaceOnUse'
      });
      marker.append(svg('path', { d: 'M0 0 L8 4 L0 8 Z', fill: color }));
      defs.append(marker);
    }
    layer.append(defs);
    // Draw the selected routes last so they remain visible where routes cross.
    const edges = [...plan.edges].sort((a, b) => Number(a.from === active) - Number(b.from === active));
    for (const edge of edges) {
      const type = edge.from === active ? 'active' : unreachable.includes(edge.from) ? 'absent' : 'normal';
      const path = svg('path', {
        d: connection(edge), class: 'fork-map-edge edge-' + type,
        'marker-end': `url(#${prefix}-${type})`
      });
      const title = svg('title', {});
      title.textContent = `第 ${edge.from} 页 → 第 ${edge.to} 页 · ${edge.label}`;
      path.append(title);
      layer.append(path);
    }
    return layer;
  }

  function render(holder, pages, activeIndex, onSelect) {
    const priorViewport = holder.querySelector('.fork-map-viewport');
    const scrollLeft = priorViewport?.scrollLeft || 0;
    const hadNodeFocus = holder.contains(document.activeElement) && document.activeElement.matches('.fork-map-node');
    const report = globalThis.ForkRoutes.analyze(pages);
    const plan = layout(pages, report);
    const active = activeIndex + 1;
    const viewport = html('div', 'fork-map-viewport');
    viewport.setAttribute('role', 'region');
    viewport.setAttribute('aria-label', '翻页连线，从左向右阅读。选择页码可编辑该页。');
    const drawing = html('div', 'fork-map-drawing');
    drawing.style.width = plan.width + 'px';
    drawing.style.height = plan.height + 'px';
    drawing.append(drawEdges(plan, active, report.unreachable));
    const buttons = pages.map((page, index) => {
      const number = index + 1;
      const point = plan.points.get(number);
      const name = page.title || '未命名';
      const button = html('button', 'fork-map-node');
      button.type = 'button';
      button.style.left = point.x + 'px';
      button.style.top = point.y + 'px';
      const states = [];
      if (!page.choices.length) {
        button.classList.add('is-ending');
        states.push('结局');
      }
      if (report.unreachable.includes(number)) {
        button.classList.add('is-unreachable');
        states.push('从封面无法到达');
      }
      if (report.trapped.includes(number)) {
        button.classList.add('is-trapped');
        states.push('无法到达结局');
      }
      if (number === active) button.setAttribute('aria-current', 'page');
      const description = [`第 ${number} 页，${name}`, ...states,
        ...page.choices.map(({ label, to }) => `${label}，转第 ${to} 页`)].join('。');
      button.title = description;
      button.setAttribute('aria-label', description);
      button.append(html('span', 'fork-map-number', String(number).padStart(2, '0')),
        html('span', 'fork-map-name', name));
      button.addEventListener('click', () => onSelect(index));
      drawing.append(button);
      return button;
    });
    viewport.append(drawing);

    const legend = html('div', 'fork-map-legend');
    const keys = [['current', '当前页'], ['ending', '结局']];
    if (report.trapped.length) keys.push(['trapped', '无法到达结局']);
    if (report.unreachable.length) keys.push(['unreachable', '从封面不可达']);
    for (const [key, label] of keys) {
      const item = html('span', 'fork-map-key', label);
      const mark = html('i', 'key-' + key);
      mark.setAttribute('aria-hidden', 'true');
      item.prepend(mark);
      legend.append(item);
    }
    const detail = html('div', 'fork-map-detail');
    const page = pages[activeIndex];
    detail.append(html('strong', 'fork-map-detail-title', `第 ${active} 页 · ${page.title || '未命名'}`));
    for (const choice of page.choices) {
      const line = html('div', 'fork-map-choice');
      line.append(html('span', '', choice.label), html('span', 'fork-map-target', `→ P.${String(choice.to).padStart(2, '0')}`));
      detail.append(line);
    }
    if (!page.choices.length) detail.append(html('span', 'fork-map-final', '故事在这一页结束。'));
    const work = html('div', 'fork-map-work');
    work.append(viewport, detail);
    holder.classList.add('fork-route-map');
    holder.replaceChildren(work, legend);
    viewport.scrollLeft = scrollLeft;
    if (hadNodeFocus) buttons[activeIndex].focus({ preventScroll: true });
  }

  globalThis.ForkMap = { render };
})();
