(() => {
  "use strict";

  const svgNS = "http://www.w3.org/2000/svg";
  const height = 166;
  const top = 24;
  const baseline = 136;
  const colors = ["#17645d", "#b24c31", "#a2b7b0"];
  const wallNames = { left: "左墙", right: "右墙", front: "前墙", back: "后墙" };

  const styles = `
    .rt-chart { min-width: 0; color: #283d38; font-family: inherit; }
    .rt-chart .rt-plot { width: 100%; height: 166px; display: block; overflow: visible; touch-action: pan-y; -webkit-tap-highlight-color: transparent; }
    .rt-chart .rt-plot:focus-visible, .rt-chart button:focus-visible { outline: 2px solid #17645d; outline-offset: 2px; }
    .rt-chart .rt-plot text { fill: #52655e; font-size: 10px; font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace; font-variant-numeric: tabular-nums; }
    .rt-chart .rt-plot .rt-axis-label { font-family: inherit; font-size: 10px; fill: #4f625a; }
    .rt-chart .rt-inspector { display: flex; align-items: center; justify-content: space-between; gap: 6px; min-height: 34px; padding: 4px 0 0; border-top: 1px solid #d7dfd8; box-sizing: border-box; }
    .rt-chart .rt-record { display: flex; align-items: center; flex-wrap: wrap; gap: 2px 9px; color: #394f46; font-size: 11px; line-height: 1.5; }
    .rt-chart .rt-name { display: inline-flex; align-items: center; gap: 6px; font-weight: 650; }
    .rt-chart .rt-name::before { content: ""; display: inline-block; width: 6px; height: 6px; background: var(--rt-tap); border-radius: 50%; }
    .rt-chart .rt-value { font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace; white-space: nowrap; font-variant-numeric: tabular-nums; }
    .rt-chart .rt-controls { display: flex; flex: none; gap: 3px; }
    .rt-chart .rt-controls button { display: grid; place-items: center; min-width: 28px; width: 28px; min-height: 28px; height: 28px; padding: 0; color: #354e45; border: 1px solid #c6d0c7; border-radius: 3px; background: transparent; box-shadow: none; cursor: pointer; }
    .rt-chart .rt-controls button:hover:enabled { background: #e6eee7; border-color: #829f92; }
    .rt-chart .rt-controls button:disabled { opacity: .38; cursor: default; }
  `;

  function addSVG(parent, tag, attributes, caption) {
    const element = document.createElementNS(svgNS, tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    if (caption !== undefined) element.textContent = caption;
    parent.append(element);
    return element;
  }

  function colorOf(path) {
    return colors[Math.min(path.order, 2)];
  }

  function labelOf(path) {
    if (path.order === 0) return "直达声";
    const wall = wallNames[path.wall];
    return wall ? `${wall} · ${path.order} 阶` : `${path.order} 阶反射`;
  }

  // Choose readable millisecond intervals while retaining a linear axis.
  function tickStep(duration, columns) {
    const rough = duration / columns;
    const scale = 10 ** Math.floor(Math.log10(rough));
    const multiple = [1, 2, 2.5, 5, 10].find(value => value * scale >= rough);
    return multiple * scale;
  }

  function mount(host, { onInspect } = {}) {
    const wrapper = document.createElement("div");
    wrapper.className = "rt-chart";
    wrapper.innerHTML = `<style>${styles}</style>
      <svg class="rt-plot" tabindex="0" role="slider" aria-label="按到达时间检查声程" aria-description="用左右方向键切换声程，Home 和 End 跳至首尾。" aria-valuemin="1" aria-valuemax="1" aria-valuenow="1"></svg>
      <div class="rt-inspector">
        <div class="rt-record"><span class="rt-name"></span><span class="rt-value rt-time"></span><span class="rt-value rt-distance"></span><span class="rt-value rt-gain"></span></div>
        <div class="rt-controls"><button type="button" aria-label="上一条声程" title="上一条声程"><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M7.5 2.5 4 6l3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.4"/></svg></button><button type="button" aria-label="下一条声程" title="下一条声程"><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M4.5 2.5 8 6l-3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.4"/></svg></button></div>
      </div>`;
    host.replaceChildren(wrapper);
    const plot = wrapper.querySelector(".rt-plot");
    const [name, time, distance, gain] = wrapper.querySelector(".rt-record").children;
    const [previous, next] = wrapper.querySelectorAll("button");
    let paths = [];
    let peaks = [];
    let chosen = -1;
    let hovered = -1;
    let activeWall;
    let width;
    let marker;

    function summary(index) {
      const path = paths[index];
      if (!path) return "暂无声程";
      return `第 ${index + 1} 条，共 ${paths.length} 条，${labelOf(path)}，到达 ${(path.time * 1000).toFixed(1)} 毫秒，声程 ${path.distance.toFixed(2)} 米，相对增益 ${peaks[index].gain.toFixed(3)}`;
    }

    function showInspection() {
      const index = hovered >= 0 ? hovered : chosen;
      const path = paths[index];
      previous.disabled = chosen <= 0;
      next.disabled = chosen < 0 || chosen >= paths.length - 1;
      plot.setAttribute("aria-valuemax", Math.max(1, paths.length));
      plot.setAttribute("aria-valuenow", Math.max(1, chosen + 1));
      plot.setAttribute("aria-valuetext", summary(chosen));
      name.textContent = path ? labelOf(path) : "暂无声程";
      name.style.setProperty("--rt-tap", path ? colorOf(path) : colors[2]);
      time.textContent = path ? `到达 ${(path.time * 1000).toFixed(1)} ms` : "";
      distance.textContent = path ? `${path.distance.toFixed(2)} m` : "";
      gain.textContent = path ? `×${peaks[index].gain.toFixed(3)}` : "";
      marker.replaceChildren();
      if (!path) return;
      const { x, y } = peaks[index];
      const ink = path.order > 1 ? "#57746a" : colorOf(path);
      addSVG(marker, "line", { x1: x, y1: top, x2: x, y2: baseline, stroke: ink, opacity: 0.45, "stroke-dasharray": "2 3" });
      addSVG(marker, "circle", { cx: x, cy: y, r: 4, fill: "#fff", stroke: ink, "stroke-width": 1.7 });
    }

    function draw() {
      width = Math.max(1, wrapper.getBoundingClientRect().width);
      const left = 34;
      const right = Math.max(left + 1, width - 9);
      const duration = Math.max(1, ...paths.map(path => path.time * 1000));
      const step = tickStep(duration, Math.max(2, Math.floor((right - left) / 57)));
      const extent = Math.ceil(duration / step) * step;
      const xAt = ms => left + ms / extent * (right - left);
      const yAt = relative => baseline - relative * (baseline - top);
      const directGain = paths.find(path => path.order === 0)?.gain || 1;
      peaks = paths.map(path => {
        const relative = path.gain / directGain;
        return { x: xAt(path.time * 1000), y: yAt(relative), gain: relative };
      });

      plot.setAttribute("viewBox", `0 0 ${width} ${height}`);
      plot.replaceChildren();
      const grid = addSVG(plot, "g", { "aria-hidden": "true" });
      addSVG(grid, "rect", { x: left, y: top, width: right - left, height: baseline - top, fill: "#fcfdfa" });
      addSVG(grid, "text", { x: 0, y: 12, class: "rt-axis-label" }, "增益（相对直达声）");
      addSVG(grid, "text", { x: right, y: 12, "text-anchor": "end", class: "rt-axis-label" }, "到达时间 (ms)");
      for (let tick = 0; tick <= 4; tick++) {
        const y = yAt(tick / 4);
        addSVG(grid, "line", { x1: left, x2: right, y1: y, y2: y, stroke: tick === 0 ? "#91a399" : "#dbe2db", "stroke-dasharray": tick % 2 ? "2 3" : "none" });
        if (tick % 2 === 0) addSVG(grid, "text", { x: left - 7, y: y + 3, "text-anchor": "end" }, (tick / 4).toFixed(1));
      }
      const intervals = Math.round(extent / step);
      for (let tick = 0; tick <= intervals; tick++) {
        const x = xAt(tick * step);
        addSVG(grid, "line", { x1: x, x2: x, y1: top, y2: baseline, stroke: "#e1e7e0" });
        addSVG(grid, "line", { x1: x, x2: x, y1: baseline, y2: baseline + 4, stroke: "#8d9f94" });
        addSVG(grid, "text", { x, y: baseline + 16, "text-anchor": tick === intervals ? "end" : "middle" }, Number((tick * step).toPrecision(8)));
      }
      const stems = addSVG(plot, "g", { "aria-hidden": "true" });
      // Draw rarer low-order events last so they remain visible at coincident times.
      for (const category of [2, 1, 0]) {
        const group = addSVG(stems, "g", { stroke: colors[category], fill: colors[category], "stroke-width": [2.5, 2.2, 1.35][category] });
        paths.forEach((path, index) => {
          if (Math.min(path.order, 2) !== category) return;
          const { x, y } = peaks[index];
          addSVG(group, "line", { x1: x, x2: x, y1: baseline, y2: y, "data-tap": index });
          if (category < 2) addSVG(group, "circle", { cx: x, cy: y, r: category === 0 ? 2.8 : 2.1, stroke: "none" });
        });
      }
      marker = addSVG(plot, "g", { "aria-hidden": "true", "pointer-events": "none" });
      showInspection();
    }

    function hitTest(event) {
      const bounds = plot.getBoundingClientRect();
      const x = (event.clientX - bounds.left) * width / bounds.width;
      const y = (event.clientY - bounds.top) * height / bounds.height;
      const tolerance = event.pointerType === "touch" ? 23 : 12;
      let best = -1;
      let bestScore = Infinity;
      peaks.forEach((peak, index) => {
        const dx = x - peak.x;
        const dy = Math.max(0, peak.y - y, y - baseline);
        if (Math.hypot(dx, dy) > tolerance) return;
        // Include a small tip-distance penalty to distinguish overlapping stems.
        const score = dx * dx + dy * dy + Math.min(140, Math.abs(y - peak.y)) * 0.08;
        if (score < bestScore) {
          best = index;
          bestScore = score;
        }
      });
      return best;
    }

    function select(index) {
      if (!paths[index]) return;
      chosen = index;
      hovered = -1;
      showInspection();
      onInspect?.(paths[index]);
    }

    plot.addEventListener("pointermove", event => {
      if (event.pointerType === "touch") return;
      const index = hitTest(event);
      if (index === hovered) return;
      hovered = index;
      plot.style.cursor = index >= 0 ? "pointer" : "";
      showInspection();
    });
    plot.addEventListener("pointerleave", () => {
      if (hovered < 0) return;
      hovered = -1;
      plot.style.cursor = "";
      showInspection();
    });
    plot.addEventListener("click", event => select(hitTest(event)));
    plot.addEventListener("keydown", event => {
      if (!paths.length) return;
      const destinations = { ArrowRight: chosen + 1, ArrowUp: chosen + 1, ArrowLeft: chosen - 1, ArrowDown: chosen - 1, Home: 0, End: paths.length - 1, Enter: chosen, " ": chosen };
      if (!Object.hasOwn(destinations, event.key)) return;
      event.preventDefault();
      select(Math.max(0, Math.min(paths.length - 1, destinations[event.key])));
    });
    previous.addEventListener("click", () => select(chosen - 1));
    next.addEventListener("click", () => select(chosen + 1));

    function update(newPaths, newWall) {
      const changedPaths = newPaths !== paths;
      const old = paths[chosen];
      paths = newPaths;
      if (changedPaths) {
        hovered = -1;
        chosen = old ? paths.findIndex(path => path.ix === old.ix && path.iy === old.iy) : -1;
      }
      if (newWall && (activeWall !== newWall || chosen < 0)) {
        hovered = -1;
        const match = paths.findIndex(path => path.wall === newWall);
        if (match >= 0) chosen = match;
      }
      if (chosen < 0 && paths.length) chosen = 0;
      activeWall = newWall;
      if (changedPaths || !marker) draw();
      else showInspection();
    }

    draw();
    if (typeof ResizeObserver === "function") {
      new ResizeObserver(() => {
        if (wrapper.getBoundingClientRect().width !== width) draw();
      }).observe(wrapper);
    } else {
      window.addEventListener("resize", draw);
    }
    return { update };
  }

  globalThis.RoomChart = { mount };
})();
