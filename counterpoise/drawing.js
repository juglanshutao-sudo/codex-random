(function () {
  "use strict";

  const namespace = "http://www.w3.org/2000/svg";
  const metal = "#303938";
  const wire = "#575c55";
  const brass = "#a67d45";
  const accent = "#b54530";
  const paper = "#f7f3e9";

  // The origin of each sheet is its suspension hole. Outlines span 100 units.
  const sheets = {
    disc: {
      height: 91,
      outline: "M -3 -3 C 22 -5 45 10 49 34 C 55 60 39 82 14 89 C -11 96 -37 83 -46 60 C -57 34 -46 10 -23 1 C -17 -1 -10 -2 -3 -3 Z"
    },
    pebble: {
      height: 66,
      outline: "M -8 -2 C 10 -7 31 2 43 16 C 53 29 53 44 40 55 C 23 70 -2 68 -25 61 C -42 55 -53 42 -49 27 C -45 14 -29 3 -8 -2 Z"
    },
    sail: {
      height: 88,
      outline: "M -4 -3 Q -1 -6 2 -2 C 14 22 33 47 49 58 Q 52 60 48 63 C 29 75 -11 87 -47 88 Q -52 88 -49 83 C -28 56 -13 23 -4 -3 Z"
    },
    fin: {
      height: 62,
      outline: "M -11 -1 C 7 -7 34 -2 50 4 C 44 23 22 45 -4 54 C -19 60 -36 63 -50 61 C -45 40 -32 10 -11 -1 Z"
    },
    crescent: {
      height: 68,
      outline: "M -35 0 C -23 -5 -5 -6 5 -4 C -9 10 -13 24 0 33 C 13 43 35 39 50 27 C 43 54 22 69 -3 68 C -30 67 -50 46 -50 23 C -50 13 -44 5 -35 0 Z"
    },
    arch: {
      height: 65,
      outline: "M -50 59 C -47 30 -28 -4 0 -4 C 27 -4 46 22 50 51 L 29 65 C 28 43 15 23 2 23 C -12 23 -23 41 -25 63 Z"
    },
    lens: {
      height: 52,
      outline: "M -12 -1 C 12 -5 33 7 50 20 C 34 39 11 52 -9 51 C -27 50 -39 42 -50 33 C -41 17 -29 4 -12 -1 Z"
    },
    fan: {
      height: 81,
      outline: "M -4 -3 Q -1 -5 2 -2 L 50 58 Q 36 72 16 78 Q -3 84 -22 78 Q -38 73 -50 64 Z"
    }
  };

  function geometry(study, state, measured) {
    const arms = new Map(study.arms.map(arm => [arm.id, arm]));
    const nodes = [];
    const threads = [];
    const leaves = [];
    const bounds = { left: 0, right: 0, top: 0, bottom: 0 };

    function include(x, y) {
      bounds.left = Math.min(bounds.left, x);
      bounds.right = Math.max(bounds.right, x);
      bounds.top = Math.min(bounds.top, y);
      bounds.bottom = Math.max(bounds.bottom, y);
    }

    function place(arm, x, y) {
      const pivot = state ? state.pivots[arm.id] : arm.start;
      const angle = measured ? measured.arms[arm.id].angle : 0;
      const radians = angle * Math.PI / 180;
      const cos = Math.cos(radians);
      const sin = Math.sin(radians);
      const left = -arm.span * pivot / 100;
      const right = left + arm.span;
      const point = at => ({
        x: x + at * cos - arm.rise * sin,
        y: y + at * sin + arm.rise * cos
      });
      const node = { arm, x, y, angle, left, right, cos, sin };
      nodes.push(node);
      include(x, y);
      for (const end of [left, right]) {
        const tip = point(end);
        include(tip.x, tip.y);
      }
      for (const load of arm.loads) {
        const start = point(left + arm.span * load.at / 100);
        const endY = start.y + load.drop;
        threads.push({ x: start.x, y: start.y, endY });
        if (load.arm !== undefined) {
          place(arms.get(load.arm), start.x, endY);
        } else {
          const leaf = study.leaves[state ? state.leaves[load.leaf] : load.leaf];
          const profile = sheets[leaf.shape] || sheets.disc;
          leaves.push({ slot: load.leaf, owner: arm, leaf, profile, x: start.x, y: endY });
          include(start.x - leaf.size * 0.51, endY - leaf.size * 0.06);
          include(start.x + leaf.size * 0.51, endY + leaf.size * profile.height / 100);
        }
      }
    }

    place(study.arms[0], 0, 0);
    return { nodes, threads, leaves, bounds };
  }

  function render(svg, study, state, measured, options = {}) {
    const { clean, guides, selectedArm, swapMode, selectedSlot } = options;
    const scene = geometry(study, state, measured);
    // A level reference frame keeps normal edits from zooming or panning the artwork.
    const rest = geometry(study, null, null).bounds;
    const width = rest.right - rest.left;
    const left = Math.min(rest.left - width * 0.065, scene.bounds.left - 1.9);
    const right = Math.max(rest.right + width * 0.065, scene.bounds.right + 1.9);
    const top = Math.min(rest.top - 6.2, scene.bounds.top - 2.8);
    const bottom = Math.max(rest.bottom + 3.8, scene.bounds.bottom + 1.9);
    const viewWidth = right - left;
    const viewHeight = bottom - top;
    svg.setAttribute("viewBox", [left, top, viewWidth, viewHeight].join(" "));
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");

    const fragment = svg.ownerDocument.createDocumentFragment();
    function element(parent, name, attributes) {
      const item = svg.ownerDocument.createElementNS(namespace, name);
      for (const [key, value] of Object.entries(attributes)) item.setAttribute(key, value);
      parent.appendChild(item);
      return item;
    }
    function line(parent, x1, y1, x2, y2, color, weight, extra = {}) {
      return element(parent, "line", {
        x1, y1, x2, y2, stroke: color, "stroke-width": weight, "stroke-linecap": "round", ...extra
      });
    }
    function circle(parent, cx, cy, r, fill, extra = {}) {
      return element(parent, "circle", { cx, cy, r, fill, ...extra });
    }

    const rig = element(fragment, "g", { "aria-hidden": "true", "pointer-events": "none" });
    line(rig, 0, top + 0.5, 0, 0, wire, 0.105);
    circle(rig, 0, top + 0.5, 0.24, metal);
    for (const thread of scene.threads) {
      line(rig, thread.x, thread.y, thread.x, thread.endY, wire, 0.105);
    }
    for (const node of scene.nodes) {
      const { x, y, angle, left: start, right: end, sin, cos, arm } = node;
      const selected = !clean && selectedArm === arm.id;
      if (!clean && guides) {
        const midX = x - arm.rise * sin;
        const midY = y + arm.rise * cos;
        const halfLength = arm.span * 0.24;
        line(rig, midX - halfLength, midY, midX + halfLength, midY, selected ? accent : wire, 0.11, {
          "stroke-dasharray": "0.72 0.48", opacity: selected ? 0.85 : 0.58
        });
      }
      const rod = element(rig, "g", { transform: "translate(" + x + " " + y + ") rotate(" + angle + ")" });
      const feet = Math.min(1.05, arm.rise * 0.2);
      element(rod, "path", {
        d: "M " + (-feet) + " " + arm.rise + " L -0.17 0.12 Q 0 -0.22 0.17 0.12 L " + feet + " " + arm.rise,
        fill: "none", stroke: wire, "stroke-width": 0.11, "stroke-linejoin": "round"
      });
      line(rod, start, arm.rise, end, arm.rise, metal, 0.22);
      line(rod, -feet - 0.12, arm.rise, feet + 0.12, arm.rise, metal, 0.39);
      for (const load of arm.loads) {
        const at = start + arm.span * load.at / 100;
        circle(rod, at, arm.rise, 0.22, metal);
      }
    }

    for (const item of scene.leaves) {
      const { slot, owner, leaf, profile, x, y } = item;
      const chosen = !clean && swapMode && selectedSlot === slot;
      const group = element(fragment, "g", {
        transform: "translate(" + x + " " + y + ")",
        ...(clean ? {} : {
          "data-slot": slot, "data-owner": owner.id, tabindex: 0, role: "button", cursor: "pointer",
          "aria-label": swapMode ? "选择交换挂片，" + leaf.name : "选择" + owner.name + "，挂片" + leaf.name,
          "aria-pressed": swapMode ? Boolean(chosen) : selectedArm === owner.id
        })
      });
      if (!clean) element(group, "title", {}).textContent = leaf.name + " · " + leaf.mass + " g";
      const face = element(group, "g", { transform: "scale(" + leaf.size / 100 + ")" });
      if (chosen) {
        element(face, "path", {
          d: profile.outline, fill: "none", stroke: accent, "stroke-width": 7,
          "stroke-linejoin": "round", "stroke-dasharray": "3 5"
        });
      }
      element(face, "path", {
        d: profile.outline, fill: leaf.color, stroke: metal, "stroke-width": 0.38,
        "stroke-opacity": 0.18, "stroke-linejoin": "round"
      });
      circle(group, 0, 0, 0.21, brass, { stroke: metal, "stroke-width": 0.09 });
      line(group, 0, -0.55, 0, -0.04, metal, 0.105);
      if (!clean && swapMode) {
        circle(group, 0, 0, 0.7, "none", {
          stroke: chosen ? accent : brass, "stroke-width": chosen ? 0.19 : 0.12
        });
      }
    }

    for (const [index, node] of scene.nodes.entries()) {
      const { arm, x, y, cos, sin } = node;
      const selected = !clean && selectedArm === arm.id;
      const pin = element(fragment, "g", {
        transform: "translate(" + x + " " + y + ")",
        ...(clean ? {} : {
          "data-arm": arm.id, "data-pivot": arm.id, "data-span-x": arm.span * cos,
          "data-span-y": arm.span * sin, tabindex: 0, role: "button", cursor: "grab",
          "aria-label": "调节" + arm.name + "支点", "aria-pressed": selected
        })
      });
      if (!clean) circle(pin, 0, 0, 2.2, "transparent", {class: "pin-hit"});
      if (selected) {
        circle(pin, 0, 0, 0.89, paper, { class: "pin-ring", stroke: accent, "stroke-width": 0.15 });
      }
      circle(pin, 0, 0, selected ? 0.36 : 0.35, selected ? accent : brass, {
        stroke: selected ? accent : metal, "stroke-width": 0.095
      });
      if (!clean && guides) {
        const letter = element(pin, "text", {
          x: 1.25, y: -0.7, fill: selected ? accent : wire, "font-family": "monospace",
          "font-size": 1.65, "font-weight": 600, "pointer-events": "none", "aria-hidden": "true"
        });
        letter.textContent = String.fromCharCode(65 + index);
      }
    }
    svg.replaceChildren(fragment);
  }

  globalThis.MobileDrawing = { render };
})();
