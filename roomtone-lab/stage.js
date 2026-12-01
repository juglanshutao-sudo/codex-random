/* An orthographic cutaway. All floor geometry, including the drag inverse, is in metres. */
(() => {
  "use strict";

  const presets = {
    studio: { width: 6, depth: 4, height: 1.65, floor: "#ead9a5", front: "#c4ad78", end: "#d6bf8a",
      rear: "#f2dfaa", side: "#dfc58b", cap: "#f6e7bb", panel: "#d7b971", shadow: "#a18a55", line: "#756846" },
    hall: { width: 14, depth: 10, height: 3.25, floor: "#e8caa2", front: "#b9916c", end: "#d1ac80",
      rear: "#e3b786", side: "#cf9d6c", cap: "#efd2a7", panel: "#efc99a", shadow: "#a37752", line: "#77604b" },
    gallery: { width: 24, depth: 9, height: 3.65, floor: "#d6dbd7", front: "#a8b2af", end: "#bbc4be",
      rear: "#d2d8d4", side: "#b7c2be", cap: "#e4e8e2", panel: "#e1e4de", shadow: "#96a39e", line: "#687773" }
  };
  const finishes = { felt: "studio", wood: "hall", stone: "gallery" };
  const edges = "#625d4e";
  const sourceInk = "#b84e2d";
  const listenerInk = "#235952";
  const tau = Math.PI * 2;
  const clamp = (n, a, b) => Math.min(b, Math.max(a, n));

  function line(c, points, color, weight = 1, dash = []) {
    c.beginPath();
    points.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
    c.strokeStyle = color;
    c.lineWidth = weight;
    c.setLineDash(dash);
    c.stroke();
    c.setLineDash([]);
  }

  function face(c, points, fill, outline, weight = 1) {
    c.beginPath();
    points.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
    c.closePath();
    c.fillStyle = fill;
    c.fill();
    if (outline) {
      c.strokeStyle = outline;
      c.lineWidth = weight;
      c.stroke();
    }
  }

  function oval(c, x, y, rx, ry, fill, outline, weight = 1) {
    c.beginPath();
    c.ellipse(x, y, rx, ry, 0, 0, tau);
    if (fill) { c.fillStyle = fill; c.fill(); }
    if (outline) { c.lineWidth = weight; c.strokeStyle = outline; c.stroke(); }
  }

  function projection(width, height, scene, preset, mini) {
    const w = scene.width, d = scene.depth, h = preset.height;
    const thickness = Math.min(w, d) * 0.028;
    const left = -thickness * 1.08;
    const right = 1.08 * w + 0.82 * (d + thickness);
    const top = -0.41 * (d + thickness) - 0.90 * h - thickness * 0.23;
    const bottom = 0.25 * w + thickness * 0.96;
    const compact = width < 470;
    const padX = mini ? Math.min(width * 0.07, 12) : compact ? 20 : 43;
    const topPad = mini ? height * 0.09 : compact ? 16 : 19;
    const bottomPad = mini ? height * 0.09 : compact ? 32 : 34;
    const sy = Math.min((height - topPad - bottomPad) / (bottom - top), (width - padX * 2) / (right - left) * (compact && !mini ? 1.38 : 1.13));
    const sx = Math.min((width - padX * 2) / (right - left), sy * (mini ? 1.15 : 1.16));
    const cx = (width - (right - left) * sx) / 2 - left * sx;
    const cy = topPad + (height - bottomPad - topPad - (bottom - top) * sy) / 2 - top * sy;
    const project = (x, y, z = 0) => [cx + sx * (1.08 * x + 0.82 * y), cy + sy * (0.25 * x - 0.41 * y - 0.90 * z)];
    const inverse = (px, py) => {
      const a = (px - cx) / sx, b = (py - cy) / sy;
      const det = 1.08 * -0.41 - 0.82 * 0.25;
      return { x: (-0.41 * a - 0.82 * b) / det, y: (-0.25 * a + 1.08 * b) / det };
    };
    return { p: project, inverse, w, d, h, t: thickness, sx, sy };
  }

  function floor(c, geo, mat, type, mini) {
    const { p, w, d, t } = geo;
    const outline = mini ? 0.65 : 1.10;
    const slab = t * 1.03;
    const corners = [p(-t, 0), p(w, 0), p(w, d + t), p(-t, d + t)];
    c.save();
    c.translate(0, mini ? 1.8 : 4);
    c.shadowColor = "rgba(54,55,37,.19)";
    c.shadowBlur = mini ? 3 : 9;
    c.shadowOffsetY = mini ? 1 : 3;
    face(c, corners.map(([x, y]) => [x, y + geo.sy * slab * 0.90]), "rgba(72,63,46,.14)");
    c.restore();

    face(c, [p(-t, 0), p(w, 0), p(w, 0, -slab), p(-t, 0, -slab)], mat.front, edges, outline);
    face(c, [p(w, 0), p(w, d + t), p(w, d + t, -slab), p(w, 0, -slab)], mat.end, edges, outline);
    if (!mini) {
      for (let x = 0; x < w - t * 0.5; x += t * 0.56) {
        line(c, [p(x, 0, -slab * 0.9), p(x + t * 0.44, 0, -slab * 0.16)], "rgba(68,58,41,.34)", 0.55);
      }
      for (let y = 0; y < d; y += t * 0.70) {
        line(c, [p(w, y, -slab * 0.88), p(w, y + t * 0.37, -slab * 0.15)], "rgba(68,58,41,.25)", 0.5);
      }
    }
    face(c, corners, mat.floor, edges, outline);
    const quad = (x1, y1, x2, y2) => [p(x1, y1), p(x2, y1), p(x2, y2), p(x1, y2)];

    if (type === "hall") {
      const rows = mini ? 8 : 21;
      const plank = d / rows, length = w / 4.1;
      const wood = ["#e8caa2", "#ecd1ae", "#e5c49a", "#e9cba5", "#ebcfaa", "#e6c69d"];
      for (let j = 0; j < rows; j++) {
        const y = j * plank;
        for (let i = -1; i * length < w; i++) {
          const start = (i + (j * 3 % 7) / 7) * length;
          const x1 = Math.max(0, start), x2 = Math.min(w, start + length);
          if (x2 <= x1) continue;
          face(c, quad(x1, y, x2, y + plank), wood[(i + 1 + j * 5) % wood.length]);
          if (!mini && x1 > 0) line(c, [p(x1, y), p(x1, y + plank)], "rgba(92,73,49,.36)", 0.6);
          if (!mini && (j + i + 1) % 3 === 0) {
            line(c, [p(x1 + (x2 - x1) * 0.12, y + plank * 0.48), p(x1 + (x2 - x1) * 0.55, y + plank * 0.51), p(x1 + (x2 - x1) * 0.81, y + plank * 0.47)], "rgba(126,96,60,.21)", 0.52);
          }
        }
        line(c, [p(0, y), p(w, y)], "rgba(105,82,54,.43)", mini ? 0.4 : 0.64);
      }
      if (!mini) for (let x = 1; x < w; x++) line(c, [p(x, 0), p(x, d)], "rgba(80,78,61,.16)", 0.55, [1.1, 3.0]);
    } else {
      const cell = type === "gallery" ? 2 : 1;
      for (let y = 0; y < d; y += cell) {
        for (let x = 0; x < w; x += cell) {
          if ((x / cell + y / cell * 3) % 4 === 0) face(c, quad(x, y, Math.min(w, x + cell), Math.min(d, y + cell)), type === "gallery" ? "#dfe2dc" : "#efdfb2");
        }
      }
      for (let x = cell; x < w; x += cell) line(c, [p(x, 0), p(x, d)], mat.shadow, mini ? 0.38 : 0.62);
      for (let y = cell; y < d; y += cell) line(c, [p(0, y), p(w, y)], mat.shadow, mini ? 0.38 : 0.62);
      if (!mini && type === "studio") {
        for (let x = 0.5; x < w; x += 1) line(c, [p(x, 0), p(x, d)], "rgba(135,118,74,.3)", 0.5, [1.1, 3]);
        for (let y = 0.5; y < d; y += 1) line(c, [p(0, y), p(w, y)], "rgba(135,118,74,.3)", 0.5, [1.1, 3]);
      }
    }

    // A narrow contact shadow where the two walls actually meet the floor.
    face(c, [p(0, 0), p(t * 1.52, 0), p(t * 1.52, d - t * 1.0), p(w, d - t * 1.0), p(w, d), p(0, d)], "rgba(70,56,39,.13)");
    line(c, [p(-t, 0), p(w, 0), p(w, d + t)], edges, outline);
  }

  function wall(c, geo, type, finish, back, mini) {
    const { p, w, d, h, t } = geo;
    const mat = presets[finish], len = back ? w : d;
    const point = (s, z, relief = 0) => back ? p(s, d - relief, z) : p(relief, s, z);
    const panel = (a, b, low, high, relief = 0) => [point(a, low, relief), point(b, low, relief), point(b, high, relief), point(a, high, relief)];
    const outline = mini ? 0.6 : 1.05;
    function surface(a, b, low, high, relief, bay) {
      if (finish === "gallery") {
        if (!mini) {
          const split = a + (b - a) * 0.64;
          line(c, [point(split, low, relief), point(split, high, relief)], "#aab7ac", 0.75);
        }
        return;
      }
      const innerLow = low + h * 0.045, innerHigh = high - h * 0.045;
      const ribs = mini ? 4 : (finish === "hall" ? 12 : 9);
      for (let j = 1; j < ribs; j++) {
        const s = a + (b - a) * j / ribs;
        if (finish === "hall") {
          line(c, [point(s, innerLow, relief), point(s, innerHigh, relief)], j % 3 === 0 ? "#97714f" : "#af875f", mini ? 0.46 : 0.75);
          if (!mini) line(c, [point(s + bay * 0.013, innerLow, relief), point(s + bay * 0.013, innerHigh, relief)], "#f6d8b0", 0.75);
        } else {
          const z = low + (high - low) * j / ribs;
          line(c, [point(a + bay * 0.045, z, relief), point(b - bay * 0.045, z, relief)], mat.shadow, mini ? 0.45 : 0.85);
        }
      }
      if (!mini) {
        line(c, [point(a + bay * 0.03, innerLow, relief), point(b - bay * 0.03, innerLow, relief)], mat.shadow, 0.55);
        line(c, [point(a + bay * 0.03, innerHigh, relief), point(b - bay * 0.03, innerHigh, relief)], mat.cap, 0.75);
      }
    }

    face(c, panel(0, len, 0, h), back ? mat.rear : mat.side, edges, outline);
    if (type === "gallery") {
      const courses = 4, blocks = back ? 9 : 5;
      for (let row = 0; row < courses; row++) {
        const low = row * h / courses, high = (row + 1) * h / courses;
        for (let col = -1; col < blocks; col++) {
          const a = Math.max(0, (col + (row % 2) * 0.50) * len / blocks);
          const b = Math.min(len, (col + 1 + (row % 2) * 0.50) * len / blocks);
          if (b <= a) continue;
          if ((row + col + 2) % 4 === 0) face(c, panel(a, b, low, high), finish === "gallery" ? (back ? "#dce0d9" : "#bdc8c1") : mat.panel);
          if (a > 0) line(c, [point(a, low), point(a, high)], mat.shadow, mini ? 0.4 : 0.70);
        }
        if (row) line(c, [point(0, low), point(len, low)], mat.shadow, mini ? 0.4 : 0.72);
      }
      const bays = back ? 4 : 2;
      for (let i = 0; i < bays; i++) {
        const a = (i + 0.20) * len / bays, b = (i + 0.78) * len / bays;
        face(c, panel(a, b, h * 0.23, h * 0.75, t * 0.20), mat.shadow, mat.line, mini ? 0.42 : 0.80);
        const fill = finish === "gallery" ? (back ? "#e8ebe5" : "#d9dfd8") : (back ? mat.panel : mat.rear);
        face(c, panel(a, b, h * 0.26, h * 0.78, t * 0.42), fill, mat.line, mini ? 0.44 : 0.72);
        surface(a, b, h * 0.26, h * 0.78, t * 0.42, len / bays);
      }
    } else {
      const bays = type === "hall" ? (back ? 5 : 3) : (back ? 3 : 2);
      const bay = len / bays, low = h * 0.205, high = h * 0.84;
      // The ground rail and wainscot sit behind the raised acoustic cassettes.
      face(c, panel(0, len, 0, h * 0.125), mat.shadow);
      line(c, [point(0, h * 0.125), point(len, h * 0.125)], mat.cap, mini ? 0.55 : 1.20);
      for (let i = 0; i < bays; i++) {
        const a = (i + 0.07) * bay, b = (i + 0.93) * bay;
        if (i > 0) line(c, [point(i * bay, h * 0.13), point(i * bay, h)], mat.line, mini ? 0.48 : 0.8);
        const relief = t * (type === "hall" ? 0.80 : 0.55);
        face(c, panel(a, b, low - h * 0.035, high - h * 0.035), mat.shadow);
        face(c, [point(b, low), point(b, high), point(b, high, relief), point(b, low, relief)], mat.shadow, mat.line, mini ? 0.4 : 0.6);
        face(c, panel(a, b, low, high, relief), back ? mat.panel : mat.rear, mat.line, mini ? 0.48 : 0.82);
        face(c, [point(a, high), point(b, high), point(b, high, relief), point(a, high, relief)], mat.cap, mat.line, mini ? 0.35 : 0.57);
        surface(a, b, low, high, relief, bay);
      }
      line(c, [point(0, h * 0.93), point(len, h * 0.93)], mat.line, mini ? 0.44 : 0.68);
    }
    line(c, [point(0, 0), point(len, 0)], mat.line, outline);
  }

  function wallCaps(c, geo, mat, mini) {
    const { p, w, d, h, t } = geo, weight = mini ? 0.62 : 1.08;
    face(c, [p(-t, 0), p(0, 0), p(0, 0, h), p(-t, 0, h)], mat.end, edges, weight);
    face(c, [p(w, d), p(w, d + t), p(w, d + t, h), p(w, d, h)], mat.front, edges, weight);
    face(c, [p(-t, 0, h), p(0, 0, h), p(0, d, h), p(w, d, h), p(w, d + t, h), p(-t, d + t, h)], mat.cap, edges, weight);
    if (!mini) {
      for (let z = t * 0.48; z < h - t * 0.48; z += t * 0.7) {
        line(c, [p(-t, 0, z + t * 0.5), p(0, 0, z)], mat.shadow, 0.55);
        line(c, [p(w, d, z), p(w, d + t, z + t * 0.46)], mat.shadow, 0.55);
      }
      line(c, [p(-t * 0.55, 0, h), p(-t * 0.55, d + t * 0.52, h), p(w, d + t * 0.52, h)], mat.shadow, 0.60);
    }
  }

  function architecture(c, geo, mat, type, mini, finish = type) {
    floor(c, geo, mat, type, mini);
    wall(c, geo, type, finish, true, mini);
    wall(c, geo, type, finish, false, mini);
    wallCaps(c, geo, mat, mini);
  }

  function dimension(c, a, b, label, offset, compact) {
    const dx = b[0] - a[0], dy = b[1] - a[1], length = Math.hypot(dx, dy);
    const nx = -dy / length, ny = dx / length;
    const shift = (p, n) => [p[0] + n * nx, p[1] + n * ny];
    const start = shift(a, offset), end = shift(b, offset);
    line(c, [shift(a, 2), shift(a, offset + 5)], "#96978a", 0.75);
    line(c, [shift(b, 2), shift(b, offset + 5)], "#96978a", 0.75);
    const font = compact ? 9 : 10;
    c.font = font + "px ui-monospace, 'Courier New', monospace";
    const gap = c.measureText(label).width * 0.54 + 3;
    const mx = (start[0] + end[0]) * 0.5, my = (start[1] + end[1]) * 0.5;
    const ux = dx / length, uy = dy / length;
    line(c, [start, [mx - ux * gap, my - uy * gap]], "#8b8f81", 0.75);
    line(c, [[mx + ux * gap, my + uy * gap], end], "#8b8f81", 0.75);
    for (const pt of [start, end]) line(c, [[pt[0] - 2.5, pt[1] + 2.8], [pt[0] + 2.5, pt[1] - 2.8]], "#71786c", 0.83);
    c.save();
    c.translate(mx, my); c.rotate(Math.atan2(dy, dx));
    c.textAlign = "center"; c.textBaseline = "middle"; c.fillStyle = "#626c61";
    c.fillText(label, 0, 0);
    c.restore();
  }

  function pathArrow(c, a, b, color) {
    const dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy);
    if (len < 35) return;
    const ux = dx / len, uy = dy / len, x = a[0] + dx * 0.55, y = a[1] + dy * 0.55;
    face(c, [[x + ux * 4.4, y + uy * 4.4], [x - ux * 3.3 - uy * 2.8, y - uy * 3.3 + ux * 2.8], [x - ux * 3.3 + uy * 2.8, y - uy * 3.3 - ux * 2.8]], color);
  }

  function paths(c, geo, scene, opts, compact) {
    const p = ({ x, y }) => geo.p(x, y);
    const s = p(scene.source), l = p(scene.listener);
    const reflected = opts.showPaths && (opts.paths || []).find(path => path.wall === opts.activeWall && path.bounce);
    if (reflected) {
      const b = p(reflected.bounce);
      line(c, [s, b, l], "rgba(255,247,221,.78)", compact ? 3.2 : 4.4);
      line(c, [s, b, l], sourceInk, compact ? 1.45 : 1.85, [6, 3]);
      pathArrow(c, b, l, sourceInk);
      const r = compact ? 4.0 : 4.3;
      face(c, [[b[0], b[1] - r], [b[0] + r, b[1]], [b[0], b[1] + r], [b[0] - r, b[1]]], "#fff6df", "#8c3a22", 1.7);
    }
    line(c, [s, l], "rgba(255,249,226,.85)", compact ? 3.1 : 4);
    line(c, [s, l], listenerInk, compact ? 1.7 : 2.05, [1.1, 4]);
    pathArrow(c, s, l, listenerInk);
  }

  function glyph(c, role) {
    c.strokeStyle = "#fff7e6"; c.fillStyle = "#fff7e6"; c.lineWidth = 1.4;
    if (role === "source") {
      face(c, [[-5, -1.7], [-2.5, -1.7], [0.2, -4], [0.2, 4], [-2.5, 1.7], [-5, 1.7]], "#fff7e6");
      c.beginPath(); c.arc(0.1, 0, 3.0, -0.85, 0.85); c.stroke();
      c.beginPath(); c.arc(0.1, 0, 5.4, -0.85, 0.85); c.stroke();
    } else {
      c.beginPath(); c.arc(0, 0.2, 4.8, Math.PI, tau); c.stroke();
      line(c, [[-4.8, -0.1], [-4.8, 2.7], [-3.0, 3.6], [-3.0, 0.6]], "#fff7e6", 1.65);
      line(c, [[4.8, -0.1], [4.8, 2.7], [3.0, 3.6], [3.0, 0.6]], "#fff7e6", 1.65);
    }
  }

  function marker(c, role, point, k, active, labelLeft) {
    const [x, y] = point, src = role === "source", color = src ? sourceInk : listenerInk;
    const dark = src ? "#86412d" : "#24483f", cap = src ? "#de7850" : "#4d8073";
    c.save(); c.translate(x, y); c.scale(k, k);
    oval(c, 4.5, 1.7, 15, 5.2, "rgba(68,57,36,.13)");
    if (active) oval(c, 0, 0, 16.2, 6.3, null, color, 1.0);
    oval(c, 0, -0.5, 8.6, 3.3, dark);
    oval(c, 0, -1.8, 8.6, 3.2, cap, dark, 0.75);
    face(c, [[-2.3, -2], [2.3, -2], [2.3, -13.8], [-2.3, -13.8]], color, dark, 0.78);
    line(c, [[-1.1, -2.7], [-1.1, -12]], cap, 0.8);
    oval(c, 1.4, -21.0, 10.4, 10.8, dark);
    oval(c, 0, -22.2, 10.3, 10.7, color, dark, 0.85);
    c.save(); c.translate(0, -22.3); glyph(c, role); c.restore();

    const label = src ? "声源" : "听者";
    c.font = "600 11px system-ui, sans-serif";
    c.textBaseline = "middle";
    const width = Math.ceil(c.measureText(label).width) + 11;
    const start = labelLeft ? -14 - width : 14;
    face(c, [[start, -30.0], [start + width, -30.0], [start + width, -14.2], [start, -14.2]], "#f7f3e7", src ? "#c88567" : "#7d9d8e", 0.70);
    c.textAlign = "center"; c.fillStyle = dark;
    c.fillText(label, start + width / 2, -21.6);
    c.restore();
  }

  function style() {
    if (document.getElementById("room-stage-styles")) return;
    const tag = document.createElement("style");
    tag.id = "room-stage-styles";
    tag.textContent = `
      .room-stage-view { position:relative; isolation:isolate; }
      .room-stage-view > .room-stage-drawing { position:absolute; inset:0; display:block; width:100%; height:100%; pointer-events:none; }
      .room-stage-view > button.room-stage-handle {
        position:absolute; z-index:1; height:46px; width:44px; min-width:0; min-height:0;
        transform:translate(-50%,-84%); touch-action:none; cursor:grab; user-select:none;
        background:transparent; color:transparent; border:0; padding:0; margin:0;
        border-radius:45%; box-shadow:none; transition:none; -webkit-tap-highlight-color:transparent;
      }
      .room-stage-view > button.room-stage-handle:focus-visible { outline:2px solid #245e53; outline-offset:2px; }
      .room-stage-view > button.room-stage-handle:active { cursor:grabbing; }
      .room-stage-view > button.room-stage-handle[data-selected="true"] { z-index:2; }
    `;
    document.head.appendChild(tag);
  }

  function mount(host, { onMove, onSelect }) {
    style();
    host.classList.add("room-stage-view");
    const drawing = document.createElement("canvas");
    drawing.className = "room-stage-drawing";
    drawing.setAttribute("aria-hidden", "true");
    host.appendChild(drawing);
    const ctx = drawing.getContext("2d");
    const handles = {};
    let scene, opts, geo, drag = null, animation = 0, pulseStart = null;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const clock = () => performance.now();

    function redraw() {
      if (!scene) return;
      const width = host.clientWidth, height = host.clientHeight;
      if (width < 1 || height < 1) return;
      const ratio = Math.min(window.devicePixelRatio || 1, 3);
      const pixelW = Math.round(width * ratio), pixelH = Math.round(height * ratio);
      if (drawing.width !== pixelW || drawing.height !== pixelH) { drawing.width = pixelW; drawing.height = pixelH; }
      ctx.setTransform(pixelW / width, 0, 0, pixelH / height, 0, 0);
      ctx.clearRect(0, 0, width, height);
      ctx.lineJoin = "round"; ctx.lineCap = "round";
      const type = Object.hasOwn(presets, opts.preset) ? opts.preset : "hall", mat = presets[type];
      geo = projection(width, height, scene, mat, false);
      architecture(ctx, geo, mat, type, false, finishes[opts.material] || type);
      const { p, w, d, t } = geo, compact = width < 470;
      const offset = compact ? 12 : 16;
      dimension(ctx, p(0, 0, -t), p(w, 0, -t), w + " m", offset, compact);
      dimension(ctx, p(w, 0, -t), p(w, d, -t), d + " m", offset, compact);
      paths(ctx, geo, scene, opts, compact);
      if (pulseStart !== null) {
        const age = (clock() - pulseStart) / 1050;
        if (age < 1 && !reduceMotion.matches) {
          const { x, y } = scene.source;
          // Clip the wavefront to the plan, including when a pin sits on a wall.
          ctx.save(); ctx.beginPath();
          [p(0, 0), p(w, 0), p(w, d), p(0, d)].forEach(([px, py], i) => i ? ctx.lineTo(px, py) : ctx.moveTo(px, py));
          ctx.closePath(); ctx.clip();
          for (const lag of [0, 0.16, 0.32]) {
            const phase = age - lag;
            if (phase < 0) continue;
            const radius = phase * Math.max(w, d) * 0.78;
            const ring = Array.from({ length: 81 }, (_, i) => p(x + Math.cos(i * tau / 80) * radius, y + Math.sin(i * tau / 80) * radius));
            line(ctx, ring, "rgba(180,79,42," + (0.60 * (1 - phase)) + ")", 1.3);
          }
          ctx.restore();
        } else pulseStart = null;
      }
      const k = compact ? 1.03 : 1.10;
      const positions = {};
      for (const role of ["source", "listener"]) {
        const pt = p(scene[role].x, scene[role].y), handle = handles[role];
        positions[role] = pt;
        handle.style.left = pt[0] + "px"; handle.style.top = pt[1] + "px";
        handle.dataset.selected = String(role === opts.selected);
        handle.setAttribute("aria-pressed", String(role === opts.selected));
        handle.title = (role === "source" ? "声源" : "听者") + " · " + scene[role].x.toFixed(1) + ", " + scene[role].y.toFixed(1) + " m";
      }
      const roles = ["source", "listener"].sort((a, b) => positions[a][1] - positions[b][1]);
      for (const role of roles) {
        const pos = positions[role], other = positions[role === "source" ? "listener" : "source"];
        // Labels face away from each other to stay readable for adjacent handles.
        let leftLabel = pos[0] === other[0] ? role === "source" : pos[0] < other[0];
        if (pos[0] < 56 * k) leftLabel = false;
        if (pos[0] > width - 56 * k) leftLabel = true;
        marker(ctx, role, pos, k, role === opts.selected, leftLabel);
      }
    }

    function pointFromEvent(e) {
      const rect = drawing.getBoundingClientRect();
      return geo.inverse((e.clientX - rect.left) * host.clientWidth / rect.width, (e.clientY - rect.top) * host.clientHeight / rect.height);
    }

    function move(role, x, y) {
      onMove(role, { x: +clamp(x, 0, scene.width).toFixed(3), y: +clamp(y, 0, scene.depth).toFixed(3) });
    }

    for (const [role, name] of [["source", "声源位置"], ["listener", "听者位置"]]) {
      const handle = document.createElement("button");
      handle.type = "button";
      handle.className = "room-stage-handle";
      handle.dataset.role = role;
      handle.setAttribute("aria-label", name);
      handle.setAttribute("aria-keyshortcuts", "ArrowUp ArrowDown ArrowLeft ArrowRight");
      host.appendChild(handle);
      handles[role] = handle;
      handle.addEventListener("pointerdown", e => {
        if (drag || e.button !== 0 || !geo) return;
        const pt = pointFromEvent(e);
        drag = { id: e.pointerId, role, dx: scene[role].x - pt.x, dy: scene[role].y - pt.y };
        handle.setPointerCapture(e.pointerId);
        if (opts.selected !== role) onSelect(role);
      });
      handle.addEventListener("pointermove", e => {
        if (!drag || drag.id !== e.pointerId || drag.role !== role) return;
        const pt = pointFromEvent(e);
        move(role, pt.x + drag.dx, pt.y + drag.dy);
      });
      const end = e => { if (drag && drag.id === e.pointerId) drag = null; };
      handle.addEventListener("pointerup", end);
      handle.addEventListener("pointercancel", end);
      handle.addEventListener("lostpointercapture", end);
      handle.addEventListener("click", e => {
        if (e.detail === 0 && opts.selected !== role) onSelect(role);
      });
      handle.addEventListener("keydown", e => {
        if (!scene) return;
        const deltas = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowDown: [0, -1], ArrowUp: [0, 1] };
        const delta = deltas[e.key];
        if (!delta) return;
        e.preventDefault();
        if (opts.selected !== role) onSelect(role);
        const step = e.shiftKey ? 1 : 0.1;
        move(role, scene[role].x + step * delta[0], scene[role].y + step * delta[1]);
      });
    }

    if ("ResizeObserver" in window) new ResizeObserver(redraw).observe(host);
    window.addEventListener("resize", redraw);
    if (document.fonts) document.fonts.ready.then(redraw);
    function frame() {
      redraw();
      animation = pulseStart === null ? 0 : requestAnimationFrame(frame);
    }
    return {
      update(nextScene, nextOpts) { scene = nextScene; opts = nextOpts; redraw(); },
      pulse() {
        if (reduceMotion.matches || !scene) return;
        pulseStart = clock();
        if (!animation) animation = requestAnimationFrame(frame);
      }
    };
  }

  function thumbnail(canvas, preset) {
    const mat = presets[preset];
    if (!mat) return;
    const c = canvas.getContext("2d"), width = canvas.width, height = canvas.height;
    if (!width || !height) return;
    // Use logical pixels for line weights at any supplied backing resolution.
    const scale = Math.min(width / 124, height / 68);
    const w = width / scale, h = height / scale;
    c.save(); c.scale(scale, scale);
    c.fillStyle = "#f2f1e7"; c.fillRect(0, 0, w, h);
    c.lineCap = "round"; c.lineJoin = "round";
    const geo = projection(w, h, mat, mat, true);
    architecture(c, geo, mat, preset, true);
    c.restore();
  }

  globalThis.RoomStage = { mount, thumbnail };
})();
