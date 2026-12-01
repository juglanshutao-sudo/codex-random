(function () {
  'use strict';

  const svgNS = 'http://www.w3.org/2000/svg';
  const width = 420;
  const height = 218;
  const left = 30;
  const right = 401;
  const top = 17;
  const bottom = 185;
  const targetColor = '#ac452b';
  const actualColor = '#186461';

  function element(tag, attributes, parent) {
    const node = document.createElementNS(svgNS, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    parent.appendChild(node);
    return node;
  }

  const x = degrees => left + degrees * (right - left) / 360;
  const y = lift => bottom - lift * (bottom - top) / 20;
  const integerLift = value => Math.max(0, Math.min(20, Math.round(value)));

  function mount(container, { onSelect, onEdit, onBegin, onEnd }) {
    const svg = element('svg', {
      viewBox: `0 0 ${width} ${height}`, width, height,
      role: 'group', 'aria-label': '一圈的目标与实际升程',
      class: 'whale-lift-chart'
    }, container);
    svg.style.cssText = 'width:100%;height:auto;display:block;user-select:none';
    element('style', {}, svg).textContent = `
      .whale-lift-chart .lift-handle { cursor: ns-resize; touch-action: none; outline: none }
      .whale-lift-chart .lift-hit { touch-action: none }
      .whale-lift-chart .lift-handle:hover .lift-ring { opacity: .5 }
      .whale-lift-chart .lift-handle:focus-visible .lift-ring { opacity: 1; stroke-width: 2 }
    `;

    const grid = element('g', {
      'aria-hidden': 'true', 'pointer-events': 'none',
      fill: '#5b6763', 'font-size': 13, 'font-family': 'ui-monospace, monospace'
    }, svg);
    for (let value = 0; value <= 20; value += 5) {
      element('line', {
        x1: left, x2: right, y1: y(value), y2: y(value),
        stroke: value === 0 ? '#a4afa5' : '#d2d8cd',
        'stroke-dasharray': value % 10 === 0 ? 'none' : '2 4'
      }, grid);
      if (value % 10 === 0) {
        element('text', { x: left - 8, y: y(value) + 4, 'text-anchor': 'end' }, grid).textContent = value;
      }
    }
    for (let angle = 0; angle <= 360; angle += 45) {
      if (angle % 90 === 0) {
        element('line', {
          x1: x(angle), x2: x(angle), y1: top, y2: bottom,
          stroke: '#d2d8cd', 'stroke-dasharray': '2 4'
        }, grid);
        element('text', {
          x: x(angle), y: bottom + 23, 'text-anchor': 'middle'
        }, grid).textContent = angle + '°';
      }
      element('line', {
        x1: x(angle), x2: x(angle), y1: bottom, y2: bottom + 4, stroke: '#9eaca1'
      }, grid);
    }

    const ink = element('g', { 'aria-hidden': 'true', 'pointer-events': 'none' }, svg);
    const area = element('path', { fill: actualColor, 'fill-opacity': '.11' }, ink);
    const phaseMarker = element('g', {}, ink);
    element('line', {
      x1: 0, x2: 0, y1: top - 4, y2: bottom, stroke: actualColor, 'stroke-opacity': '.48'
    }, phaseMarker);
    element('path', { d: 'M-4 6 L4 6 L0 12 Z', fill: actualColor }, phaseMarker);
    const actualPath = element('path', {
      fill: 'none', stroke: actualColor, 'stroke-width': 3.6, 'stroke-linejoin': 'round'
    }, ink);
    // The wider solid stroke stays visible on both sides of coincident dashes.
    const targetPath = element('path', {
      fill: 'none', stroke: targetColor, 'stroke-width': 1.8, 'stroke-dasharray': '5 4',
      'stroke-linecap': 'round', 'stroke-linejoin': 'round'
    }, ink);
    const seam = element('circle', {
      cx: right, r: 3, fill: '#faf8ee', stroke: targetColor, 'stroke-width': 1.3, opacity: '.7'
    }, ink);

    let knots = [];
    let drag = null;
    let restoringFocus = false;
    const handles = [];

    function pointerY(event) {
      const matrix = svg.getScreenCTM();
      if (!matrix) return null;
      const point = svg.createSVGPoint();
      point.x = event.clientX;
      point.y = event.clientY;
      return point.matrixTransform(matrix.inverse()).y;
    }

    function selectPoint(index) {
      const handle = handles[index].group;
      if (document.activeElement === handle) onSelect(index);
      else handle.focus({ preventScroll: true }); // Focus also selects on Tab.
    }

    function move(event) {
      if (!drag || drag.pointerId !== event.pointerId) return;
      const position = pointerY(event);
      if (position === null) return;
      // Preserve the original grip offset when grabbing the larger touch target.
      const value = integerLift(drag.initialLift + (drag.initialY - position) * 20 / (bottom - top));
      if (value !== drag.lastValue) {
        drag.lastValue = value;
        onEdit(drag.index, value);
      }
    }

    function finish(event) {
      if (!drag || drag.pointerId !== event.pointerId) return;
      const handle = handles[drag.index].group;
      drag = null;
      if (handle.hasPointerCapture(event.pointerId)) handle.releasePointerCapture(event.pointerId);
      onEnd();
    }

    for (let index = 0; index < 8; index++) {
      const degrees = index * 45;
      const group = element('g', {
        class: 'lift-handle', role: 'slider', tabindex: index === 0 ? 0 : -1,
        'aria-label': degrees + '° 节点目标升程', 'aria-orientation': 'vertical',
        'aria-valuemin': 0, 'aria-valuemax': 20,
        'aria-description': '上下方向键调整升程，左右方向键选择节点。'
      }, svg);
      element('circle', {
        class: 'lift-hit', r: 5, fill: 'transparent', stroke: 'transparent',
        'stroke-width': 24, 'vector-effect': 'non-scaling-stroke'
      }, group);
      const ring = element('circle', {
        class: 'lift-ring', r: 9.3, fill: 'none', stroke: targetColor, opacity: 0,
        'stroke-width': 1, 'pointer-events': 'none'
      }, group);
      const dot = element('circle', {
        r: 4.4, stroke: targetColor, 'stroke-width': 2, 'pointer-events': 'none'
      }, group);
      handles.push({ group, dot, ring });

      group.addEventListener('focus', () => { if (!restoringFocus) onSelect(index); });
      group.addEventListener('pointerdown', event => {
        if (drag || event.button !== 0 || knots.length !== 8) return;
        const initialY = pointerY(event);
        if (initialY === null) return;
        event.preventDefault();
        selectPoint(index);
        group.setPointerCapture(event.pointerId);
        drag = { index, pointerId: event.pointerId, initialY, initialLift: knots[index], lastValue: knots[index] };
        onBegin();
      });
      group.addEventListener('pointermove', move);
      group.addEventListener('pointerup', event => { move(event); finish(event); });
      group.addEventListener('pointercancel', finish);
      group.addEventListener('lostpointercapture', finish);
      group.addEventListener('keydown', event => {
        if (drag || event.altKey || event.ctrlKey || event.metaKey || knots.length !== 8) return;
        if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
          event.preventDefault();
          selectPoint((index + (event.key === 'ArrowLeft' ? 7 : 1)) % 8);
          return;
        }
        let value = knots[index];
        switch (event.key) {
          case 'ArrowUp': value++; break;
          case 'ArrowDown': value--; break;
          case 'Home': value = 0; break;
          case 'End': value = 20; break;
          default: return;
        }
        event.preventDefault();
        onSelect(index);
        value = integerLift(value);
        if (value === knots[index]) return;
        onBegin();
        try { onEdit(index, value); } finally { onEnd(); }
      });
    }

    function update(values, solution, selectedIndex) {
      knots = values;
      const actual = [];
      const target = [];
      for (let angle = 0; angle <= 360; angle += 2) {
        const coordinate = (angle === 0 ? 'M' : 'L') + x(angle).toFixed(2) + ' ';
        actual.push(coordinate + y(WhaleMechanism.actual(solution, angle)).toFixed(2));
        target.push(coordinate + y(WhaleMechanism.desired(knots, angle)).toFixed(2));
      }
      const line = actual.join(' ');
      actualPath.setAttribute('d', line);
      area.setAttribute('d', line + ` L${right} ${bottom} L${left} ${bottom} Z`);
      targetPath.setAttribute('d', target.join(' '));
      seam.setAttribute('cy', y(knots[0]));
      handles.forEach(({ group, dot, ring }, index) => {
        const selected = index === selectedIndex;
        group.setAttribute('transform', `translate(${x(index * 45)} ${y(knots[index])})`);
        group.setAttribute('tabindex', selected ? 0 : -1);
        group.setAttribute('aria-valuenow', knots[index]);
        group.setAttribute('aria-valuetext', knots[index] + ' 毫米');
        dot.setAttribute('fill', selected ? targetColor : '#faf8ee');
        dot.setAttribute('r', selected ? 5 : 4.4);
        ring.setAttribute('opacity', selected ? '.65' : '0');
      });
      // Undo can restore a different selected node while focus is in the chart.
      // Keep keyboard editing on that node without seeking away from a saved angle.
      const selected = handles[selectedIndex].group;
      if (svg.contains(document.activeElement) && document.activeElement !== selected) {
        restoringFocus = true;
        try { selected.focus({ preventScroll: true }); } finally { restoringFocus = false; }
      }
    }

    function phase(degrees) {
      const angle = degrees === 360 ? 360 : ((degrees % 360) + 360) % 360;
      phaseMarker.setAttribute('transform', `translate(${x(angle)} 0)`);
    }
    phase(0);
    return { update, phase };
  }

  globalThis.WhaleChart = { mount };
})();
