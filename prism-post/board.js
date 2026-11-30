/* Prism Post optical bench. All drawing units are local to the engraved plate. */
(function () {
  'use strict';

  const pitch = 76;
  const rimX = 25;
  const rimY = 24;
  const directions = { E: 0, S: 90, W: 180, N: -90 };
  const directionNames = { E: '右', S: '下', W: '左', N: '上' };
  const spectra = [
    null,
    { ink: '#ff694d', core: '#ffae90', glass: '#732f26', label: 'R', name: '红' },
    { ink: '#6be7a2', core: '#c0ffca', glass: '#264e43', label: 'G', name: '绿' },
    { ink: '#ffce65', core: '#ffefaf', glass: '#72552e', label: 'RG', name: '黄' },
    { ink: '#5daeff', core: '#b6dbff', glass: '#274c72', label: 'B', name: '蓝' },
    { ink: '#ee89ed', core: '#fbc5ff', glass: '#624368', label: 'RB', name: '品红' },
    { ink: '#68e9ed', core: '#c5ffff', glass: '#285c64', label: 'GB', name: '青' },
    { ink: '#f6f2da', core: '#ffffff', glass: '#5d655a', label: 'RGB', name: '白' }
  ];
  let nextMount = 0;
  const key = (x, y) => x + ',' + y;
  const xPos = x => rimX + (x + 0.5) * pitch;
  const yPos = y => rimY + (y + 0.5) * pitch;
  const colorOf = mask => spectra[mask] || spectra[1];
  const colName = index => index < 26 ? String.fromCharCode(65 + index) : colName(Math.floor(index / 26) - 1) + colName(index % 26);
  const cellName = (x, y) => colName(x) + String(y + 1);
  const optical = tile => tile && (tile.type === 'mirror' || tile.type === 'splitter');
  function turnOf(tile, turns) {
    const override = turns?.[key(tile.x, tile.y)];
    return !tile.fixed && (override === 0 || override === 1) ? override : tile.turn;
  }

  function definitions(id) {
    return `<defs>
      <linearGradient id="${id}-plate" x1="0" x2=".84" y1="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#193c46"/><stop offset=".49" stop-color="#15343f"/><stop offset="1" stop-color="#102d37"/></linearGradient>
      <linearGradient id="${id}-brass" x2=".35" y2="1"><stop stop-color="#ffedbd"/><stop offset=".3" stop-color="#dfca94"/><stop offset=".62" stop-color="#bba46f"/><stop offset="1" stop-color="#877854"/></linearGradient>
      <linearGradient id="${id}-nickel" x2=".12" y2="1"><stop stop-color="#edf0dd"/><stop offset=".35" stop-color="#bdcdc1"/><stop offset=".7" stop-color="#8fa59a"/><stop offset="1" stop-color="#697e75"/></linearGradient>
      <linearGradient id="${id}-steel" x2=".65" y2="1"><stop stop-color="#597274"/><stop offset=".36" stop-color="#344e52"/><stop offset="1" stop-color="#213b40"/></linearGradient>
      <linearGradient id="${id}-glass" x2=".1" y2="1"><stop stop-color="#fffbe1"/><stop offset=".24" stop-color="#e6ead0"/><stop offset=".64" stop-color="#a7c9c3"/><stop offset="1" stop-color="#6b979a"/></linearGradient>
      <pattern id="${id}-grain" width="13" height="15" patternUnits="userSpaceOnUse"><circle cx="2" cy="4" r=".52" fill="#c6e1d6" opacity=".12"/><circle cx="9" cy="11" r=".6" fill="#041e27" opacity=".32"/></pattern>
      <pattern id="${id}-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(42)"><path d="M0 0V6" stroke="#9ba99c" stroke-width="1.4" opacity=".55"/></pattern>
      <g id="${id}-screw"><circle cy=".5" r="3.3" fill="#0b2027"/><circle r="2.45" fill="#7e8c7e" stroke="#a9ad91" stroke-width=".5"/><path d="m-1.4 .7 2.8-1.4" fill="none" stroke="#344744" stroke-width=".8"/></g>
    </defs>`;
  }

  function plate(level, id) {
    const left = rimX, top = rimY, right = left + level.w * pitch, bottom = top + level.h * pitch;
    const width = right + rimX, height = bottom + rimY;
    let frame = '', ticks = '', crosshairs = '', axes = '';
    for (let x = 0; x <= level.w; x++) {
      const u = left + x * pitch;
      frame += `M${u} ${top}V${bottom}`;
      for (let i = 0; i < 8 && x < level.w; i++) {
        const t = u + i * pitch / 8;
        const n = i === 0 ? 4 : i === 4 ? 3.5 : 1.6;
        ticks += `M${t} ${top}v-${n}M${t} ${bottom}v${n}`;
      }
      if (x < level.w) axes += `<text x="${xPos(x)}" y="${top-8}">${colName(x)}</text>`;
    }
    for (let y = 0; y <= level.h; y++) {
      const v = top + y * pitch;
      frame += `M${left} ${v}H${right}`;
      for (let i = 0; i < 8 && y < level.h; i++) {
        const t = v + i * pitch / 8;
        const n = i === 0 ? 4 : i === 4 ? 3.5 : 1.6;
        ticks += `M${left} ${t}h-${n}M${right} ${t}h${n}`;
      }
      if (y < level.h) axes += `<text x="${left-12}" y="${yPos(y)+3.2}">${y+1}</text>`;
      if (y > 0 && y < level.h) {
        for (let x = 1; x < level.w; x++) {
          const u = left + x * pitch;
          crosshairs += `M${u-2.8} ${v}h5.6M${u} ${v-2.8}v5.6`;
        }
      }
    }
    const screw = (x, y) => `<use href="#${id}-screw" transform="translate(${x} ${y})"/>`;
    return `<rect width="${width}" height="${height}" rx="3.5" fill="url(#${id}-plate)"/>
      <rect width="${width}" height="${height}" rx="3.5" fill="url(#${id}-grain)"/>
      <rect x=".9" y=".9" width="${width-1.8}" height="${height-1.8}" rx="3" fill="none" stroke="#738980" stroke-opacity=".53"/>
      <rect x="3.5" y="3.5" width="${width-7}" height="${height-7}" rx="1" fill="none" stroke="#081f28" stroke-opacity=".6"/>
      <path d="${frame}" fill="none" stroke="#53747b" stroke-opacity=".56" stroke-width=".72"/>
      <path d="${crosshairs}" fill="none" stroke="#91a6a0" stroke-opacity=".67" stroke-width=".8"/>
      <path d="${ticks}" fill="none" stroke="#9bada6" stroke-opacity=".58" stroke-width=".75"/>
      <rect x="${left}" y="${top}" width="${right-left}" height="${bottom-top}" fill="none" stroke="#97aaa1" stroke-opacity=".44" stroke-width=".8"/>
      <g class="pp-bench-axis" fill="#c2d0c4" text-anchor="middle">${axes}</g>
      ${screw(9, 9)}${screw(width-9, 9)}${screw(9, height-9)}${screw(width-9, height-9)}`;
  }

  function mountRing(tile, id) {
    if (!optical(tile)) return '';
    return `<circle cy="1.8" r="23.5" fill="#0a242d" opacity=".75"/>
      <circle r="22.6" fill="#28454a" stroke="#667b73" stroke-width=".85"/>
      <circle r="19.8" fill="#18383f" stroke="#809089" stroke-width=".7" stroke-dasharray="1 4.2"/>
      <circle r="15.7" fill="#1a373d" stroke="#3f5859" stroke-width=".8"/>
      <path d="M-20 0h3M17 0h3M0-20v3M0 17v3" stroke="#bec0ab" stroke-width=".95"/>
      <circle r="4.2" fill="url(#${id}-steel)" stroke="#74877e" stroke-width="1"/>`;
  }

  function rotateOptic(body, turn, oldTurn) {
    const angle = turn ? 45 : -45;
    const animated = oldTurn !== undefined && oldTurn !== turn;
    return `<g transform="rotate(${angle})"${animated ? ` class="pp-optic-turn" style="--pp-turn-from:${oldTurn ? 45 : -45}deg;--pp-turn-to:${angle}deg"` : ''}>${body}</g>`;
  }

  function mirror(turn, oldTurn, id) {
    return rotateOptic(`<path d="M-28-4h57l1.5 10-4.5 2.5H-28z" fill="#0b242b" opacity=".8"/>
      <path d="m-27-5 54 .1 2 3.3-.8 7h-55.5l-3-2.7z" fill="url(#${id}-brass)" stroke="#3c423b" stroke-width="1.1"/>
      <path d="M-24-4.7h48.5v6.2h-48.5z" fill="url(#${id}-glass)" stroke="#b5c6b7" stroke-width=".6"/>
      <path d="M-24-3.6h48" stroke="#fff9dc" stroke-width="1.55"/>
      <path d="M-24 3.2h48" stroke="#746e53" stroke-width="1"/>
      <rect x="-29" y="-5" width="4.6" height="10.6" rx=".9" fill="url(#${id}-brass)" stroke="#606450" stroke-width=".6"/>
      <rect x="24.4" y="-5" width="4.6" height="10.6" rx=".9" fill="url(#${id}-brass)" stroke="#606450" stroke-width=".6"/>`, turn, oldTurn);
  }

  function splitter(turn, oldTurn, id) {
    return rotateOptic(`<path d="m-25 1 18-13 28-1.5 6 11-13 12.7-30 1z" fill="#071e26" opacity=".7"/>
      <path d="m-27 0 14-12.4h25.5L27 .1 12.4 12.7h-25.5z" fill="#77b7bd" fill-opacity=".38" stroke="#c5d5c5" stroke-width="1.15"/>
      <path d="m-26.5 0 48-.1M-12.6-11.7-6-.5l-7 12.5M12.6-11.7 6 .2l6.4 12" stroke="#9ebcba" stroke-width=".9" fill="none"/>
      <path d="M-22.5 0h45" stroke="#f4efd0" stroke-width="2.8" stroke-dasharray="5 2.3"/>
      <path d="m-28.5-2 4.3-3.6 2 1.8-3.3 3.7 3.3 4-2.2 1.5-4.1-3.4zM28.5-2l-4.3-3.6-2 1.8 3.3 3.7-3.3 4 2.2 1.5 4.1-3.4z" fill="url(#${id}-brass)" stroke="#9e946e" stroke-width=".6"/>`, turn, oldTurn);
  }

  function source(tile, id) {
    const color = colorOf(tile.color);
    const angle = directions[tile.dir] ?? 0;
    return `<g transform="rotate(${angle})">
      <path d="M-25-14h23l8 5h9l5 4v12l-6 5H5l-6 5h-25l-4-5v-21z" fill="#0c242a" opacity=".78" transform="translate(1 2.6)"/>
      <path d="M-25-13h24l5 5v16l-5 5h-24l-4-4V-9z" fill="url(#${id}-brass)" stroke="#2e403e" stroke-width="1.3"/>
      <path d="M-23-11h21l3 3v16l-3 3h-21l-3-3V-8z" fill="url(#${id}-steel)" stroke="#6a7768" stroke-width=".7"/>
      <path d="M-24-7v14m3-14v14" stroke="#b7bfab" stroke-width="1.2"/>
      <path d="M-2-9h6l5 3h7v12H9l-5 3h-6z" fill="url(#${id}-brass)" stroke="#4d5b4d" stroke-width="1"/>
      <path d="M2-8v16M6-7v14M10-5v10" stroke="#6a6e53" stroke-width="1.1"/>
      <rect x="14" y="-8" width="5.7" height="16" rx="1.2" fill="url(#${id}-nickel)" stroke="#48584f" stroke-width=".9"/>
      <rect x="18.8" y="-5.8" width="3.8" height="11.6" rx="1.4" fill="${color.ink}" stroke="${color.core}" stroke-width=".8"/>
      <g transform="translate(-10.5 0) rotate(${-angle})"><text class="pp-spec-label" y="2.8" fill="${color.core}" font-size="${color.label.length === 3 ? 6.8 : 8.3}">${color.label}</text></g>
    </g>`;
  }

  function receiver(tile, received, id) {
    const color = colorOf(tile.color);
    const lit = received > 0;
    const match = received === tile.color;
    const flag = lit ? `<g>
      <path d="M16 5 21-29" stroke="#162d31" stroke-width="3.6" fill="none"/>
      <path d="M16 5 21-29" stroke="#e3d2a3" stroke-width="2" fill="none"/>
      <path d="m20-30 13 2-1.6 11-13-2z" fill="${colorOf(received).core}" stroke="#344944" stroke-width="1"/>
      ${match ? '<path d="m21.5-23.9 2.8 3 5.4-5" stroke="#213c38" stroke-width="2.2" fill="none"/>' : '<path d="m23-23.3 5.6.8" stroke="#213c38" stroke-width="2.6"/>'}
    </g>` : '';
    return `<path d="M-23-11q1-11 10-12h26q7.5 1 9 12v4h-3v26l3 3v3h-43v-3l3-3V-7h-5z" fill="#081e27" transform="translate(1.7 2.6)"/>
      <path d="M-19-11h37v32h-37z" fill="url(#${id}-brass)" stroke="#273c3b" stroke-width="1.2"/>
      <path d="M-16.8-10h32.6v30h-32.6z" fill="${color.glass}" stroke="${color.ink}" stroke-width="1.1"/>
      <path d="M-23-10q1.7-11.5 11-13H11q9.7 1.6 11.5 13l-.3 2.5h-45z" fill="${color.glass}" stroke="${color.ink}" stroke-width="1.15"/>
      <path d="M-20-12.5q2.7-8 9.6-8.5H9.4" stroke="${color.core}" opacity=".75" stroke-width="1.05" fill="none"/>
      <path d="M-23-9.5h45.5v3.7h-45.5z" fill="url(#${id}-brass)" stroke="#6e7057" stroke-width=".65"/>
      <rect x="-15.8" y="-5.1" width="30.7" height="6.2" rx="1.5" fill="#081f27" stroke="#d2be92" stroke-width=".8"/>
      <path d="m-10.8-12.9 19.7-2 1.2 12.1H-9.8z" fill="#f3e6bc" stroke="#3e4840" stroke-width=".85"/>
      <path d="m-10.3-12.4 10.5 6.2 8.3-8.2" stroke="#7e7357" stroke-width="1.05" fill="none"/>
      <path d="M-14.3-.7h27.8" stroke="#b7a57a" stroke-width="1.1"/>
      <text class="pp-spec-label pp-mail-label" x="-.35" y="15.8" fill="${color.core}">${color.label}</text>
      <path d="M-19.1 19.4h37.6l3.1 3.5v2.2h-44v-2.2z" fill="url(#${id}-brass)" stroke="#414d46" stroke-width="1"/>
      <path d="M-20.2 22.1H19.6" stroke="#e2cfa1" stroke-width=".8"/>
      ${flag}`;

  }

  function wall(id) {
    return `<path d="M-20-18h40l4 4v30l-4 4h-40l-4-4v-30z" fill="#081d24" opacity=".65" transform="translate(1 2)"/>
      <path d="M-20-18h40l4 4v30l-4 4h-40l-4-4v-30z" fill="url(#${id}-steel)" stroke="#819088" stroke-width="1"/>
      <rect x="-16" y="-10" width="32" height="22" rx="1" fill="#233c41" stroke="#667976" stroke-width=".9"/>
      <rect x="-15.5" y="-9.5" width="31" height="21" fill="url(#${id}-hatch)"/>
      <path d="m-20-13 2-1m36 29 2-1" stroke="#b0b5a1" stroke-width="1.2"/>`;
  }

  function lightPaths(segments) {
    let glow = '', cores = '', pulses = '';
    for (const s of segments) {
      const color = colorOf(s.color);
      const d = `M${xPos(s.x1)} ${yPos(s.y1)}L${xPos(s.x2)} ${yPos(s.y2)}`;
      glow += `<path d="${d}" stroke="${color.ink}" stroke-width="9" opacity=".105"/><path d="${d}" stroke="${color.ink}" stroke-width="5" opacity=".19"/>`;
      cores += `<path d="${d}" stroke="${color.ink}" stroke-width="2.65"/><path d="${d}" stroke="${color.core}" stroke-width=".85"/>`;
      pulses += `<path d="${d}" stroke="${color.core}" class="pp-bench-pulse"/>`;
    }
    return `<g fill="none" stroke-linecap="butt">${glow}${cores}${pulses}</g>`;
  }

  function litEdges(level, segments) {
    const edges = new Uint8Array(level.w * level.h * 4);
    function mark(x, y, side, color) {
      if (x >= 0 && x < level.w && y >= 0 && y < level.h) {
        edges[(y * level.w + x) * 4 + side] |= color;
      }
    }
    for (const { x1, y1, x2, y2, color } of segments) {
      const horizontal = y1 === y2;
      const first = horizontal ? x1 : y1, last = horizontal ? x2 : y2;
      // A border at n + 0.5 belongs to both adjacent cells, or to one at the rim.
      for (let n = Math.ceil(Math.min(first, last) - 0.5); n + 0.5 <= Math.max(first, last); n++) {
        if (horizontal) {
          mark(n, y1, 3, color);
          mark(n + 1, y1, 2, color);
        } else {
          mark(x1, n, 1, color);
          mark(x1, n + 1, 0, color);
        }
      }
    }
    return edges;
  }

  function describeLight(edges, index) {
    const byColor = new Map();
    ['上边', '下边', '左边', '右边'].forEach((side, offset) => {
      const mask = edges[index * 4 + offset];
      if (!mask) return;
      if (!byColor.has(mask)) byColor.set(mask, []);
      byColor.get(mask).push(side);
    });
    return Array.from(byColor, ([mask, sides]) => colorOf(mask).name + '光在' + sides.join('、')).join('，');
  }

  function description(tile, turns, received, editing) {
    if (!tile) return editing ? '空格，点击放置' : '空格';
    if (tile.type === 'source') return colorOf(tile.color).name + '色光源，朝' + (directionNames[tile.dir] || '右');
    if (tile.type === 'receiver') {
      const mask = received[key(tile.x, tile.y)];
      const status = mask === tile.color ? '已签收' : mask ? '尚未匹配，已收到' + colorOf(mask).name + '光' : '未收到光';
      return colorOf(tile.color).name + '色收件口，' + status;
    }
    if (optical(tile)) {
      return (tile.type === 'mirror' ? '反射镜' : '分光镜') + '，' + (turnOf(tile, turns) ? '左上至右下' : '左下至右上') + (tile.fixed ? '，已固定' : '，可旋转');
    }
    return '挡板';
  }

  function mount(container, callbacks = {}) {
    const id = 'pp-bench-' + (++nextMount);
    const shell = document.createElement('div');
    shell.className = 'pp-bench';
    const art = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    art.setAttribute('class', 'pp-bench-art');
    art.setAttribute('aria-hidden', 'true');
    art.setAttribute('focusable', 'false');
    const grid = document.createElement('div');
    grid.className = 'pp-bench-cells';
    grid.setAttribute('role', 'grid');
    grid.setAttribute('aria-label', '光学棋盘');
    shell.append(art, grid);
    container.append(shell);

    let width = 0, height = 0, active = 0;
    let previousLevel = null, previousTurns = new Map();
    let buttons = [];

    function select(i, focus) {
      if (!buttons[i]) return;
      if (buttons[active]) buttons[active].tabIndex = -1;
      active = i;
      buttons[i].tabIndex = 0;
      if (focus) buttons[i].focus({ preventScroll: true });
    }

    function setGrid(level, editing) {
      const heldFocus = grid.contains(document.activeElement);
      const firstMovable = level.tiles.find(tile => optical(tile) && !tile.fixed);
      width = level.w;
      height = level.h;
      active = !editing && firstMovable ? firstMovable.y * width + firstMovable.x : 0;
      buttons = [];
      const rows = document.createDocumentFragment();
      for (let y = 0; y < height; y++) {
        const row = document.createElement('div');
        row.className = 'pp-bench-row';
        row.setAttribute('role', 'row');
        rows.append(row);
        for (let x = 0; x < width; x++) {
          const button = document.createElement('button');
          button.className = 'pp-bench-cell';
          button.type = 'button';
          button.dataset.cell = key(x, y);
          button.setAttribute('role', 'gridcell');
          button.tabIndex = active === buttons.length ? 0 : -1;
          buttons.push(button);
          row.append(button);
        }
      }
      grid.replaceChildren(rows);
      grid.setAttribute('aria-rowcount', height);
      grid.setAttribute('aria-colcount', width);
      grid.style.setProperty('--pp-cols', width);
      grid.style.setProperty('--pp-rows', height);
      if (heldFocus) select(active, true);
    }

    grid.addEventListener('focusin', event => {
      const index = buttons.indexOf(event.target);
      if (index !== -1) select(index, false);
    });
    grid.addEventListener('click', event => {
      const button = event.target.closest('.pp-bench-cell');
      if (!button) return;
      const index = buttons.indexOf(button);
      select(index, false);
      if (callbacks.onCell) callbacks.onCell(index % width, Math.floor(index / width));
    });
    grid.addEventListener('keydown', event => {
      const i = buttons.indexOf(event.target);
      if (i < 0 || event.altKey || event.metaKey) return;
      const x = i % width, y = Math.floor(i / width);
      const dest = {
        ArrowLeft: y * width + Math.max(0, x-1),
        ArrowRight: y * width + Math.min(width-1, x+1),
        ArrowUp: Math.max(0, y-1) * width + x,
        ArrowDown: Math.min(height-1, y+1) * width + x,
        Home: event.ctrlKey ? 0 : y * width,
        End: event.ctrlKey ? buttons.length-1 : y * width + width-1
      };
      if (!Object.hasOwn(dest, event.key)) return;
      event.preventDefault();
      select(dest[event.key], true);
    });

    function render(level, turns = {}, trace = {}, options = {}) {
      const tiles = new Map(level.tiles.map(tile => [key(tile.x, tile.y), tile]));
      const received = trace.received || {};
      const segments = trace.segments || [];
      const edges = litEdges(level, segments);
      if (width !== level.w || height !== level.h) setGrid(level, options.editing);
      const viewWidth = width * pitch + rimX * 2, viewHeight = height * pitch + rimY * 2;
      shell.style.setProperty('--pp-small-axis', Math.min(19.5, Math.max(12, viewWidth / 38)) + 'px');
      art.setAttribute('viewBox', `0 0 ${viewWidth} ${viewHeight}`);
      grid.style.inset = `${rimY/viewHeight*100}% ${rimX/viewWidth*100}%`;
      let bases = '', parts = '';
      const currentTurns = new Map();
      for (const [k, tile] of tiles) {
        const position = `translate(${xPos(tile.x)} ${yPos(tile.y)})`;
        let body;
        if (optical(tile)) {
          const turn = turnOf(tile, turns);
          const oldTurn = previousLevel === level ? previousTurns.get(k) : undefined;
          bases += `<g transform="${position}">${mountRing(tile, id)}</g>`;
          body = tile.type === 'mirror' ? mirror(turn, oldTurn, id) : splitter(turn, oldTurn, id);
          currentTurns.set(k, turn);
          if (tile.fixed) body += `<g transform="translate(16 16)"><circle r="6.1" fill="url(#${id}-brass)" stroke="#263e42" stroke-width="1.2"/><path d="m-2.6 1.5 5.2-3m-4-1.1 2.8 5.2" fill="none" stroke="#4d5549" stroke-width="1.25"/></g>`;
        } else if (tile.type === 'source') body = source(tile, id);
        else if (tile.type === 'receiver') body = receiver(tile, received[k], id);
        else if (tile.type === 'wall') body = wall(id);
        if (body) parts += `<g transform="${position}">${body}</g>`;
      }
      art.innerHTML = definitions(id) + plate(level, id) + bases + lightPaths(segments) + parts;
      buttons.forEach((button, index) => {
        const x = index % width, y = Math.floor(index / width);
        const k = button.dataset.cell, tile = tiles.get(k);
        const desc = description(tile, turns, received, options.editing);
        const hinted = options.hint === k;
        button.classList.toggle('pp-actionable', !!options.editing || !!(optical(tile) && !tile.fixed));
        button.classList.toggle('pp-hinted', hinted);
        const label = cellName(x, y) + '，' + desc + (hinted ? '，提示位置' : '');
        const light = describeLight(edges, index);
        button.setAttribute('aria-label', light ? label + '，' + light : label);
        button.title = label;
      });
      previousLevel = level;
      previousTurns = currentTurns;
    }

    return {
      render,
      focusCell(x, y) {
        if (Number.isInteger(x) && Number.isInteger(y) && x >= 0 && y >= 0 && x < width && y < height) select(y * width + x, true);
      },
      destroy() { shell.remove(); }
    };
  }

  window.PrismBoard = { mount };
})();
