(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const samples = KilnSamples,
    fractions = KilnGeometry.fractions;
  const glazes = { lapis: "钴蓝釉", celadon: "青瓷釉", ember: "铁赤釉" };
  const points = ["足底", "足缘", "下腹", "中腹", "肩部", "颈部", "口沿"];
  const uid = "kiln-profile.studio.v1";
  const cx = 370,
    baseY = 385,
    scale = 2.05;
  const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
  const clamp = (n, min, max) => Math.max(min, Math.min(max, n));
  const svgNS = "http://www.w3.org/2000/svg";
  function el(tag, attrs = {}) {
    const node = document.createElementNS(svgNS, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    return node;
  }
  function changesFromSample(s) {
    return { radii: [...s.radii], glaze: s.glaze, point: s.point };
  }
  const drafts = Object.fromEntries(samples.map((s) => [s.id, changesFromSample(s)]));
  let sample = samples[0],
    section = false,
    water = 500;
  function restore() {
    try {
      const saved = JSON.parse(localStorage.getItem(uid));
      if (!saved) return;
      for (const s of samples) {
        const d = saved.drafts?.[s.id];
        if (
          Array.isArray(d?.radii) &&
          d.radii.length === 7 &&
          d.radii.every((n) => Number.isInteger(n) && n >= 14 && n <= 83) &&
          Object.hasOwn(glazes, d.glaze) &&
          Number.isInteger(d.point) &&
          d.point >= 0 &&
          d.point < 7
        ) {
          drafts[s.id] = { radii: d.radii.slice(), glaze: d.glaze, point: d.point };
        }
      }
      sample = samples.find((s) => s.id === saved.sample) || sample;
      section = saved.section === true;
      if (Number.isInteger(saved.water) && saved.water >= 0 && saved.water <= 5000)
        water = saved.water;
    } catch {
      /* The instrument also works when a browser blocks local storage. */
    }
  }
  function save() {
    try {
      localStorage.setItem(uid, JSON.stringify({ drafts, sample: sample.id, section, water }));
    } catch {
      /* Saving the standalone drawing is independent of local storage. */
    }
  }
  restore();
  const draft = () => drafts[sample.id];
  let geometry;
  function rebuild() {
    geometry = KilnGeometry.model({ ...sample, radii: draft().radii });
  }
  function say(message) {
    $("announce").textContent = message;
  }

  function miniature(s) {
    const { outer } = KilnGeometry.model(s);
    const path =
      outer.map(({ r, z }, i) => (i ? "L" : "M") + -r + " " + -z).join(" ") +
      " " +
      outer
        .slice()
        .reverse()
        .map(({ r, z }) => "L" + r + " " + -z)
        .join(" ") +
      "Z";
    const svg = el("svg", { viewBox: "-95 -170 190 180", "aria-hidden": "true" });
    svg.append(
      el("path", {
        d: path,
        fill: { lapis: "#586879", celadon: "#83927c", ember: "#ab7659" }[s.glaze],
      }),
    );
    svg.append(
      el("path", {
        d: `M ${-s.radii[6]} ${-s.height} h ${s.radii[6] * 2}`,
        stroke: "#424d49",
        "stroke-width": 3,
      }),
    );
    return svg;
  }
  const sampleButtons = samples.map((s) => {
    const button = document.createElement("button");
    button.className = "sample";
    button.dataset.id = s.id;
    button.title = s.description;
    button.append(miniature(s), document.createTextNode(s.name));
    button.addEventListener("click", () => {
      sample = s;
      rebuild();
      refresh();
      save();
      say("已选择" + s.name);
    });
    $("samples").append(button);
    return button;
  });
  const glazeButtons = Object.entries(glazes).map(([id, label]) => {
    const button = document.createElement("button");
    button.className = "glaze " + id;
    button.dataset.glaze = id;
    button.title = label;
    button.setAttribute("aria-label", label);
    button.addEventListener("click", () => {
      draft().glaze = id;
      refresh();
      save();
      say(label);
    });
    $("glazes").append(button);
    return button;
  });
  function pointName(index) {
    if (sample.id === "wan" && index === 4) return "上腹";
    if (sample.id === "wan" && index === 5) return "近口";
    return points[index];
  }
  for (let i = 0; i < points.length; i++) $("point").add(new Option(points[i], String(i)));
  for (let z = 0; z <= 160; z += 5) {
    const y = baseY - z * scale,
      major = z % 40 === 0,
      middle = z % 10 === 0;
    $("ruler").append(
      el("line", {
        x1: major ? 65 : middle ? 71 : 75,
        x2: 80,
        y1: y,
        y2: y,
        stroke: major ? "#89907f" : "#b6baaa",
        "stroke-width": 1,
      }),
    );
    if (major) {
      const label = el("text", {
        x: 57,
        y: y + 4,
        "text-anchor": "end",
        fill: "#697160",
        "font-size": 11,
      });
      label.textContent = z;
      $("ruler").append(label);
    }
  }
  const rulerUnit = el("text", {
    x: 80,
    y: baseY + 23,
    fill: "#697160",
    "font-size": 10,
    "text-anchor": "end",
  });
  rulerUnit.textContent = "mm";
  $("ruler").append(rulerUnit);
  const labelLine = el("line", { class: "active-line" });
  const pointLabel = el("text", { class: "node-tag" });
  $("nodes").append(labelLine, pointLabel);
  const waterLabel = el("text", {
    "text-anchor": "end",
    fill: "#285960",
    "font-size": 12,
    "font-weight": 600,
  });
  const levelLine = el("line", {
    stroke: "#487780",
    "stroke-width": 1.1,
    "stroke-dasharray": "4 4",
  });
  $("watermark").append(levelLine, waterLabel);

  let drag = null,
    pendingFrame = 0;
  function paint() {
    pendingFrame = 0;
    KilnRender.draw($("vessel"), geometry, { glaze: draft().glaze, section, water });
  }
  function queuePaint() {
    if (!pendingFrame) pendingFrame = requestAnimationFrame(paint);
  }
  function setRadius(n) {
    const current = draft(),
      i = current.point;
    const value = clamp(Math.round(n), 14, 83);
    if (!Number.isFinite(value) || value === current.radii[i]) return;
    current.radii[i] = value;
    rebuild();
    refresh();
  }
  function choosePoint(index) {
    draft().point = index;
    refresh();
  }
  function svgPoint(event) {
    const pt = new DOMPoint(event.clientX, event.clientY);
    return pt.matrixTransform($("editor").getScreenCTM().inverse());
  }
  // Some mobile browsers hand a long drag on an SVG child back to page scrolling.
  // Claim only touches that start on a handle; the rest of the plate can still scroll.
  $("nodes").addEventListener(
    "touchstart",
    (event) => {
      if (event.target.closest(".hotspot") && event.cancelable) event.preventDefault();
    },
    { passive: false },
  );
  const handles = fractions.map((f, i) => {
    const g = el("g", {
      class: "hotspot",
      tabindex: "0",
      role: "slider",
      "aria-orientation": "horizontal",
      "aria-valuemin": 14,
      "aria-valuemax": 83,
      "data-index": i,
    });
    g.append(
      el("circle", { r: 15, fill: "transparent" }),
      el("circle", { class: "halo", r: 8.1 }),
      el("circle", { class: "ring", r: 4.6 }),
    );
    g.addEventListener("pointerdown", (event) => {
      if (!event.isPrimary || event.button !== 0) return;
      event.preventDefault();
      const pt = svgPoint(event);
      // Close foot and lip nodes share a touch target. Pick the closest visible centre.
      let nearest = i,
        distance = Infinity;
      for (let n = 0; n < fractions.length; n++) {
        const dx = cx + scale * draft().radii[n] - pt.x;
        const dy = baseY - sample.height * scale * fractions[n] - pt.y;
        const squared = dx * dx + dy * dy;
        if (squared < distance) {
          nearest = n;
          distance = squared;
        }
      }
      handles[nearest].focus({ preventScroll: true });
      choosePoint(nearest);
      drag = { id: event.pointerId, startX: pt.x, initial: draft().radii[nearest] };
      g.setPointerCapture(event.pointerId);
    });
    g.addEventListener("pointermove", (event) => {
      if (drag?.id !== event.pointerId) return;
      setRadius(drag.initial + (svgPoint(event).x - drag.startX) / scale);
    });
    function release(event) {
      if (drag?.id !== event.pointerId) return;
      drag = null;
      save();
      say(pointName(draft().point) + "半径 " + draft().radii[draft().point] + " 毫米");
    }
    g.addEventListener("lostpointercapture", release);
    g.addEventListener("pointerup", release);
    g.addEventListener("pointercancel", release);
    g.addEventListener("focus", () => {
      if (draft().point !== i) choosePoint(i);
    });
    g.addEventListener("keydown", (event) => {
      const step = event.shiftKey ? 5 : 1;
      switch (event.key) {
        case "ArrowLeft":
          setRadius(draft().radii[i] - step);
          break;
        case "ArrowRight":
          setRadius(draft().radii[i] + step);
          break;
        case "Home":
          setRadius(14);
          break;
        case "End":
          setRadius(83);
          break;
        case "ArrowUp":
          handles[Math.min(6, i + 1)].focus();
          break;
        case "ArrowDown":
          handles[Math.max(0, i - 1)].focus();
          break;
        default:
          return;
      }
      event.preventDefault();
      save();
    });
    $("nodes").append(g);
    return g;
  });

  function refresh() {
    const d = draft(),
      idx = d.point,
      radius = d.radii[idx],
      height = sample.height;
    $("plate-no").textContent = "器样 " + String(samples.indexOf(sample) + 1).padStart(2, "0");
    $("sample-name").textContent = sample.name;
    $("spec-en").textContent = sample.en;
    $("point").value = idx;
    for (let i = 0; i < 7; i++) {
      const label = pointName(i);
      $("point").options[i].textContent =
        label + " · 距底 " + Math.round(height * fractions[i]) + " mm";
      handles[i].setAttribute(
        "transform",
        `translate(${cx + scale * d.radii[i]} ${baseY - height * fractions[i] * scale})`,
      );
      handles[i].classList.toggle("active", i === idx);
      handles[i].setAttribute("aria-label", label + "半径");
      handles[i].setAttribute("aria-valuenow", d.radii[i]);
      handles[i].setAttribute("aria-valuetext", d.radii[i] + " 毫米");
    }
    const x = cx + scale * radius,
      y = baseY - height * fractions[idx] * scale;
    const endX = Math.max(570, x + 52);
    for (const [k, v] of Object.entries({ x1: x + 11, y1: y, x2: endX - 5, y2: y }))
      labelLine.setAttribute(k, v);
    pointLabel.setAttribute("x", endX);
    pointLabel.setAttribute("y", y + 4);
    pointLabel.textContent = "半径 " + radius + " mm";
    $("radius").value = radius;
    $("radius").style.setProperty("--filled", ((radius - 14) / 69) * 100 + "%");
    $("radius-value").textContent = radius + " mm";
    $("less").disabled = radius === 14;
    $("more").disabled = radius === 83;
    $("glaze-name").textContent = glazes[d.glaze];
    sampleButtons.forEach((b, i) => b.setAttribute("aria-pressed", samples[i] === sample));
    glazeButtons.forEach((b) => b.setAttribute("aria-pressed", b.dataset.glaze === d.glaze));
    $("view-outer").setAttribute("aria-pressed", !section);
    $("view-section").setAttribute("aria-pressed", section);
    $("height").textContent = height;
    $("diameter").textContent = number.format(geometry.maxRadius * 2);
    $("capacity").textContent = number.format(geometry.capacity);
    if (document.activeElement !== $("water")) $("water").value = water;
    document
      .querySelectorAll("[data-water]")
      .forEach((b) => b.setAttribute("aria-pressed", Number(b.dataset.water) === water));
    const level = geometry.levelFor(water),
      depth = water ? level - geometry.wall : 0;
    const spill = Math.max(0, water - geometry.capacity);
    const showLevel = section && water > 0;
    $("watermark").style.display = showLevel ? "" : "none";
    if (showLevel) {
      let yy = baseY - level * scale;
      for (const [k, v] of Object.entries({ x1: 151, y1: yy, x2: cx, y2: yy }))
        levelLine.setAttribute(k, v);
      waterLabel.setAttribute("x", 189);
      waterLabel.setAttribute("y", yy - 7);
      waterLabel.textContent = "水面";
    }
    $("water-result").classList.toggle("spill", spill > 0);
    $("water-result").textContent =
      water === 0
        ? "空器 · 水深 0 mm"
        : "水深 " +
          depth.toFixed(1) +
          " mm" +
          (spill > 0
            ? " · 溢出 " + (spill < 0.05 ? "＜0.1" : number.format(spill)) + " mL"
            : " · 从内底量起");
    $("plate-hint").textContent = section
      ? "水深 " + depth.toFixed(1) + " mm · 径向壁厚 " + sample.wall + " mm"
      : "横向拖动坯点调整半径";
    queuePaint();
  }
  function mode(next) {
    section = next;
    refresh();
    save();
  }
  $("view-outer").onclick = () => mode(false);
  $("view-section").onclick = () => mode(true);
  $("point").onchange = (e) => {
    choosePoint(Number(e.target.value));
    save();
  };
  $("less").onclick = () => {
    setRadius(draft().radii[draft().point] - 1);
    save();
  };
  $("more").onclick = () => {
    setRadius(draft().radii[draft().point] + 1);
    save();
  };
  $("radius").oninput = (e) => setRadius(Number(e.target.value));
  $("radius").onchange = save;
  $("reset").onclick = () => {
    draft().radii = [...sample.radii];
    draft().point = sample.point;
    rebuild();
    refresh();
    save();
    say(sample.name + "的轮廓已复原");
  };
  function pour(n) {
    water = n;
    $("water").value = n;
    section = true;
    refresh();
    save();
    say($("water-result").textContent);
  }
  function commitWater() {
    const input = $("water");
    if (input.value === "" || !Number.isFinite(input.valueAsNumber)) {
      input.value = water;
      say("请输入 0 至 5000 之间的整数毫升数");
      return;
    }
    pour(clamp(Math.round(input.valueAsNumber), 0, 5000));
  }
  $("water").onchange = commitWater;
  $("water").addEventListener("blur", () => {
    if ($("water").value === "") $("water").value = water;
  });
  $("water").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      commitWater();
      $("water").blur();
    }
  });
  document.querySelectorAll("[data-water]").forEach((b) => {
    b.onclick = () => pour(Number(b.dataset.water));
  });
  $("open-guide").onclick = () => $("guide").showModal();
  $("close-guide").onclick = () => $("guide").close();
  $("guide").addEventListener("click", (e) => {
    if (e.target === $("guide")) {
      const rect = $("guide").getBoundingClientRect();
      if (
        e.clientX < rect.left ||
        e.clientX > rect.right ||
        e.clientY < rect.top ||
        e.clientY > rect.bottom
      )
        $("guide").close();
    }
  });
  $("download").onclick = () => {
    const text = KilnExport.svg(geometry, {
      name: sample.name,
      glazeName: glazes[draft().glaze],
      water,
    });
    const url = URL.createObjectURL(new Blob([text], { type: "image/svg+xml;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "旋坯-" + sample.name + "-A4.svg";
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
    say("已生成 " + sample.name + " 的 A4 截面图");
  };
  rebuild();
  refresh();
  new ResizeObserver(queuePaint).observe($("stage"));
})();
