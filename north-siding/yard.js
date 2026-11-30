(function () {
  'use strict';

  const names = ['A', 'B', 'C'];
  const capacities = [5, 3, 3];
  const metal = '#253831';
  const saffron = '#f6bd51';
  const offRail = '#bcc2a6';
  const surfaces = new WeakMap();
  let surfaceCount = 0;

  // Each car has its own silhouette, door or loading equipment, and paint scheme.
  const liveries = [
    { paint: '#cc8062', trim: '#f4b48a', type: '棚车' },
    { paint: '#70a99c', trim: '#b9d6bb', type: '罐车' },
    { paint: '#e8b757', trim: '#fbe29b', type: '敞车' },
    { paint: '#d8c9a4', trim: '#f3e6c6', type: '冷藏车' },
    { paint: '#99ac86', trim: '#d8d9ab', type: '漏斗车' },
    { paint: '#db9478', trim: '#f8c29b', type: '守车' },
    { paint: '#83b7ae', trim: '#c2daca', type: '棚车' },
    { paint: '#c1ad83', trim: '#ebdbb2', type: '集装箱车' }
  ];
  const numberFont = "font-family='Arial, Helvetica, sans-serif' font-weight='900' text-anchor='middle'";
  const monoFont = "font-family='ui-monospace, Consolas, monospace'";

  function wheels() {
    const wheel = x => `<circle cx="${x}" cy="36.5" r="5.5" fill="#162b29" stroke="#b2b6a0" stroke-width="1.3"/><circle cx="${x}" cy="36.5" r="2.2" fill="#69786b"/>`;
    return `<path d="M1 31h84v3H1z" fill="${metal}"/><path d="M7 31.5h72v3H7z" fill="#7b806b"/>
      <path d="M10 35h15l-2 3H12zm51 0h15l-2 3H63z" fill="#35463a"/>
      ${wheel(16)}${wheel(70)}<path d="M9 33h15m38 0h15" stroke="#a8a98e" stroke-width="1.4"/>`;
  }

  function carBody(id, paint, trim) {
    const edge = `fill="${paint}" stroke="${metal}" stroke-width="1.7" stroke-linejoin="round"`;
    const bracing = `fill="none" stroke="${metal}" stroke-width="1.35" opacity=".75"`;
    switch (id) {
      case 1:
        return `<path d="M5 8 9 5h69l3 4v22H5z" ${edge}/><path d="M4 8h78" stroke="${trim}" stroke-width="2"/>
          <path d="M9 11v17m6-17v17m6-17v17m5-17v17m34-17v17m6-17v17m6-17v17m5-17v17" ${bracing}/>
          <path d="M30 10h26v20H30z" fill="none" stroke="${metal}"/><path d="M8 29h18m33 0h18" stroke="${trim}"/>`;
      case 2:
        return `<path d="m15 24 3 7h50l4-7" ${edge}/><rect x="5" y="7" width="76" height="22" rx="11" ${edge}/>
          <path d="M43 3h9v4h-9z" ${edge}/><path d="M13 12q2-2 6-2h49" fill="none" stroke="${trim}" stroke-width="1.7"/>
          <path d="M23 8v20m40-20v20M68 6v24m4-24v24m-4-20h4m-4 5h4m-4 5h4m-4 5h4" ${bracing}/>`;
      case 3:
        return `<path d="m7 11 3-5 7 1 6-4 8 3 7-3 8 3 6-2 8 3 5-1 7 4v6H7z" fill="#495344" stroke="${metal}" stroke-width="1.3"/>
          <path d="M5 10h76l-3 20H8z" ${edge}/><path d="M5 11h76" stroke="${trim}" stroke-width="2"/>
          <path d="m12 13 2 14h12l-1-14m36 0-1 14h12l2-14" ${bracing}/><path d="M8 29h70" stroke="${trim}"/>`;
      case 4:
        return `<path d="M5 9q4-5 10-5h57q7 0 9 5v22H5z" ${edge}/><path d="M5 9h76" stroke="${metal}" stroke-width="2"/>
          <path d="M8 12h17m-17 4h17m-17 4h17m-17 4h17m-17 4h17m36-16h16m-16 4h16m-16 4h16m-16 4h16m-16 4h16" stroke="#aa9f80" fill="none"/>
          <path d="M28 11h29v19H28z" ${bracing}/><path d="M7 6h71" stroke="${trim}" stroke-width="1.5"/>`;
      case 5:
        return `<path d="M4 7h78l-6 15-9 8H19l-9-8z" ${edge}/><path d="M5 8h76" stroke="${trim}" stroke-width="2.6"/>
          <path d="m11 11 7 12 8-12m34 0 7 12 8-12M18 25v6m48-6v6" ${bracing}/>
          <path d="M23 27h9l-3 5h-4zm30 0h9l-3 5h-4z" fill="${metal}"/>`;
      case 6:
        return `<path d="M3 30v-9h4m72 0h4v9M4 24h4m70 0h4" ${bracing}/>
          <path d="M10 11h68v20H10z" ${edge}/><path d="M5 10h76v3H5z" fill="${metal}"/>
          <path d="M28 10V4h25v6" ${edge}/><path d="M25 4h31" stroke="${trim}" stroke-width="2"/>
          <path d="M31 5h7v4h-7zm10 0h8v4h-8zM14 16h12v8H14zm49 0h11v8H63z" fill="${metal}"/>
          <path d="M13 27h14m35 0h12" stroke="${trim}"/>`;
      case 7:
        return `<path d="m5 10 4-5h68l4 5v21H5z" ${edge}/><path d="M5 10h76" stroke="${trim}" stroke-width="2"/>
          <path d="M9 13h17v15H9zm51 0h17v15H60zM9 13l17 15m34 0 17-15" ${bracing}/>
          <path d="M30 12h26v18H30z" fill="none" stroke="${metal}"/><path d="M8 30h70" stroke="${trim}"/>`;
      case 8:
        return `<path d="M5 7h76v23H5z" ${edge}/><path d="M7 8h72m-72 20h72" stroke="${trim}" stroke-width="1.5"/>
          <path d="M10 10v15m4-15v15m4-15v15m4-15v15m4-15v15m34-15v15m4-15v15m4-15v15m4-15v15m4-15v15" ${bracing}/>
          <path d="M3 29h80v3H3z" fill="#ad7955" stroke="${metal}" stroke-width="1.2"/>`;
    }
  }

  function artwork(id) {
    const { paint, trim } = liveries[id - 1];
    const badgeY = id === 3 || id === 6 ? 10.5 : 7.5;
    const badgeHeight = id === 3 || id === 6 ? 19 : 22;
    return `${wheels()}${carBody(id, paint, trim)}
      <rect x="32.5" y="${badgeY}" width="21" height="${badgeHeight}" rx="1.2" fill="${trim}"/>
      <text x="43" y="${badgeY + badgeHeight - 2}" font-size="${badgeHeight}" fill="#22342e" ${numberFont}>${id}</text>`;
  }

  function wagon(id) {
    if (!Number.isInteger(id) || !liveries[id - 1]) return '';
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 86 44" role="img" aria-label="${id} 号${liveries[id - 1].type}">${artwork(id)}</svg>`;
  }

  function locomotive(x, railY, scale) {
    return `<g transform="translate(${x} ${railY - 63 * scale - 3}) scale(${scale})" aria-hidden="true"><g data-yard-motion="engine">
      <path d="M3 50h130v7H3z" fill="#344338" stroke="#151f1c" stroke-width="2"/>
      <path d="M6 54h13l3 5h80l4-5h24" fill="none" stroke="#8a8c73" stroke-width="2"/>
      ${[26, 55, 94, 117].map(cx => `<circle cx="${cx}" cy="56" r="7" fill="#1b2924" stroke="#a5ab8f" stroke-width="1.7"/><circle cx="${cx}" cy="56" r="3" fill="#697569"/>`).join('')}
      <path d="M19 47h25v7H19zm68 0h34v7H87z" fill="#596251" stroke="#1b2924" stroke-width="1.5"/>
      <path d="M4 47h127v5H4z" fill="#ecb74f" stroke="#26332b" stroke-width="1.7"/>
      <path d="M5 47v-9h7m110 9V33h8v15m-9-8h9" fill="none" stroke="#dcc693" stroke-width="2"/>
      <path d="M12 26h16v21H12z" fill="#ce983c" stroke="#25372e" stroke-width="2"/>
      <path d="M24 9h41v38H24z" fill="#e5ad43" stroke="#26352c" stroke-width="2"/>
      <path d="M21 7h45l3 4H19z" fill="#566150" stroke="#d0c09b" stroke-width="1.4"/>
      <path d="M29 14h12v13H29zm17 0h13v13H46z" fill="#28443e" stroke="#ffe3a0" stroke-width="1.6"/>
      <path d="m30 23 7-8m11 8 7-8" stroke="#6c9683" stroke-width="1.5"/>
      <path d="M28 31h31v13H28z" fill="none" stroke="#ad7f31"/><path d="M30 34h5" stroke="#fff0b2" stroke-width="1.4"/>
      <path d="M72 25V13h6v12m18 0v-5h8v5" fill="#3e4a3c" stroke="#c9bf92" stroke-width="1.2"/>
      <path d="M70 13h10v3H70z" fill="#6f7057"/><path d="M64 25q1-2 5-2h43l6 4v19H64z" fill="#eab348" stroke="#2d392e" stroke-width="2"/>
      <path d="M66 27h47" fill="none" stroke="#ffe0a0" stroke-width="2"/>
      <path d="M68 31h25v12H68z" fill="none" stroke="#ac812f"/><text x="80" y="40" font-size="8" font-weight="bold" text-anchor="middle" ${monoFont} fill="#344036">NS·04</text>
      <path d="M99 30h12m-12 3h12m-12 3h12m-12 3h12m-12 3h12" stroke="#655a35" stroke-width="1.7"/>
      <rect x="114" y="27" width="4" height="4" rx=".8" fill="#ffe5a3"/>
      <path d="M6 51h12m103 0h10" stroke="#d9b26b" stroke-width="2"/><path d="M2 54h7m120 0h7" stroke="#a9aa8a" stroke-width="2.6"/>
    </g></g>`;
  }

  function rails(d, active) {
    const rail = active ? saffron : offRail;
    const sleepers = active ? '#97834f' : '#73816c';
    return `<g fill="none" stroke-linejoin="round" aria-hidden="true">
      <path d="${d}" stroke="#112925" stroke-width="15"/>
      <path d="${d}" stroke="${sleepers}" stroke-width="14" stroke-dasharray="2.8 8.2"/>
      <path d="${d}" stroke="${rail}" stroke-width="6.8"/>
      <path d="${d}" stroke="#233a35" stroke-width="3.8"/>
      <path d="${d}" stroke="${sleepers}" stroke-width="3.8" stroke-dasharray="2.8 8.2"/>
    </g>`;
  }

  function stop(x, y, active, direction = 1) {
    return `<g transform="translate(${x} ${y}) scale(${direction} 1)" aria-hidden="true">
      <path d="m-10 5 9-12h3V5m-11-1h13" fill="none" stroke="${active ? '#bea05c' : '#98a188'}" stroke-width="2.5"/>
      <path d="M-2-10h6v14h-6z" fill="#283c34" stroke="${active ? saffron : offRail}" stroke-width="1.5"/>
      <path d="m-1-5 4-4m-4 10 4-4" stroke="${active ? saffron : offRail}" stroke-width="1.6"/>
    </g>`;
  }

  function signalLabel(x, y, idx, count, active) {
    const ink = active ? saffron : '#e2e1c5';
    return `<g transform="translate(${x} ${y})">
      <rect class="yard-focus-ring" x="-4" y="-4" width="70" height="32" rx="4" fill="none" stroke="transparent" stroke-width="2"/>
      <rect class="yard-track-label" width="61" height="24" rx="2" fill="${active ? '#4a4931' : '#233a33'}" stroke="${active ? '#b2934d' : '#607565'}"/>
      <circle cx="8" cy="12" r="2.8" fill="${active ? saffron : '#7f9382'}"/>
      <text x="15" y="17.5" font-size="16" font-weight="bold" ${monoFont} fill="${ink}">${names[idx]}</text>
      <text x="32" y="16" font-size="11" ${monoFont} fill="${ink}">${count}/${capacities[idx]}</text>
    </g>`;
  }

  function headLabel(x, y, n) {
    return `<g transform="translate(${x} ${y})" aria-hidden="true">
      <path d="M0 7v-9h9" stroke="#8e9e87" fill="none" stroke-width="1.2"/>
      <text x="10" y="9" font-size="13" font-family="system-ui, sans-serif" fill="#d4dac1">牵出线</text>
      <text x="56" y="9" font-size="12" ${monoFont} fill="#c0c7aa">${n}/3</text>
    </g>`;
  }

  function drawingPaper(w, h, key) {
    const marks = [[13, 13], [w - 13, 13], [13, h - 13], [w - 13, h - 13]];
    return `<defs>
      <linearGradient id="${key}-bg" x1="0" y1="0" x2="1" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#18332e"/><stop offset=".5" stop-color="#1c3932"/><stop offset="1" stop-color="#18322d"/></linearGradient>
      <pattern id="${key}-grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 .5H.5V32" fill="none" stroke="#91aa8d" stroke-opacity=".095"/><circle cx=".7" cy=".7" r=".8" fill="#b4bda0" opacity=".18"/></pattern>
    </defs>
    <rect width="${w}" height="${h}" fill="url(#${key}-bg)"/><rect width="${w}" height="${h}" fill="url(#${key}-grid)"/>
    <g stroke="#a1af92" opacity=".42">${marks.map(([x, y]) => `<path d="M${x-4} ${y}h8m-4-4v8"/>`).join('')}</g>`;
  }

  function carOnRail(id, x, y, scale) {
    return `<g transform="translate(${x} ${y - 42 * scale - 3}) scale(${scale})" aria-hidden="true"><g data-yard-motion="car-${id}">${artwork(id)}</g></g>`;
  }

  function desktop() {
    return {
      width: 900, height: 320, railY: [82, 167, 252], end: [811, 773, 773],
      switchX: 361, headY: 167, headPath: 'M20 167H361',
      paths: ['M361 167C379 167 392 147 404 127L418 104Q432 82 451 82H811',
        'M361 167H773', 'M361 167C379 167 392 187 404 207L418 230Q432 252 451 252H773'],
      trackScale: .85, headScale: .77, engineScale: .96,
      labelX: 824, hitLeft: 443, headLabel: [68, 77], headStop: 20
    };
  }

  function mobile() {
    return {
      width: 420, height: 315, railY: [143, 214, 284], end: [331, 325, 325],
      switchX: 28, headY: 70, headPath: 'M389 70H78Q28 70 28 110',
      paths: ['M28 110Q28 143 64 143H331',
        'M28 110V178Q28 214 64 214H325', 'M28 110V248Q28 284 64 284H325'],
      trackScale: .64, headScale: .68, engineScale: .9,
      labelX: 344, hitLeft: 45, headLabel: [35, 28], headStop: 389
    };
  }

  function diagram(state, selected, narrow, key, disabled) {
    const g = narrow ? mobile() : desktop();
    const {width, height, headY, railY, paths, headScale, engineScale} = g;
    const order = [0, 1, 2].filter(idx => idx !== selected).concat(selected);
    const trunk = rails(g.headPath, true) + stop(g.headStop, headY, true, narrow ? 1 : -1);
    const tracks = order.map(idx => rails(paths[idx], idx === selected)).join('');
    const locoX = narrow ? 246 : Math.min(76, g.switchX - 7 - state.head.length * 86 * headScale - 136 * engineScale);
    const carsOnHead = state.head.map((id, i) => {
      const x = narrow ? locoX - (i + 1) * 86 * headScale : locoX + 136 * engineScale + i * 86 * headScale;
      return carOnRail(id, x, headY, headScale);
    }).join('');
    const switchMark = narrow ? '' : `<g aria-hidden="true" stroke="#9aaa8d" fill="none">
      <path d="M357 180l-14 22h-36" stroke-width="1" opacity=".65"/>
      <circle cx="359" cy="176" r="2.5" fill="#bdbb89" stroke="none"/>
      <text x="300" y="206" font-size="11" font-family="system-ui, sans-serif" text-anchor="end" stroke="none" fill="#b6c2a5">道岔</text></g>`;
    const selectable = names.map((_, idx) => {
      const ids = state.tracks[idx];
      const end = g.end[idx];
      const y = railY[idx];
      const active = idx === selected;
      const start = end - 7 - ids.length * 86 * g.trackScale;
      const cars = ids.map((id, i) => carOnRail(id, start + i * 86 * g.trackScale, y, g.trackScale)).join('');
      const free = capacities[idx] - ids.length;
      const step = 86 * g.trackScale;
      const spareBerths = Array.from({length: free}, (_, i) =>
        `<path d="M${start - (i + 1) * step + 5} ${y + 13}v4h${step - 10}v-4"/>`).join('');
      const accessible = ids.length ? `从道岔起 ${ids.join('、')} 号车` : '空线';
      return `<g class="yard-track" data-yard-track="${idx}" role="button" tabindex="${disabled ? -1 : 0}" focusable="true" aria-disabled="${disabled}" aria-pressed="${active}" aria-label="${names[idx]} 道，${ids.length} 节，容量 ${capacities[idx]} 节，${accessible}">
        <path d="${paths[idx]}" stroke="transparent" stroke-width="22" fill="none"/>
        <rect x="${g.hitLeft}" y="${y - (narrow ? 41 : 54)}" width="${width - g.hitLeft - 9}" height="${narrow ? 62 : 76}" fill="transparent"/>
        <g fill="none" stroke="${active ? '#9d8d5d' : '#738570'}" opacity=".72" aria-hidden="true">${spareBerths}</g>
        ${cars}${stop(end, y, active)}${signalLabel(g.labelX, y - 22, idx, ids.length, active)}
      </g>`;
    }).join('');
    return `<svg class="yard-map-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="100%" style="display:block;max-width:100%;height:auto" role="group" aria-label="站场图，牵出线有 ${state.head.length} 节货车${state.head.length ? '，从机车起 ' + state.head.join('、') + ' 号车' : ''}">
      <style>.yard-map-svg *{transition:none!important}.yard-map-svg .yard-track:focus-visible{outline:none}.yard-track{cursor:pointer;outline:none}.yard-track[aria-disabled="true"]{cursor:default}.yard-track[aria-disabled="false"]:hover .yard-track-label{stroke:#eee4b9}.yard-track:focus-visible .yard-focus-ring{stroke:#ffeed1}</style>
      ${drawingPaper(width, height, key)}${tracks}${trunk}${headLabel(...g.headLabel, state.head.length)}${switchMark}
      ${locomotive(locoX, headY, engineScale)}${carsOnHead}${selectable}
    </svg>`;
  }

  function paint(view) {
    const {container, state, selected, narrow, key} = view;
    const focused = document.activeElement;
    const previousTrack = container.contains(focused) ? focused.getAttribute('data-yard-track') : null;
    const animate = view.lastHeadLength !== undefined && view.lastHeadLength !== state.head.length &&
      view.lastNarrow === narrow && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const before = new Map();
    if (animate) {
      for (const part of container.querySelectorAll('[data-yard-motion]')) {
        before.set(part.dataset.yardMotion, part.getBoundingClientRect());
      }
    }
    const disabled = view.disabled || container.getAttribute('aria-disabled') === 'true';
    container.innerHTML = diagram(state, selected, narrow, key, disabled);
    view.lastHeadLength = state.head.length;
    view.lastNarrow = narrow;
    if (before.size) {
      for (const part of container.querySelectorAll('[data-yard-motion]')) {
        const oldBox = before.get(part.dataset.yardMotion);
        const box = part.getBoundingClientRect();
        const transform = part.getScreenCTM();
        if (!oldBox || !transform || !transform.a || !transform.d || !part.animate) continue;
        const dx = (oldBox.x - box.x) / transform.a;
        const dy = (oldBox.y - box.y) / transform.d;
        if (Math.abs(dx) + Math.abs(dy) > 1) {
          part.animate([{transform: `translate(${dx}px, ${dy}px)`}, {transform: 'translate(0,0)'}],
            {duration: 360, easing: 'cubic-bezier(.2,.72,.24,1)'});
        }
      }
    }
    if (previousTrack !== null && !disabled) {
      container.querySelector(`[data-yard-track="${previousTrack}"]`)?.focus({preventScroll: true});
    }
  }

  function handleInput(view, event) {
    const target = event.target.closest('[data-yard-track]');
    if (!target || view.disabled || view.container.getAttribute('aria-disabled') === 'true') return;
    const idx = Number(target.dataset.yardTrack);
    let next = idx;
    if (event.type === 'keydown') {
      if (event.key === 'ArrowDown' || event.key === 'ArrowRight') next = (idx + 1) % 3;
      else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') next = (idx + 2) % 3;
      else if (event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      event.stopPropagation();
      if (event.repeat) return;
    }
    view.onSelect(next);
    if (event.type === 'keydown' && next !== idx) {
      view.container.querySelector(`[data-yard-track="${next}"]`)?.focus({preventScroll: true});
    }
  }

  function render(container, state, selectedTrack, onSelect, disabled = false) {
    let view = surfaces.get(container);
    if (!view) {
      view = {container, key: 'ns-diagram-' + ++surfaceCount};
      surfaces.set(container, view);
      container.addEventListener('click', event => handleInput(view, event));
      container.addEventListener('keydown', event => handleInput(view, event));
      if (typeof ResizeObserver !== 'undefined') {
        const observer = new ResizeObserver(([entry]) => {
          const narrow = entry.contentRect.width < 620;
          if (view.narrow !== narrow) {
            view.narrow = narrow;
            paint(view);
          }
        });
        observer.observe(container);
      }
    }
    Object.assign(view, {state, selected: selectedTrack, onSelect, disabled, narrow: container.clientWidth < 620});
    paint(view);
  }

  window.YardDrawing = {render, wagon};
}());
