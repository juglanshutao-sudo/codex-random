(() => {
  'use strict';
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => [...document.querySelectorAll(selector)];
  const model = globalThis.SA_Model;
  const pair = (n) => String(n).padStart(2, '0');
  const plates = {
    moth: {
      id: 'moth',
      name: '月神蛾',
      latin: 'Actias luna',
      number: '01',
      bg: '#193e3b',
      ink: '#f3e5b0',
      accent: '#c98c61',
      draw: SA_moth,
    },
    jelly: {
      id: 'jelly',
      name: '海月水母',
      latin: 'Aurelia aurita',
      number: '02',
      bg: '#283d4e',
      ink: '#f8d7bd',
      accent: '#92bfc5',
      draw: SA_jelly,
    },
    hare: {
      id: 'hare',
      name: '奔跑的野兔',
      latin: 'Lepus europaeus',
      number: '03',
      bg: '#4a302a',
      ink: '#ead5aa',
      accent: '#d59c58',
      draw: SA_hare,
    },
  };
  const rules = {
    1: '每一格前进一个姿态，十二格完成一次动作。',
    2: '每一格前进两个姿态，转一圈会看到两轮动作。',
    11: '每一格退回一个姿态，转向相同，动作倒放。',
    12: '十二格保持同一个姿态。盘在转，镜中的图像静止。',
    custom: '自定排片。纸盘将按下方十二格的顺序印制。',
  };
  const iconPaths = {
    book: '<path d="M3 5c3-1 6-1 9 1 3-2 6-2 9-1v14c-3-1-6-1-9 1-3-2-6-2-9-1zM12 6v14"/>',
    download: '<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/>',
    prev: '<path d="M6 5v14m12-13-10 6 10 6z"/>',
    next: '<path d="M18 5v14M6 6l10 6-10 6z"/>',
    play: '<path fill="currentColor" d="m6 4 13 8-13 8z"/>',
    pause: '<path stroke-width="4" d="M8 4v16M16 4v16"/>',
    reset: '<path d="M3 10a9 9 0 1 1 1 7M3 4v6h6"/>',
    rotate: '<path d="M4 11a8 8 0 0 1 14-5l2 2m0-5v5h-5M20 13a8 8 0 0 1-14 5l-2-2m0 5v-5h5"/>',
  };
  function icon(name) {
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${iconPaths[name]}</svg>`;
  }
  $$('i[data-icon]').forEach((el) => {
    el.innerHTML = icon(el.dataset.icon);
  });
  const spokes = Array.from(
    { length: 12 },
    (_, i) =>
      `<path transform="rotate(${i * 30} 16 16)" d="M15.3 2.3c2.4 0 4.1 1.2 4.7 2.5L16.2 13l-2-.2z"/>`,
  ).join('');
  $('#printer-mark').innerHTML =
    `<svg viewBox="0 0 32 32" fill="#a23e29">${spokes}<circle cx="16" cy="16" r="2.1"/></svg>`;

  const layouts = new Map(
    Object.keys(plates).map((id) => [id, { sequence: model.sequence(1), stride: 1, cell: 0 }]),
  );
  const galleries = new Map(
    Object.values(plates).map((spec) => [
      spec.id,
      Array.from({ length: 12 }, (_, i) => spec.draw(i)),
    ]),
  );
  let spec = plates.moth;
  let playing = false;
  let startPosition = 0;
  let startTime = 0;
  let rpm = Number($('#rpm').value);
  let animation = 0;
  let notification = 0;
  let drag = null;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const layout = () => layouts.get(spec.id);
  const poseArt = (index) => galleries.get(spec.id)[index];
  const frames = [];
  for (let i = 0; i < 12; i++) {
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'frame';
    el.dataset.cell = i;
    el.innerHTML = `<svg viewBox="-58 -50 116 100" aria-hidden="true"></svg><span>${pair(i + 1)}</span>`;
    el.addEventListener('click', () => selectCell(i));
    $('#frames').append(el);
    frames.push(el);
  }
  const play = $('#play'),
    disc = $('#disc'),
    sample = $('#sample'),
    control = $('#disc-control');
  const statusCell = $('#current-cell'),
    statusPose = $('#current-pose'),
    editCell = $('#edit-cell');
  function setAngle(position) {
    disc.style.transform = `rotate(${-30 * position}deg)`;
  }
  function showCell(index) {
    const state = layout();
    frames[state.cell].removeAttribute('aria-current');
    state.cell = model.wrap(index);
    const pose = state.sequence[state.cell];
    frames[state.cell].setAttribute('aria-current', 'true');
    sample.innerHTML = poseArt(pose);
    statusCell.textContent = editCell.textContent = pair(state.cell + 1);
    statusPose.textContent = pair(pose + 1);
    control.setAttribute('aria-valuenow', state.cell + 1);
    control.setAttribute('aria-valuetext', `第 ${state.cell + 1} 格，姿态 ${pose + 1}`);
  }
  function drawPlate() {
    const state = layout();
    disc.innerHTML = SA_wheel(spec, state.sequence);
    frames.forEach((el, i) => {
      el.removeAttribute('aria-current');
      const svg = el.firstElementChild;
      svg.style.backgroundColor = spec.bg;
      svg.innerHTML = poseArt(state.sequence[i]);
      el.setAttribute('aria-label', `第 ${i + 1} 格，姿态 ${state.sequence[i] + 1}`);
    });
    $('#glass').style.backgroundColor = spec.bg;
    $('#spec-number').textContent = `PLATE ${spec.number} / 03`;
    $('#spec-name').textContent = spec.name;
    $('#spec-latin').textContent = spec.latin;
    $('#plate-catalog').textContent = `SA · ${spec.number}`;
    $$('[data-plate]').forEach((el) =>
      el.setAttribute('aria-pressed', el.dataset.plate === spec.id),
    );
    $$('[data-stride]').forEach((el) =>
      el.setAttribute('aria-pressed', Number(el.dataset.stride) === state.stride),
    );
    $('#rule-desc').textContent = rules[state.stride];
    showCell(state.cell);
    setAngle(state.cell);
  }
  function transport(on) {
    playing = on;
    play.setAttribute('aria-pressed', on);
    play.firstElementChild.innerHTML = icon(on ? 'pause' : 'play');
    play.lastElementChild.textContent = on ? '暂停转盘' : '试转纸盘';
  }
  function positionAt(now) {
    return model.positionAfter(startPosition, now - startTime, rpm);
  }
  function advance(now) {
    const position = positionAt(now);
    const cell = model.cellAt(position);
    if (cell !== layout().cell) showCell(cell);
    if (!reduced.matches) setAngle(position);
  }
  function tick(now) {
    if (!playing) return;
    advance(now);
    animation = requestAnimationFrame(tick);
  }
  function stop() {
    if (!playing) return;
    cancelAnimationFrame(animation);
    advance(performance.now());
    transport(false);
    setAngle(layout().cell);
  }
  function toggle() {
    if (playing) {
      stop();
      return;
    }
    startPosition = layout().cell;
    startTime = performance.now();
    transport(true);
    animation = requestAnimationFrame(tick);
  }
  function selectCell(index) {
    stop();
    showCell(index);
    setAngle(layout().cell);
  }
  function step(delta) {
    stop();
    selectCell(layout().cell + delta);
  }
  function arrange(stride) {
    stop();
    const state = layout();
    state.sequence = model.sequence(stride);
    state.stride = stride;
    state.cell = 0;
    drawPlate();
  }
  function editPose(delta) {
    stop();
    const state = layout();
    state.sequence = model.replacePose(
      state.sequence,
      state.cell,
      state.sequence[state.cell] + delta,
    );
    const preset = [1, 2, 11, 12].find((stride) =>
      model.sequence(stride).every((pose, i) => pose === state.sequence[i]),
    );
    state.stride = preset ?? 'custom';
    drawPlate();
  }
  play.addEventListener('click', toggle);
  $('#prev').addEventListener('click', () => step(-1));
  $('#next').addEventListener('click', () => step(1));
  $('#pose-prev').addEventListener('click', () => editPose(-1));
  $('#pose-next').addEventListener('click', () => editPose(1));
  $$('[data-plate]').forEach((el) =>
    el.addEventListener('click', () => {
      stop();
      spec = plates[el.dataset.plate];
      drawPlate();
    }),
  );
  $$('[data-stride]').forEach((el) =>
    el.addEventListener('click', () => arrange(Number(el.dataset.stride))),
  );
  $('#restore').addEventListener('click', () => arrange(1));
  function speedLabel() {
    $('#rpm-out').textContent = `${rpm} RPM`;
  }
  $('#rpm').addEventListener('input', (e) => {
    const now = performance.now();
    if (playing) {
      startPosition = positionAt(now);
      startTime = now;
    }
    rpm = Number(e.target.value);
    speedLabel();
  });
  function pointerAngle(e) {
    const b = control.getBoundingClientRect(),
      x = e.clientX - b.left - b.width / 2,
      y = e.clientY - b.top - b.height / 2;
    return Math.hypot(x, y) < b.width * 0.08 ? null : (Math.atan2(y, x) * 180) / Math.PI;
  }
  control.addEventListener('pointerdown', (e) => {
    if (!e.isPrimary || e.button !== 0) return;
    const angle = pointerAngle(e);
    if (angle === null) return;
    stop();
    drag = { id: e.pointerId, last: angle, position: layout().cell };
    control.setPointerCapture(e.pointerId);
  });
  control.addEventListener('pointermove', (e) => {
    if (!drag || drag.id !== e.pointerId) return;
    const angle = pointerAngle(e);
    if (angle === null) return;
    const delta = ((angle - drag.last + 540) % 360) - 180;
    drag.last = angle;
    drag.position -= delta / 30;
    const index = model.cellAt(drag.position);
    if (index !== layout().cell) showCell(index);
    setAngle(drag.position);
  });
  function endDrag(e) {
    if (drag?.id === e.pointerId) {
      drag = null;
      setAngle(layout().cell);
    }
  }
  control.addEventListener('pointerup', endDrag);
  control.addEventListener('lostpointercapture', endDrag);
  control.addEventListener('pointercancel', endDrag);
  control.addEventListener('keydown', (e) => {
    const moves = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 };
    if (e.key in moves) {
      e.preventDefault();
      step(moves[e.key]);
    }
    if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      selectCell(e.key === 'Home' ? 0 : 11);
    }
    if (e.key === ' ' || e.key === 'Enter') {
      e.preventDefault();
      toggle();
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stop();
  });
  const guide = $('#guide');
  $('#help').addEventListener('click', () => {
    stop();
    guide.showModal();
  });
  $('#help-close').addEventListener('click', () => guide.close());
  function announce(message) {
    clearTimeout(notification);
    $('#notice').textContent = message;
    notification = setTimeout(() => {
      $('#notice').textContent = '';
    }, 3000);
  }
  $('#export').addEventListener('click', () => {
    const data = SA_printSheet(spec, layout().sequence);
    const url = URL.createObjectURL(new Blob([data], { type: 'image/svg+xml;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `spindle-atlas-${spec.id}-A4.svg`;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    announce('A4 纸盘已生成，请按 100% 比例打印。');
  });
  // Move the same controls so the first trial stays within reach on a phone.
  const compact = matchMedia('(max-width: 680px)');
  const transports = $('.transports');
  function placeTransport() {
    const mount = compact.matches ? $('#mobile-transport') : $('#desk-transport');
    mount.append(transports);
  }
  compact.addEventListener('change', placeTransport);
  placeTransport();
  speedLabel();
  drawPlate();
})();
