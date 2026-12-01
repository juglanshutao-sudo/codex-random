const Instrument = (() => {
  const namespace = 'http://www.w3.org/2000/svg';
  const instances = new WeakMap();
  let sequence = 0;
  const center = {x: 400, y: 99};
  const arm = 238;
  const panDrop = 128;
  const degree = Math.PI / 180;

  function part(parent, type, attrs = {}, content) {
    const el = document.createElementNS(namespace, type);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    if (content !== undefined) el.textContent = content;
    parent.append(el);
    return el;
  }

  function line(parent, d, stroke, width = 1, opacity = 1) {
    return part(parent, 'path', {d, fill: 'none', stroke, 'stroke-width': width,
      'stroke-linecap': 'round', 'stroke-linejoin': 'round', opacity});
  }

  function paints(svg, id) {
    const defs = part(svg, 'defs');
    part(defs, 'style', {}, '@media (max-width: 700px) { .assay-coin-id { font-size: 18px } }');
    function linear(name, stops, horizontal = false) {
      const attrs = horizontal ? {x2: '100%', y2: '0%'} : {x2: '0%', y2: '100%'};
      const el = part(defs, 'linearGradient', {id: id + name, x1: 0, y1: 0, ...attrs});
      for (const [offset, color] of stops) part(el, 'stop', {offset, 'stop-color': color});
    }
    linear('beam', [[0, '#fff1b7'], [.17, '#e4c587'], [.37, '#c3a069'],
      [.64, '#a48350'], [.82, '#ba975e'], [1, '#6f593d']]);
    linear('column', [[0, '#655941'], [.15, '#947e56'], [.3, '#d0b57f'],
      [.44, '#f3daa6'], [.55, '#d0b382'], [.72, '#a98e60'], [.90, '#79684b'], [1, '#a68f61']], true);
    linear('foot', [[0, '#907f5b'], [.12, '#b5a078'], [.19, '#5e5847'], [.48, '#44473c'],
      [.77, '#414338'], [.86, '#726448'], [1, '#292e29']]);
    linear('bowl', [[0, '#f1d69b'], [.17, '#cfaf75'], [.35, '#9b8157'],
      [.66, '#b29b6d'], [.82, '#d0b582'], [1, '#856f49']]);
    linear('well', [[0, '#675c48'], [.4, '#907c55'], [.8, '#b19b70'], [1, '#d1b988']]);
    linear('dial', [[0, '#efe6c9'], [.65, '#d5cfac'], [1, '#b8b494']]);
    linear('silver', [[0, '#f7f0da'], [.28, '#dddcc6'], [.58, '#b4bdab'], [1, '#a5aa96']]);
    linear('edge', [[0, '#d8d8c0'], [.28, '#a0a395'], [.78, '#798a80'], [1, '#9a9986']]);
    const shadow = part(defs, 'radialGradient', {id: id + 'shadow'});
    part(shadow, 'stop', {offset: 0, 'stop-color': '#081b1a', 'stop-opacity': .65});
    part(shadow, 'stop', {offset: 1, 'stop-color': '#081b1a', 'stop-opacity': 0});
    const grain = part(defs, 'pattern', {id: id + 'grain', patternUnits: 'userSpaceOnUse',
      width: 37, height: 29});
    for (let i = 1; i < 40; i++) {
      part(grain, 'circle', {cx: (i * 53 % 127) / 127 * 37, cy: ((i * i * 17 + i * 29) % 113) / 113 * 29,
        r: i % 3 ? .43 : .7, fill: i % 2 ? '#282a23' : '#fff6d7', opacity: i % 2 ? .2 : .27});
    }
    return name => 'url(#' + id + name + ')';
  }

  function pedestal(svg, p) {
    part(svg, 'ellipse', {cx: 400, cy: 326, rx: 205, ry: 15, fill: p('shadow')});
    const base = part(svg, 'g', {transform: 'translate(400 0)'});
    // The ebonised oval foot is built in section, with a brass inlay around its skirt.
    const foot = 'M-105 307C-104 300-74 294-42 291L42 291C74 294 104 300 105 307L105 315C99 328-91 329-105 315Z';
    part(base, 'path', {d: foot, fill: p('foot'), stroke: '#252f28', 'stroke-width': 1.5});
    part(base, 'path', {d: foot, fill: p('grain')});
    line(base, 'M-102 310C-77 324 77 324 102 310', '#c1a671', 1.4);
    line(base, 'M-103 316C-82 329 80 329 103 316', '#74634b', 1.8);
    part(base, 'ellipse', {cx: 0, cy: 305, rx: 99, ry: 12.5, fill: '#786f53', stroke: '#b49f73', 'stroke-width': 1});
    part(base, 'ellipse', {cx: 0, cy: 305, rx: 94, ry: 10.1, fill: '#77725a'});
    for (const x of [-79, 79]) {
      part(base, 'ellipse', {cx: x, cy: 305.5, rx: 3.8, ry: 1.6, fill: '#dec494', stroke: '#655c44', 'stroke-width': .7});
      line(base, 'M' + (x-1.8) + ' 306l3.4-1', '#675c45', .65);
    }
    const turning = 'M-50 304L-49 298Q-47 294-36 291Q-20 287-17 275L-15 264L-19 259L-19 253L-14 249L-12 163L-16 159L-16 153L-12 148L-13 137L-20 131L-20 125L-14 120L-13 107Q-11 93 0 89Q11 93 13 107L14 120L20 125L20 131L13 137L12 148L16 153L16 159L12 163L14 249L19 253L19 259L15 264L17 275Q20 287 36 291Q47 294 49 298L50 304Q3 317-50 304Z';
    part(base, 'path', {d: turning, fill: p('column'), stroke: '#766448', 'stroke-width': 1.2});
    part(base, 'path', {d: turning, fill: p('grain')});
    for (const [y, rx, depth] of [[125,19,3],[131,18,3],[154,15,2],[160,14,2],[253,18,2.5],
      [259,18,2.5],[274,17,2.5],[295,42,5],[299,47,6],[304,49,6]]) {
      line(base, `M${-rx} ${y}Q0 ${y+depth*2} ${rx} ${y}`, '#776649', 1.25);
      line(base, `M${-rx+1} ${y-1.5}Q0 ${y+depth*2-1.5} ${rx-1} ${y-1.5}`, '#eed6a1', .95, .9);
    }
    for (const x of [-7, -3, 4, 8]) {
      line(base, `M${x} 166l${x*.15} 78`, x < 0 ? '#fff0bf' : '#88744e', .8, .55);
    }
  }

  function dial(svg, p) {
    const mount = part(svg, 'g', {transform: `translate(${center.x} ${center.y})`});
    part(mount, 'path', {d: 'M-13-2L-42-60L-37-63L-5-14H5L37-63L42-60L13-2Z',
      fill: p('beam'), stroke: '#867553', 'stroke-width': .9});
    const rim = 'M-49-58A76 76 0 0 1 49-58L39-45A60 60 0 0 0-39-45Z';
    part(mount, 'path', {d: rim, fill: p('beam'), stroke: '#e5cc99', 'stroke-width': 1.1});
    part(mount, 'path', {d: 'M-46-58A74 74 0 0 1 46-58L38-48A61 61 0 0 0-38-48Z',
      fill: p('dial'), stroke: '#827958', 'stroke-width': .8});
    for (let i = -5; i <= 5; i++) {
      const a = i * 7 * degree;
      const r = i === 0 || Math.abs(i) === 5 ? 70.5 : i % 2 ? 66.5 : 68;
      line(mount, `M${Math.sin(a)*61.5} ${-Math.cos(a)*61.5}L${Math.sin(a)*r} ${-Math.cos(a)*r}`,
        i === 0 ? '#924b3d' : '#585b4b', i === 0 ? 1.55 : 1.05);
    }
    return mount;
  }

  function castBeam(mount, p) {
    const beam = part(mount, 'g', {'data-beam': ''});
    // Both triangular openings are cut out of the cast beam's single profile.
    const profile = 'M-239-6C-184-5-119-13-52-22C-28-26-20-22-9-19Q0-23 9-19C20-22 28-26 52-22C119-13 184-5 239-6L239 4C193 10 114 12 53 10C29 9 18 18 8 19Q0 24-8 19C-18 18-29 9-53 10C-114 12-193 10-239 4Z M-205-1Q-133-5-55-16Q-78-8-88 2Q-143 6-205 3Z M205-1Q133-5 55-16Q78-8 88 2Q143 6 205 3Z';
    part(beam, 'path', {d: profile, 'fill-rule': 'evenodd', fill: p('beam'), stroke: '#806d49', 'stroke-width': 1.4});
    part(beam, 'path', {d: profile, 'fill-rule': 'evenodd', fill: p('grain')});
    for (const mirror of [-1, 1]) {
      const armFace = part(beam, 'g', {transform: 'scale(' + mirror + ' 1)'});
      line(armFace, 'M14-18C42-29 89-15 143-10Q197-5 234-5.4', '#f8dfa7', 1.4);
      line(armFace, 'M205 3Q144 6 89 2Q79-7 57-15', '#e4c78b', 1.1);
      line(armFace, 'M25 9Q41 3 63 4', '#90794f', 1);
      part(armFace, 'path', {d: 'M226-6Q231-10 235-10L241-10L245-6V1L240 7L233 4Z',
        fill: p('column'), stroke: '#937b52', 'stroke-width': 1});
      part(armFace, 'circle', {cx: arm, cy: 0, r: 3.7, fill: '#685d43', stroke: '#f1d79f', 'stroke-width': 1.2});
      part(armFace, 'circle', {cx: arm, cy: 0, r: 1.3, fill: '#263a32'});
    }
    // Pointer and beam share the same knife-edge pivot.
    part(beam, 'path', {d: 'M-3.6-1L-1.7-53L0-71L1.7-53L3.6-1Z', fill: '#62433b', stroke: '#af7957', 'stroke-width': .7});
    line(beam, 'M0-68L.2-15', '#eed8b0', .85);
    part(beam, 'circle', {r: 13.7, fill: p('column'), stroke: '#726044', 'stroke-width': 1.2});
    part(beam, 'circle', {r: 9.7, fill: p('beam'), stroke: '#ebd7a4', 'stroke-width': 1.1});
    part(beam, 'circle', {r: 4.8, fill: '#806d4c', stroke: '#d5ba86', 'stroke-width': 1});
    line(beam, 'M-2.2 1.6l4.5-3.2', '#4a4b3d', 1.35);
    return beam;
  }

  function coin(parent, p, value, x, y) {
    const piece = part(parent, 'g', {transform: `translate(${x} ${y})`, 'data-coin': value});
    const number = String(value + 1).padStart(2, '0');
    // An angled minted face and a milled lower edge stay visible in a stack.
    part(piece, 'ellipse', {cx: 0, cy: 2.8, rx: 16.4, ry: 12, fill: p('edge'),
      stroke: '#596d62', 'stroke-width': 1.1});
    for (const dx of [-12,-8,-4,0,4,8,12]) {
      const yy = Math.sqrt(1 - (dx / 16.4) ** 2) * 12;
      line(piece, `M${dx} ${yy-.3}v2`, '#6d796c', .65);
    }
    part(piece, 'ellipse', {rx: 16.5, ry: 12.1, fill: p('silver'), stroke: '#e1e3ca', 'stroke-width': .95});
    part(piece, 'ellipse', {rx: 14.2, ry: 10.25, fill: 'none', stroke: '#849385', 'stroke-width': .85});
    part(piece, 'text', {class: 'assay-coin-id', x: 0, y: 0, dy: '.34em', fill: '#384a42', 'font-family': 'ui-monospace, Consolas, monospace',
      'font-weight': 650, 'font-size': 14, 'text-anchor': 'middle', 'letter-spacing': -.5}, number);
  }

  function weighingPan(svg, p, name, coins) {
    const group = part(svg, 'g', {'data-pan': name});
    part(group, 'ellipse', {cx: 0, cy: 5.5, rx: 3.7, ry: 5.7,
      fill: 'none', stroke: '#d8c79e', 'stroke-width': 1.5});
    const slings = part(group, 'g', {});
    line(slings, 'M0 9Q-40 67-91 127', '#c7bd9e', 1.8);
    line(slings, 'M0 9Q42 67 91 127', '#dccea6', 1.65);
    line(slings, 'M0 9Q6 72 12 118', '#b6ad91', 1.05, .85);
    const pan = part(group, 'g', {transform: 'translate(0 ' + panDrop + ')'});
    const skin = 'M-95 0Q-90 18-48 32Q-24 40 0 39Q24 40 48 32Q90 18 95 0Q48 10 0 10Q-48 10-95 0Z';
    part(pan, 'path', {d: skin, fill: p('bowl'), stroke: '#756445', 'stroke-width': 1.05});
    part(pan, 'path', {d: skin, fill: p('grain')});
    line(pan, 'M-82 11Q-1 46 83 11', '#e1c58d', 1.35, .62);
    line(pan, 'M-53 27Q0 46 53 27', '#90784e', 1, .7);
    part(pan, 'ellipse', {rx: 95, ry: 10.8, fill: p('well'), stroke: '#ead19b', 'stroke-width': 2});
    part(pan, 'ellipse', {rx: 89, ry: 7.5, fill: 'none', stroke: '#675d46', 'stroke-width': .8, opacity: .8});
    const rows = Math.ceil(coins.length / 4);
    // Rear rows rise above the front row, keeping every seal visible.
    for (let row = rows - 1; row >= 0; row--) {
      const values = coins.slice(row * 4, row * 4 + 4);
      values.forEach((value, index) => {
        const x = (index - (values.length - 1) / 2) * 35;
        const y = -6 - 22 * row + 2 * (1 - (x / 60) ** 2);
        coin(pan, p, value, x, y);
      });
    }
    line(pan, 'M-94 1Q0 22 94 1', '#f6dda3', 1.55);
    for (const x of [-91, 91]) {
      part(pan, 'ellipse', {cx: x, cy: -.5, rx: 2.3, ry: 2.1, fill: '#897654', stroke: '#d6c295', 'stroke-width': .9});
    }
    return group;
  }

  function render(svg, {left, right, result = null}) {
    const previous = instances.get(svg);
    if (previous?.frame) window.cancelAnimationFrame(previous.frame);
    const state = {id: previous?.id || 'assay-i' + (++sequence) + '-', angle: previous?.angle || 0, frame: null};
    instances.set(svg, state);
    svg.replaceChildren();
    svg.setAttribute('viewBox', '0 0 800 350');
    svg.setAttribute('role', 'img');
    const verdict = result === null ? '待称量' : result === 0 ? '两盘平衡' : result > 0 ? '左盘较重' : '右盘较重';
    const ids = arr => arr.length ? arr.map(i => String(i + 1).padStart(2, '0')).join('、') : '空盘';
    svg.setAttribute('aria-label', `等臂天平，${verdict}。左盘：${ids(left)}。右盘：${ids(right)}。`);
    const p = paints(svg, state.id);
    pedestal(svg, p);
    const mount = dial(svg, p);
    const beam = castBeam(mount, p);
    const leftPan = weighingPan(svg, p, 'left', left);
    const rightPan = weighingPan(svg, p, 'right', right);

    function position(angle) {
      state.angle = angle;
      beam.setAttribute('transform', 'rotate(' + angle + ')');
      const dx = arm * Math.cos(angle * degree);
      const dy = arm * Math.sin(angle * degree);
      leftPan.setAttribute('transform', `translate(${center.x - dx} ${center.y - dy})`);
      rightPan.setAttribute('transform', `translate(${center.x + dx} ${center.y + dy})`);
    }

    const target = -(result || 0) * 8.25;
    if (!previous || state.angle === target || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      position(target);
      return;
    }
    const from = state.angle;
    const start = performance.now();
    position(from);
    function settle(now) {
      const t = Math.min(1, (now - start) / 520);
      const eased = 1 - (1 - t) ** 3 * Math.cos(t * 4.9);
      position(from + (target - from) * eased);
      if (t < 1) state.frame = window.requestAnimationFrame(settle);
      else state.frame = null;
    }
    state.frame = window.requestAnimationFrame(settle);
  }

  return {render};
})();
