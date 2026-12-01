"use strict";
const G = MirrorGeometry,
  M = CutMotif,
  $ = (id) => document.getElementById(id);
const inks = {
  pelagic: {
    name: "Pelagic",
    paper: "#123a3b",
    body: "#ed977a",
    fin: "#b6d8a6",
    tail: "#e4bc77",
    light: "#faddac",
    eye: "#f8ebbd",
  },
  persimmon: {
    name: "Persimmon",
    paper: "#4b2830",
    body: "#f4ad54",
    fin: "#fedab6",
    tail: "#e88379",
    light: "#ffdeb3",
    eye: "#fff2cb",
  },
  indigo: {
    name: "Indigo",
    paper: "#24354b",
    body: "#cfb9db",
    fin: "#b9dcd7",
    tail: "#e1ad9f",
    light: "#e7dae9",
    eye: "#faf0d9",
  },
};
const cleanOffsets = () => [
  [0, 0],
  [0, 0],
  [0, 0],
];
let state = {
  format: "mirror-disk",
  version: 1,
  sides: 5,
  depth: 4,
  ink: "pelagic",
  guides: false,
  offsets: cleanOffsets(),
  fish: true,
  strokes: [],
};
const cache = new Map(),
  raw = [M.samples(2), M.samples(3), M.samples(6)];
const fmt = (n) => (100 * n).toFixed(2);
function path(points) {
  return "M" + points.map(([x, y]) => fmt(x) + " " + fmt(y)).join("L") + "Z";
}
function active(v) {
  return String(v);
}
let statusTimer;
function report(message) {
  clearTimeout(statusTimer);
  $("status").textContent = message;
  statusTimer = setTimeout(() => {
    $("status").textContent = "";
  }, 9000);
}
function shapes() {
  return raw.map((level) =>
    level.map((p) => ({
      ink: p.ink,
      points: p.points.map((pt) => M.deform(pt, state.offsets)),
    })),
  );
}
function chamberSide(o, sides) {
  const m = o.mirrors[0],
    dist = Math.hypot(m.x, m.y);
  const vertex =
    dist * Math.cos(Math.PI / sides) -
    Math.sqrt((dist * Math.cos(Math.PI / sides)) ** 2 - 1);
  const vertices = Array.from({ length: sides }, (_, n) => {
    const angle = (n * 2 * Math.PI) / sides - Math.PI / 2;
    return [vertex * Math.cos(angle), vertex * Math.sin(angle)];
  });
  return o.mirrors.flatMap((mirror, i) => {
    const first = vertices[i],
      last = vertices[(i + 1) % sides];
    const start = Math.atan2(first[1] - mirror.y, first[0] - mirror.x);
    let delta = Math.atan2(last[1] - mirror.y, last[0] - mirror.x) - start;
    delta = Math.atan2(Math.sin(delta), Math.cos(delta));
    return Array.from({ length: 9 }, (_, j) => {
      const theta = start + (delta * j) / 9;
      return [
        mirror.x + mirror.radius * Math.cos(theta),
        mirror.y + mirror.radius * Math.sin(theta),
      ];
    });
  });
}
function fishColor(palette, role, parity) {
  if (role === "ink") return palette.paper;
  if (parity && role === "body") return palette.fin;
  if (parity && role === "fin") return palette.body;
  return palette[role];
}
let artwork = "",
  lastOrbit,
  trace = false,
  traceIndex = 1;
function render() {
  const key = state.sides + "-" + state.depth;
  if (!cache.has(key)) cache.set(key, G.orbit(state.sides, state.depth));
  const o = cache.get(key),
    palette = inks[state.ink],
    levels = shapes();
  lastOrbit = o;
  const marks = state.strokes.map((s) => ({
    ink: s.ink,
    points: M.outline(s.points),
  }));
  const outlines = state.guides ? chamberSide(o, state.sides) : [];
  const body = ['<circle r="100" fill="' + palette.paper + '"/>'];
  for (const tile of o.visible) {
    const [cx, cy] = tile.center,
      scale = 1 - cx * cx - cy * cy;
    const size = scale * o.inradius;
    if (outlines.length)
      body.push(
        '<path d="' +
          path(outlines.map((p) => G.point(tile.t, p))) +
          '" fill="none" stroke="' +
          palette.light +
          '" stroke-opacity=".44" stroke-width=".23"/>',
      );
    const parts = levels[size > 0.2 ? 2 : size > 0.058 ? 1 : 0];
    const max = size > 0.065 ? parts.length : size > 0.024 ? 8 : 5;
    for (const part of [...(state.fish ? parts.slice(0, max) : []), ...marks]) {
      const points = part.points.map(([x, y]) =>
        G.point(tile.t, [x * o.inradius * 0.96, y * o.inradius * 0.96]),
      );
      body.push(
        '<path fill="' +
          fishColor(palette, part.ink, tile.depth % 2) +
          '" d="' +
          path(points) +
          '"/>',
      );
    }
  }
  body.push(
    '<circle r="101.2" fill="none" stroke="' +
      palette.paper +
      '" stroke-width=".36"/>',
  );
  artwork = body.join("");
  $("drawing").innerHTML = artwork;
  $("drawing").setAttribute(
    "aria-label",
    o.visible.length +
      " motif impressions in a " +
      state.sides +
      "-mirror Poincaré disk.",
  );
  const hasMotif = state.fish || state.strokes.length > 0;
  $("traceToggle").disabled = !hasMotif;
  if (!hasMotif) {
    trace = false;
    $("traceToggle").setAttribute("aria-pressed", "false");
  }
  showTrace();
  $("count").textContent = (hasMotif ? o.visible.length : 0).toLocaleString();
  $("sheet-title").textContent = state.fish
    ? "Shoal in a disk"
    : "Study in a disk";
  $("plateRef").textContent = "MD / 0" + state.sides;
  $("depth").value = state.depth;
  $("depthVal").textContent = String(state.depth).padStart(2, "0");
  $("guides").checked = state.guides;
  $("systems")
    .querySelectorAll("button")
    .forEach((b) =>
      b.setAttribute("aria-pressed", active(+b.dataset.sides === state.sides)),
    );
  $("palettes")
    .querySelectorAll("button")
    .forEach((b) => {
      const selected = b.dataset.ink === state.ink;
      b.setAttribute("aria-pressed", active(selected));
      b.querySelector(".tick").textContent = selected ? "✓" : "";
    });
}
for (const sides of [5, 6, 7]) {
  const button = document.createElement("button");
  const poly = Array.from({ length: sides }, (_, i) => {
    const a = (i * 2 * Math.PI) / sides - Math.PI / 2;
    return [12 + 9 * Math.cos(a), 12 + 9 * Math.sin(a)].join(",");
  }).join(" ");
  button.innerHTML =
    '<svg aria-hidden="true" viewBox="0 0 24 24"><polygon points="' +
    poly +
    '"/></svg>' +
    sides;
  button.dataset.sides = sides;
  button.setAttribute("aria-label", sides + " mirrors");
  button.onclick = () => {
    state.sides = sides;
    render();
  };
  $("systems").append(button);
}
for (const [key, p] of Object.entries(inks)) {
  const b = document.createElement("button");
  b.className = "palette";
  b.dataset.ink = key;
  b.innerHTML =
    '<span class="swatches" aria-hidden="true">' +
    [p.paper, p.body, p.fin, p.tail]
      .map((c) => '<i style="background:' + c + '"></i>')
      .join("") +
    "</span>" +
    p.name +
    '<span class="tick" aria-hidden="true"></span>';
  b.onclick = () => {
    state.ink = key;
    render();
  };
  $("palettes").append(b);
}
$("depth").oninput = (e) => {
  state.depth = +e.target.value;
  render();
};
$("guides").onchange = (e) => {
  state.guides = e.target.checked;
  render();
};
function validate(s) {
  const offsets = s?.offsets;
  if (
    s?.format !== "mirror-disk" ||
    s.version !== 1 ||
    ![5, 6, 7].includes(s.sides) ||
    !Number.isInteger(s.depth) ||
    s.depth < 0 ||
    s.depth > 5 ||
    !Object.hasOwn(inks, s.ink) ||
    typeof s.guides !== "boolean" ||
    !Array.isArray(offsets) ||
    offsets.length !== 3 ||
    !offsets.every(
      (p) =>
        Array.isArray(p) &&
        p.length === 2 &&
        p.every(
          (v) =>
            typeof v === "number" && Number.isFinite(v) && Math.abs(v) <= 0.35,
        ),
    )
  )
    throw Error("Unsupported design data.");
  const strokes = s.strokes === undefined ? [] : s.strokes,
    fish = s.fish === undefined ? true : s.fish;
  const isPoint = (p) =>
    Array.isArray(p) &&
    p.length === 2 &&
    p.every((n) => Number.isFinite(n) && Math.abs(n) <= 1.25);
  if (
    typeof fish !== "boolean" ||
    !Array.isArray(strokes) ||
    strokes.length > 12 ||
    !strokes.every(
      (st) =>
        st &&
        ["body", "fin", "tail"].includes(st.ink) &&
        Array.isArray(st.points) &&
        st.points.length >= 1 &&
        st.points.length <= 96 &&
        st.points.every(isPoint),
    )
  )
    throw Error("Invalid motif strokes.");
  return {
    format: "mirror-disk",
    version: 1,
    sides: s.sides,
    depth: s.depth,
    ink: s.ink,
    guides: s.guides,
    offsets: offsets.map((p) => p.slice()),
    fish,
    strokes: strokes.map((st) => ({
      ink: st.ink,
      points: st.points.map((p) => p.slice()),
    })),
  };
}
function exportSVG() {
  const print =
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1200" viewBox="-107 -107 214 214"><title>' +
    $("sheet-title").textContent +
    "</title><desc>" +
    lastOrbit.visible.length +
    " reflected motifs, " +
    state.sides +
    " mirrors and " +
    state.depth +
    ' reflection layers.</desc><metadata id="mirror-disk-design">' +
    JSON.stringify(state) +
    '</metadata><rect x="-107" y="-107" width="214" height="214" fill="#f5f2e8"/>' +
    artwork +
    "</svg>";
  const url = URL.createObjectURL(new Blob([print], { type: "image/svg+xml" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "shoal-" + state.sides + "m-" + state.depth + "d.svg";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
  report(
    "SVG exported with editable settings. Choose Open SVG to continue this print.",
  );
}
$("export").onclick = exportSVG;
$("open").onclick = () => $("file").click();
$("file").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size > 12_000_000) throw Error("The print exceeds 12 MB.");
    const doc = new DOMParser().parseFromString(
      await file.text(),
      "image/svg+xml",
    );
    const metadata = doc.getElementById("mirror-disk-design");
    if (doc.querySelector("parsererror") || !metadata)
      throw Error("Choose an SVG exported by Mirror Disk.");
    state = validate(JSON.parse(metadata.textContent));
    render();
    report("Opened " + file.name + ".");
  } catch (error) {
    report("Could not open this print. " + error.message);
  } finally {
    e.target.value = "";
  }
};
let tool = "shape",
  pending = null;
const handleNames = ["Tail", "Head", "Lower fin"];
const handleShift = [
  [0, 0],
  [0.13, -0.28],
  [0, 0],
];
function handlePos(i) {
  return M.anchors[i].map(
    (v, j) => v + state.offsets[i][j] + handleShift[i][j],
  );
}
function drawEditor() {
  const p = inks[state.ink],
    svg = $("editorSvg");
  svg.style.background = p.paper;
  let field = svg.querySelector("g");
  if (!field) {
    field = document.createElementNS("http://www.w3.org/2000/svg", "g");
    svg.append(field);
    M.anchors.forEach((_, i) => {
      const h = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "circle",
      );
      for (const [name, value] of Object.entries({
        class: "handle",
        r: 6,
        tabindex: 0,
        role: "button",
        "aria-label": handleNames[i] + " shape handle",
        "data-index": i,
      }))
        h.setAttribute(name, value);
      h.onfocus = () => {
        $("pointName").textContent = handleNames[i] + " handle";
      };
      h.onkeydown = (e) => {
        const dirs = {
          ArrowLeft: [-1, 0],
          ArrowRight: [1, 0],
          ArrowUp: [0, -1],
          ArrowDown: [0, 1],
        };
        if (!Object.hasOwn(dirs, e.key)) return;
        e.preventDefault();
        const [dx, dy] = dirs[e.key];
        move(
          i,
          state.offsets[i][0] + dx * 0.035,
          state.offsets[i][1] + dy * 0.035,
        );
      };
      svg.append(h);
    });
  }
  field.innerHTML = (state.fish ? shapes()[2] : [])
    .map(
      (part) =>
        '<path fill="' +
        fishColor(p, part.ink, false) +
        '" d="' +
        path(part.points) +
        '"/>',
    )
    .join("");
  for (const mark of [...state.strokes, ...(pending ? [pending] : [])]) {
    field.insertAdjacentHTML(
      "beforeend",
      '<path fill="' +
        p[mark.ink] +
        '" d="' +
        path(M.outline(mark.points)) +
        '"/>',
    );
  }
  $("undoMark").disabled = !state.strokes.length;
  $("fishBase").checked = state.fish;
  const head = handlePos(1);
  if (tool === "shape" && state.fish)
    field.insertAdjacentHTML(
      "beforeend",
      '<path d="M' +
        fmt(head[0]) +
        " " +
        fmt(head[1]) +
        'l-13 28" fill="none" stroke="white" stroke-width=".85"/>',
    );
  svg.querySelectorAll(".handle").forEach((h, i) => {
    h.style.display = tool === "shape" && state.fish ? "" : "none";
    const [x, y] = handlePos(i);
    h.setAttribute("cx", x * 100);
    h.setAttribute("cy", y * 100);
  });
}
function move(i, x, y) {
  state.offsets[i] = [x, y].map((v) => Math.max(-0.35, Math.min(0.35, v)));
  drawEditor();
}
let drag = null;
$("editorSvg").onpointerdown = (e) => {
  if (tool === "ink") {
    if (state.strokes.length >= 12) {
      $("pointName").textContent =
        "12 strokes used. Undo a stroke to draw again.";
      return;
    }
    const point = brushPoint(e);
    pending = { ink: $("brush").value, points: [point] };
    $("editorSvg").setPointerCapture(e.pointerId);
    drawEditor();
    return;
  }
  if (!e.target.matches(".handle")) return;
  drag = +e.target.dataset.index;
  e.target.focus();
  $("editorSvg").setPointerCapture(e.pointerId);
};
$("editorSvg").onpointermove = (e) => {
  if (pending) {
    const pts = pending.points,
      pt = brushPoint(e),
      last = pts[pts.length - 1];
    if (
      pts.length < 96 &&
      Math.hypot(pt[0] - last[0], pt[1] - last[1]) > 0.022
    ) {
      pts.push(pt);
      drawEditor();
    }
    return;
  }
  if (drag === null) return;
  const loc = new DOMPoint(e.clientX, e.clientY).matrixTransform(
    $("editorSvg").getScreenCTM().inverse(),
  );
  move(
    drag,
    loc.x / 100 - M.anchors[drag][0] - handleShift[drag][0],
    loc.y / 100 - M.anchors[drag][1] - handleShift[drag][1],
  );
};
function brushPoint(e) {
  const pt = new DOMPoint(e.clientX, e.clientY).matrixTransform(
    $("editorSvg").getScreenCTM().inverse(),
  );
  const x = pt.x / 100,
    y = pt.y / 100,
    scale = Math.max(1, Math.hypot(x, y) / 1.06);
  return [x / scale, y / scale].map((n) => Math.round(n * 1000) / 1000);
}
function finishStroke() {
  if (pending) {
    state.strokes.push(pending);
    pending = null;
    drawEditor();
    $("pointName").textContent = state.strokes.length + " / 12 strokes";
  }
}
$("editorSvg").onpointerup = finishStroke;
$("editorSvg").onpointercancel = () => {
  pending = null;
  drawEditor();
};
$("editorSvg").onlostpointercapture = () => {
  drag = null;
  pending = null;
};
function setTool(value) {
  tool = value;
  $("inkOptions").hidden = tool !== "ink";
  $("shapeTool").setAttribute("aria-pressed", active(tool === "shape"));
  $("inkTool").setAttribute("aria-pressed", active(tool === "ink"));
  $("editHint").textContent =
    tool === "ink"
      ? "Draw on the block. Turn off Fish base for a blank block."
      : "Drag a handle or select it and use the arrow keys.";
  $("pointName").textContent =
    tool === "ink"
      ? state.strokes.length + " / 12 strokes"
      : "Tail, head and fin";
  $("reset").hidden = tool === "ink";
  drawEditor();
}
$("shapeTool").onclick = () => setTool("shape");
$("inkTool").onclick = () => setTool("ink");
$("fishBase").onchange = (e) => {
  state.fish = e.target.checked;
  drawEditor();
};
$("undoMark").onclick = () => {
  state.strokes.pop();
  drawEditor();
  $("pointName").textContent = state.strokes.length + " / 12 strokes";
};
$("edit").onclick = () => {
  setTool(state.fish ? "shape" : "ink");
  $("editor").showModal();
  $("edit").setAttribute("aria-expanded", "true");
};
$("done").onclick = () => $("editor").close();
$("editor").onclose = () => {
  render();
  $("edit").setAttribute("aria-expanded", "false");
  $("edit").focus();
};
$("reset").onclick = () => {
  state.offsets = cleanOffsets();
  drawEditor();
  $("pointName").textContent = "Original shape restored";
};
function showTrace() {
  const svg = $("drawing"),
    o = lastOrbit,
    tiles = o.visible;
  $("tracePanel").hidden = !trace;
  $("stage").classList.toggle("tracing", trace);
  svg.querySelector("#traceLayer")?.remove();
  if (!trace) return;
  traceIndex = Math.min(Math.max(0, traceIndex), tiles.length - 1);
  const tile = tiles[traceIndex],
    chain = [[0, 0]],
    travel = [[0, 0]];
  let t = G.identity,
    mirrorEdge = "";
  const edges = chamberSide(o, state.sides);
  tile.word.forEach((side, i) => {
    if (i === tile.word.length - 1) {
      const start = side * 9;
      const arc = [
        ...edges.slice(start, start + 9),
        edges[(start + 9) % edges.length],
      ];
      mirrorEdge =
        "M" + arc.map((p) => G.point(t, p).map(fmt).join(" ")).join("L");
    }
    const endpoint = G.point(o.mirrors[side].map, [0, 0]);
    for (let j = 1; j <= 10; j++)
      travel.push(
        G.point(
          t,
          endpoint.map((n) => (n * j) / 10),
        ),
      );
    t = G.compose(t, o.mirrors[side].map);
    chain.push(G.point(t, [0, 0]));
  });
  $("traceWord").textContent = [
    "Seed",
    ...tile.word.map((i) => "Mirror " + String.fromCharCode(65 + i)),
  ].join(" → ");
  const markers = chain
    .map(
      ([x, y], i) =>
        '<circle cx="' +
        fmt(x) +
        '" cy="' +
        fmt(y) +
        '" r="' +
        (i === chain.length - 1 ? 2.3 : 1.4) +
        '" fill="#263832" stroke="#fff8d8" stroke-width=".65"/>',
    )
    .join("");
  const thread = travel.map((p) => p.map(fmt).join(" ")).join("L");
  svg.insertAdjacentHTML(
    "beforeend",
    '<g id="traceLayer" pointer-events="none"><path d="M' +
      thread +
      '" fill="none" stroke="#fff8d8" stroke-width=".7" stroke-dasharray="1.3 1"/><path d="' +
      mirrorEdge +
      '" fill="none" stroke="#fff8d8" stroke-width=".9"/>' +
      markers +
      "</g>",
  );
  $("parentFish").disabled = tile.word.length === 0;
  for (const id of ["prevFish", "nextFish"]) $(id).disabled = tiles.length < 2;
}
$("traceToggle").onclick = () => {
  trace = !trace;
  $("traceToggle").setAttribute("aria-pressed", active(trace));
  showTrace();
};
$("parentFish").onclick = () => {
  const prefix = lastOrbit.visible[traceIndex].word.slice(0, -1).join(".");
  const index = lastOrbit.visible.findIndex((t) => t.word.join(".") === prefix);
  if (index >= 0) {
    traceIndex = index;
    showTrace();
  }
};
function stepTrace(step) {
  traceIndex =
    (traceIndex + step + lastOrbit.visible.length) % lastOrbit.visible.length;
  showTrace();
}
$("prevFish").onclick = () => stepTrace(-1);
$("nextFish").onclick = () => stepTrace(1);
$("drawing").onclick = (e) => {
  if (!trace) return;
  const pos = new DOMPoint(e.clientX, e.clientY).matrixTransform(
    $("drawing").getScreenCTM().inverse(),
  );
  const x = pos.x / 100,
    y = pos.y / 100;
  if (x * x + y * y >= 1) return;
  let best = Infinity;
  lastOrbit.visible.forEach(({ center: [u, v] }, i) => {
    const d = ((x - u) ** 2 + (y - v) ** 2) / (1 - u * u - v * v);
    if (d < best) {
      traceIndex = i;
      best = d;
    }
  });
  showTrace();
};
render();
