(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const frame = { x: 40, y: 26, width: 768, height: 450 };
  const colors = { amber: "#ffcd69", cyan: "#71e0df", rose: "#ff98a6" };
  const names = { source: "发信器", receiver: "收信箱", mirror: "反射镜", splitter: "分光镜", filter: "滤色片", block: "挡板" };
  const colorNames = { amber: "琥珀色", cyan: "青色", rose: "玫瑰色" };
  const directions = { E: 0, S: 90, W: 180, N: 270 };
  let instance = 0;

  function svgNode(name, attributes) {
    const node = document.createElementNS(NS, name);
    Object.entries(attributes || {}).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  }

  function definitions(id) {
    return `
      <defs>
        <radialGradient id="${id}-paper" cx="41%" cy="35%" r="85%">
          <stop stop-color="#1c3846"/><stop offset=".65" stop-color="#182f3d"/><stop offset="1" stop-color="#152b38"/>
        </radialGradient>
        <linearGradient id="${id}-metal" x2=".82" y2="1" gradientUnits="objectBoundingBox">
          <stop stop-color="#a7c4c5"/><stop offset=".42" stop-color="#749aa6"/><stop offset="1" stop-color="#446674"/>
        </linearGradient>
        <linearGradient id="${id}-brass" x2=".7" y2="1" gradientUnits="objectBoundingBox">
          <stop stop-color="#f2d394"/><stop offset=".48" stop-color="#ceb076"/><stop offset="1" stop-color="#aa824c"/>
        </linearGradient>
        <pattern id="${id}-grain" width="8" height="8" patternUnits="userSpaceOnUse">
          <circle cx="2.5" cy="2.5" r=".52" fill="#aacfd2" opacity=".16"/><circle cx="6" cy="6" r=".5" fill="#031e29" opacity=".24"/>
        </pattern>
        <g id="${id}-bolt">
          <circle r="2" fill="#172e3b" stroke="#90aeb3" stroke-width=".7"/><path d="M-1 .7 1-.7" stroke="#a5bbba" stroke-width=".65"/>
        </g>
        <clipPath id="${id}-clip"><rect x="${frame.x}" y="${frame.y}" width="${frame.width}" height="${frame.height}"/></clipPath>
      </defs>`;
  }

  function coordinates(level) {
    const dx = frame.width / (level.width || 8);
    const dy = frame.height / (level.height || 5);
    return {
      dx, dy,
      x: (column) => frame.x + (column + 0.5) * dx,
      y: (row) => frame.y + (row + 0.5) * dy
    };
  }

  function field(level, id, grid) {
    const columns = level.width || 8;
    const rows = level.height || 5;
    const { x, y, dx, dy } = grid;
    const left = frame.x, top = frame.y;
    const right = left + frame.width, bottom = top + frame.height;
    let fine = "", major = "", intersections = "", ticks = "", labels = "";
    for (let n = 0; n <= columns * 4; n++) {
      const pos = left + dx * n / 4;
      if (n % 4) fine += `M${pos} ${top}V${bottom}`;
      else if (n && n < columns * 4) major += `M${pos} ${top}V${bottom}`;
      const length = n % 4 === 0 ? 4 : 2;
      ticks += `M${pos} ${top}v-${length}M${pos} ${bottom}v${length}`;
    }
    for (let n = 0; n <= rows * 4; n++) {
      const pos = top + dy * n / 4;
      if (n % 4) fine += `M${left} ${pos}H${right}`;
      else if (n && n < rows * 4) major += `M${left} ${pos}H${right}`;
      const length = n % 4 === 0 ? 4 : 2;
      ticks += `M${left} ${pos}h-${length}M${right} ${pos}h${length}`;
    }
    for (let c = 0; c < columns; c++) {
      labels += `<text x="${x(c)}" y="${top - 11}">${String.fromCharCode(65 + c)}</text>`;
      if (!c) continue;
      for (let r = 1; r < rows; r++) {
        const px = left + c * dx, py = top + r * dy;
        intersections += `M${px - 2.4} ${py}h4.8M${px} ${py - 2.4}v4.8`;
      }
    }
    for (let r = 0; r < rows; r++) {
      labels += `<text x="${left - 18}" y="${y(r) + 4}">${String(r + 1).padStart(2, "0")}</text>`;
    }
    let corners = "";
    [[left, top, 1, 1], [right, top, -1, 1], [right, bottom, -1, -1], [left, bottom, 1, -1]].forEach(([px, py, sx, sy]) => {
      corners += `M${px + 10*sx} ${py}H${px}v${10*sy}M${px + 4*sx} ${py + 4*sy}h${3*sx}M${px + 4*sx} ${py + 4*sy}v${3*sy}`;
    });
    return `<g class="lb-field" aria-hidden="true">
      <rect x="${left}" y="${top}" width="${frame.width}" height="${frame.height}" fill="url(#${id}-paper)"/>
      <rect x="${left}" y="${top}" width="${frame.width}" height="${frame.height}" fill="url(#${id}-grain)"/>
      <path d="${fine}" fill="none" stroke="#8fb6bd" opacity=".085" stroke-width=".65"/>
      <path d="${major}" fill="none" stroke="#71939e" opacity=".68" stroke-dasharray="3 4" stroke-width=".85"/>
      <path d="${intersections}" stroke="#a2c2c3" opacity=".48" stroke-width=".85"/>
      <rect x="${left}" y="${top}" width="${frame.width}" height="${frame.height}" fill="none" stroke="#71949f" stroke-width="1" opacity=".65"/>
      <path d="${ticks}" stroke="#779ba7" opacity=".62" stroke-width=".9"/>
      <path d="${corners}" stroke="#acc8c7" stroke-width="1.2" fill="none"/>
      <g fill="#a2b7bb" text-anchor="middle" font-family="'IBM Plex Mono', 'SFMono-Regular', Consolas, monospace" font-size="12" letter-spacing="1">${labels}</g>
    </g>`;
  }

  function bolts(id, points) {
    return points.map(([x,y]) => `<use href="#${id}-bolt" x="${x}" y="${y}"/>`).join("");
  }

  function mirror(id, split, fixed) {
    const face = split ? "#83d1c9" : "#c9dee0";
    return `<g class="lb-hardware" stroke-linejoin="round" stroke-linecap="round">
      <rect x="-25" y="-23" width="50" height="50" rx="7" fill="#071e2a" opacity=".64"/>
      <path d="M-20-25H20L25-20V20L20 25H-20L-25 20V-20Z" fill="#263f4c" stroke="#74919b" stroke-width="1.6"/>
      <path d="M-18-22H19M-22-18V17" fill="none" stroke="#a3b9bc" stroke-width=".8" opacity=".64"/>
      <circle r="17.4" fill="#19313e" stroke="#72909b" stroke-width="1"/>
      <path d="M-15 14A20 20 0 0 0 13 16M15-14A20 20 0 0 0-13-16" fill="none" stroke="#7e9ba3" stroke-width=".9" stroke-dasharray="2.2 3.5"/>
      <circle r="9" fill="#3c5661" stroke="#627d88"/>
      ${bolts(id, [[-19,-18],[19,18],[19,-18],[-19,18]])}
      <g class="lb-strike" fill="none" stroke-linecap="round"></g>
      <g class="lb-vane">
        <path d="M-31-3.5 -28-6H28L31-3V6L27 8H-27L-31 5Z" fill="#081f2b" stroke="#0c2530" stroke-width="1.5"/>
        <rect x="-31" y="-5.6" width="62" height="10.9" rx="2.2" fill="url(#${id}-metal)" stroke="#d0e1dc" stroke-width="1.15"/>
        <path d="M-27-3.6H27V-.6H-27Z" fill="${face}"/>
        <path d="M-26 3.25 -22-.75M-18 3.25l4-4m4 4 4-4m4 4 4-4m4 4 4-4m4 4 4-4m4 4 4-4" fill="none" stroke="#446977" stroke-width="1.4"/>
        <path d="M-30-4v8m60-8v8" stroke="#8ca4aa" stroke-width="2.6"/>
        ${split ? '<path d="M-2-8 3 0-2 8-7 0Z" fill="#d9f1da" stroke="#416d70" stroke-width="1.4"/>' : ""}
      </g>
      <g class="lb-spot" opacity="0"><circle r="5" opacity=".2"/><circle r="1.8"/></g>
      ${fixed ? '<g transform="translate(21 19)"><rect x="-7" y="-7" width="14" height="14" rx="2" fill="#213d48" stroke="#a2b8b6"/><path d="M-3 0v-2a3 3 0 0 1 6 0v2" fill="none" stroke="#ddc997" stroke-width="1.5"/><rect x="-4" y="-1" width="8" height="6" rx="1" fill="#ddc997"/></g>' : ""}
    </g>`;
  }

  function source(id, tile) {
    const angle = directions[tile.dir] || 0;
    return `<g class="lb-hardware" stroke-linecap="round" stroke-linejoin="round">
      <circle r="38" fill="currentColor" opacity=".035"/>
      <g transform="rotate(${angle})">
        <path d="M-25 21 -25 25 10 25 13 20" fill="#102630" stroke="#0c222d" stroke-width="3"/>
        <path d="M-23 16H9V22H-23Z" fill="#5a6159" stroke="#a89673" stroke-width="1.1"/>
        <path d="M-27-12 -19-19H4L12-11V12L5 17H-25L-29 12V-8Z" fill="url(#${id}-brass)" stroke="#edcd90" stroke-width="1.6"/>
        <path d="M-28-9H7L12-12M-20-17H2L8-12H-25Z" fill="#7f765b" stroke="#d1bd8e" stroke-width=".85"/>
        <rect x="-25" y="-7" width="31" height="20" rx="2.2" fill="#536569" stroke="#e2ce9b" stroke-width="1.2"/>
        <path d="M-20-2h20v11h-20z" fill="#e2c691" stroke="#3a4e52" stroke-width=".95"/>
        <path d="m-20-2 10 7L0-2m-20 11 6.3-5.1M0 9l-6.2-5" fill="none" stroke="#53605b" stroke-width="1.15"/>
        <path d="M10-8 19-11 24-8V9L19 12 10 9Z" fill="#677b7d" stroke="#e0cba0" stroke-width="1.3"/>
        <path d="M14-8v16m3-17v18" stroke="#334e57" stroke-width="1.3"/>
        <path d="M20-11 26-14 30-10V11L26 14 20 11Z" fill="#baa06e" stroke="#edd39b" stroke-width="1.3"/>
        <ellipse cx="29.4" cy=".3" rx="4.4" ry="12" fill="#3e4e49" stroke="#ddc387" stroke-width="1.4"/>
        <ellipse cx="30.1" cy=".3" rx="2.1" ry="8.4" fill="currentColor"/>
        <path d="M32-2.5 37 0 32 2.5Z" fill="currentColor"/>
        <circle cx="30" r="11" fill="currentColor" opacity=".1"/>
        <path d="M-12-20v-3h8v3" fill="none" stroke="#c1aa7c" stroke-width="1.8"/>
      </g>
    </g>`;
  }

  function receiver(id) {
    return `<g class="lb-hardware" stroke-linecap="round" stroke-linejoin="round">
      <ellipse class="lb-lit-halo" cy="3" rx="40" ry="32" fill="currentColor"/>
      <path d="M-23 21 -16 26 24 21 28 16 19 12Z" fill="#0c2430" opacity=".75"/>
      <path d="M-19 15v8l5 2 4-2v-7m23-4v8l5 2 4-2v-9" fill="#425b63" stroke="#99a7a1" stroke-width="1.15"/>
      <path d="M-23 14V-4c0-9 4-15 11-16l23-4c9-1 16 6 16 16v20L-7 20Z" fill="url(#${id}-metal)" stroke="#b5c7bf" stroke-width="1.55"/>
      <path d="M-11-19c8-1 14 6 14 16v19l24-5V-8c0-8-6-15-14-15Z" fill="#526e76" stroke="#adc0bb" stroke-width="1.15"/>
      <path d="M-23 14V-4c0-8 4-14 10-15C-4-20 2-13 2-3v20L-7 20Z" fill="#aec2ba" stroke="#c7d2bd" stroke-width="1.4"/>
      <path d="M-20 11V-3c0-7 3-11 8-12 6-.4 11 5 11 12v16l-7 2z" fill="#637d80" stroke="#d8dcc6" stroke-width=".9"/>
      <path d="M-20-4 0-6.4V.9L-20 3.3Z" fill="#081c27" stroke="#e3e6cb" stroke-width="1.35"/>
      <path d="M-18-2.3-2-4.1" stroke="currentColor" stroke-width="2.05"/>
      <path d="m-17 5 11-1.3v6.6l-11 1.4z" fill="currentColor" stroke="#52696b" stroke-width=".65"/>
      <path d="m-17 5 5.4 2.9 5.6-4.2" fill="none" stroke="#6f7e76" stroke-width=".8"/>
      <path d="M7 6 23 3M8 13l14-2.8" fill="none" stroke="#9eb1ac" stroke-width=".85"/>
      <path d="M11-.5v-25.8l12-1v7l-9.3 1.2" fill="currentColor" stroke="#d3c7ac" stroke-width="1.1"/>
      <path class="lb-lamp" d="m15-5 7-1.4v4l-7 1.4Z" fill="currentColor" stroke="#243e47" stroke-width=".7"/>
      <circle cx="11" cy="-.5" r="2.2" fill="#e3c186" stroke="#4b6468" stroke-width=".8"/>
    </g>`;
  }

  function filterTile(id) {
    return `<g class="lb-hardware" stroke-linejoin="round">
      <path d="M-19 8 -4 17 21 4 6-4Z" fill="#182f38" stroke="#738991" stroke-width="1.2"/>
      <path d="M-17 8v10l10 5 27-14V0l-13 5-12 7Z" fill="#405a65" stroke="#92a8ac" stroke-width="1.2"/>
      <path d="M-13 9v-22l26-14V-3Z" fill="currentColor" fill-opacity=".48" stroke="#c8e4db" stroke-width="1.7"/>
      <path d="M-10 4v-15L9-21M-7-1l11-14m-9 20 13-17" fill="none" stroke="#ebf7e8" stroke-width=".9" opacity=".8"/>
      ${bolts(id, [[-10,15],[12,8]])}
    </g>`;
  }

  function block(id) {
    return `<g class="lb-hardware" stroke-linejoin="round">
      <path d="M-26-14 -16-21H22L27-16V14L17 22H-21L-26 17Z" fill="#334954" stroke="#7f979e" stroke-width="1.25"/>
      <path d="M-25-13H16L24-19M16-13v33" fill="none" stroke="#9bb0b1" stroke-width="1"/>
      <path d="M-20-7h31v19h-31Z" fill="#1c3542" stroke="#617b86"/>
      <path d="m-18 8 9-13m-3 15L0-6m-3 16L8-5m-2 15 4-6" fill="none" stroke="#798f95" stroke-width="2.8"/>
      ${bolts(id, [[-20,-10],[11,16]])}
    </g>`;
  }

  function colorMarker(color) {
    const marks = {
      amber: '<circle r="3.8"/>',
      cyan: '<path d="M0-4.7 4.7 0 0 4.7-4.7 0Z"/>',
      rose: '<path d="M0-4.8 4.8 3.6H-4.8Z"/>'
    };
    if (!marks[color]) return "";
    return `<g transform="translate(23 19)" aria-hidden="true">
      <path d="M-5-8H6L8-6V6L6 8H-6L-8 6V-5Z" fill="#18313c" stroke="currentColor" stroke-width="1.25"/>
      <g fill="currentColor">${marks[color]}</g>
    </g>`;
  }

  function isRotatable(tile) {
    return !tile.fixed && (tile.type === "mirror" || tile.type === "splitter");
  }

  function tileBody(tile, id) {
    switch (tile.type) {
      case "source": return source(id, tile);
      case "receiver": return receiver(id);
      case "mirror": return mirror(id, false, tile.fixed);
      case "splitter": return mirror(id, true, tile.fixed);
      case "filter": return filterTile(id);
      case "block": return block(id);
      default: return "";
    }
  }

  // The tracer reports one cell per segment. Join consecutive empty cells so each
  // straight leg gets a single direction mark, including the straight splitter arm.
  function straightRuns(segments, level) {
    const occupied = new Set(level.tiles.map(tile => `${tile.x},${tile.y}`));
    const starts = new Map(), ends = new Set();
    const key = (s, x, y) => [s.color, Math.sign(s.x2 - s.x1), Math.sign(s.y2 - s.y1), x, y].join("/");
    for (const segment of segments) {
      starts.set(key(segment, segment.x1, segment.y1), segment);
      ends.add(key(segment, segment.x2, segment.y2));
    }
    const runs = [];
    for (const first of segments) {
      if (!occupied.has(`${first.x1},${first.y1}`) && ends.has(key(first, first.x1, first.y1))) continue;
      let last = first;
      while (!occupied.has(`${last.x2},${last.y2}`)) {
        const next = starts.get(key(last, last.x2, last.y2));
        if (!next) break;
        last = next;
      }
      runs.push({ ...first, x2: last.x2, y2: last.y2 });
    }
    return runs;
  }

  function directionMarks(runs, grid, level) {
    let markup = "";
    for (const { x1, y1, x2, y2, color } of runs) {
      const startX = grid.x(x1), startY = grid.y(y1);
      const dx = grid.x(x2) - startX, dy = grid.y(y2) - startY;
      const angle = Math.atan2(dy, dx) * 180 / Math.PI;
      const ink = colors[color] || colors.amber;
      const length = Math.hypot(x2 - x1, y2 - y1);
      const exits = x2 < 0 || y2 < 0 || x2 >= (level.width || 8) - .5 || y2 >= (level.height || 5) - .5;
      const positions = length >= 4.6 ? [.32, .74] : length >= 1 && (!exits || length > 1.1) ? [.5] : [];
      const chevron = (fraction, edge) => {
        const d = edge ? "M-11-6-2 0-11 6" : "M-4.8-4 1.7 0-4.8 4";
        return `<g transform="translate(${startX + dx*fraction} ${startY + dy*fraction}) rotate(${angle})" fill="none" stroke-linecap="round" stroke-linejoin="round">
          <path d="${d}" stroke="#263b40" stroke-width="${edge ? 4.5 : 3.6}"/>
          <path d="${d}" stroke="${ink}" stroke-width="${edge ? 2.6 : 1.9}"/>
        </g>`;
      };
      for (const fraction of positions) markup += chevron(fraction, false);
      if (exits) markup += chevron(1, true);
    }
    return markup;
  }

  function mount(container, onRotate) {
    if (typeof container === "string") container = document.querySelector(container);
    const id = "light-board-" + (++instance);
    const svg = svgNode("svg", { viewBox: "0 0 820 496", class: "lb-schematic", role: "group", "aria-label": "光路调度台" });
    container.replaceChildren(svg);
    let currentLevel, grid, rays, tileNodes = [], delivered = false;

    function prepare(level) {
      currentLevel = level;
      grid = coordinates(level);
      svg.innerHTML = definitions(id) + field(level, id, grid);
      rays = svgNode("g", { class: "lb-rays", "clip-path": `url(#${id}-clip)`, "aria-hidden": "true" });
      svg.appendChild(rays);
      const tiles = svgNode("g");
      tileNodes = level.tiles.map((tile, index) => {
        const movable = isRotatable(tile);
        const node = svgNode("g", {
          class: `lb-tile lb-${tile.type}${movable ? " lb-rotatable" : ""}`,
          transform: `translate(${grid.x(tile.x)} ${grid.y(tile.y)})`,
          "data-tile-index": index, role: movable ? "button" : "img"
        });
        const color = colors[tile.color] || colors.amber;
        node.style.color = color;
        if (movable) {
          node.setAttribute("tabindex", "0");
          node.setAttribute("focusable", "true");
        }
        node.innerHTML = `<title></title>
          ${movable ? `<rect class="lb-hit" x="${-grid.dx/2}" y="${-grid.dy/2}" width="${grid.dx}" height="${grid.dy}" fill="transparent"/>
          <path class="lb-focus" d="M-36-23v-11h11m50 0h11v11m0 46v11H25m-50 0h-11V23" fill="none"/>` : ""}
          ${tileBody(tile, id)}${["source", "receiver", "filter"].includes(tile.type) ? colorMarker(tile.color) : ""}`;
        tiles.appendChild(node);
        return node;
      });
      svg.appendChild(tiles);
    }

    function drawRays(segments) {
      const paths = new Map();
      const valid = (segments || []).filter(s =>
        [s.x1, s.y1, s.x2, s.y2].every(Number.isFinite) && (s.x1 !== s.x2 || s.y1 !== s.y2));
      for (const segment of valid) {
        const color = colors[segment.color] || colors.amber;
        const d = `M${grid.x(segment.x1)} ${grid.y(segment.y1)}L${grid.x(segment.x2)} ${grid.y(segment.y2)}`;
        paths.set(color, (paths.get(color) || "") + d);
      }
      let markup = "";
      for (const [color, d] of paths) {
        markup += `<g fill="none" stroke-linejoin="round" stroke-linecap="round">
          <path d="${d}" stroke="${color}" stroke-width="13" opacity=".065"/>
          <path d="${d}" stroke="${color}" stroke-width="7" opacity=".15"/>
          <path d="${d}" stroke="${color}" stroke-width="3.5"/>
          <path d="${d}" stroke="#fff4d5" stroke-width="1.1" opacity=".92"/>
        </g>`;
      }
      rays.innerHTML = markup + directionMarks(straightRuns(valid, currentLevel), grid, currentLevel);
    }

    function updateStrike(node, tile, segments) {
      const strike = node.querySelector(".lb-strike");
      const spot = node.querySelector(".lb-spot");
      const paths = new Map();
      for (const { x1, y1, x2, y2, color } of segments) {
        let dx, dy;
        if (tile.x === x1 && tile.y === y1) { dx = x2 - x1; dy = y2 - y1; }
        else if (tile.x === x2 && tile.y === y2) { dx = x1 - x2; dy = y1 - y2; }
        else continue;
        const ink = colors[color] || colors.amber;
        const arm = `M0 0L${Math.sign(dx) * 26} ${Math.sign(dy) * 26}`;
        paths.set(ink, (paths.get(ink) || "") + arm);
      }
      strike.innerHTML = Array.from(paths, ([ink, d]) => `<path d="${d}" stroke="${ink}" stroke-width="5" opacity=".22"/><path d="${d}" stroke="${ink}" stroke-width="2.6"/>`).join("");
      spot.setAttribute("opacity", paths.size ? "1" : "0");
      spot.setAttribute("fill", paths.keys().next().value || colors.amber);
    }

    function highlight(index) {
      tileNodes.forEach((node, i) => node.classList.toggle("lb-hint", i === index));
    }

    function render(level, rotations, result, opts) {
      opts = opts || {};
      if (level !== currentLevel) prepare(level);
      delivered = Boolean(opts.delivered);
      svg.classList.toggle("lb-delivered", delivered);
      drawRays(result && result.segments);
      const lit = new Set(result && result.lit || []);
      tileNodes.forEach((node, index) => {
        const tile = level.tiles[index];
        const orientation = (tile.fixed ? tile.orientation : rotations?.[index] ?? tile.orientation) === 1;
        const vane = node.querySelector(".lb-vane");
        if (vane) {
          vane.style.transform = `rotate(${orientation ? 45 : -45}deg)`;
          updateStrike(node, tile, result?.segments || []);
        }
        node.classList.toggle("lb-lit", lit.has(index));
        if (isRotatable(tile)) {
          node.setAttribute("aria-disabled", String(delivered));
          node.setAttribute("tabindex", delivered ? "-1" : "0");
        }
        const axis = String.fromCharCode(65 + tile.x) + String(tile.y + 1).padStart(2, "0");
        let label = axis + " " + (names[tile.type] || "设备");
        if (tile.color && colorNames[tile.color]) label += "，" + colorNames[tile.color];
        if (vane) label += orientation ? "，左上至右下" : "，左下至右上";
        if (tile.type === "receiver") label += lit.has(index) ? "，已点亮" : "，待收信";
        if (isRotatable(tile) && !delivered) label += "，点击旋转";
        if (vane && tile.fixed) label += "，固定";
        node.setAttribute("aria-label", label);
        node.querySelector("title").textContent = label;
      });
      highlight(opts.hint);
    }

    function clicked(event) {
      const target = event.target.closest(".lb-rotatable");
      if (target && !delivered && typeof onRotate === "function") onRotate(Number(target.dataset.tileIndex));
    }

    function keyDown(event) {
      const target = event.target.closest(".lb-rotatable");
      if (!target || delivered) return;
      if (event.key === "Enter" || event.key === " " || event.key === "Spacebar") {
        event.preventDefault();
        if (!event.repeat && typeof onRotate === "function") onRotate(Number(target.dataset.tileIndex));
        return;
      }
      const offset = { ArrowUp: [0,-1], ArrowDown: [0,1], ArrowLeft: [-1,0], ArrowRight: [1,0] }[event.key];
      if (!offset) return;
      event.preventDefault();
      const origin = currentLevel.tiles[Number(target.dataset.tileIndex)];
      let best = Infinity, next = null;
      currentLevel.tiles.forEach((tile, i) => {
        if (!isRotatable(tile)) return;
        const dx = tile.x - origin.x, dy = tile.y - origin.y;
        const forward = dx * offset[0] + dy * offset[1];
        if (forward <= 0) return;
        const distance = 2 * Math.abs(dx * offset[1] - dy * offset[0]) + Math.hypot(dx, dy);
        if (distance < best) { best = distance; next = tileNodes[i]; }
      });
      if (next) next.focus();
    }

    svg.addEventListener("click", clicked);
    svg.addEventListener("keydown", keyDown);
    return { render, highlight, destroy() {
      svg.removeEventListener("click", clicked);
      svg.removeEventListener("keydown", keyDown);
      svg.remove();
    } };
  }

  window.LightBoard = { mount };
})();
