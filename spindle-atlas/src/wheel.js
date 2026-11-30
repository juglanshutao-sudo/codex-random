(() => {
  "use strict";

  const radius = 240;
  const slotBottom = 209;
  const slotHalfWidth = 2.15;
  const brass = "#ceb787";
  const paper = "#efdfb7";
  const radians = Math.PI / 180;
  const round = value => Number(value.toFixed(3));

  // Angles start at the top of the page and increase clockwise.
  function point(distance, angle, tangent = 0) {
    const sine = Math.sin(angle * radians);
    const cosine = Math.cos(angle * radians);
    return [round(distance * sine + tangent * cosine), round(-distance * cosine + tangent * sine)].join(" ");
  }

  function arc(r, start, end) {
    return `M${point(r, start)}A${r} ${r} 0 ${end - start > 180 ? 1 : 0} 1 ${point(r, end)}`;
  }

  // Each slit is part of the silhouette. Its parallel sides end at an actual
  // opening to the paper, including in the individually interrupted rim rings.
  function outline() {
    const lip = Math.sqrt(radius * radius - slotHalfWidth * slotHalfWidth);
    let path = `M${point(lip, -15, slotHalfWidth)}`;
    for (let cell = 0; cell < 12; cell++) {
      const angle = 15 + 30 * cell;
      path += `A240 240 0 0 1 ${point(lip, angle, -slotHalfWidth)}`;
      path += `L${point(slotBottom, angle, -slotHalfWidth)}L${point(slotBottom, angle, slotHalfWidth)}L${point(lip, angle, slotHalfWidth)}`;
    }
    return path + "Z";
  }

  function rimRing(r, clearance = 0.7) {
    const gap = Math.asin((slotHalfWidth + clearance) / r) / radians;
    return Array.from({ length: 12 }, (_, cell) => arc(r, 30 * cell - 15 + gap, 30 * cell + 15 - gap)).join("");
  }

  function linework(path, width, color = brass, opacity = 1) {
    return `<path d="${path}" fill="none" stroke="${color}" stroke-width="${width}" opacity="${opacity}"/>`;
  }

  function ring(r, width, color = brass, opacity = 1) {
    return `<circle r="${r}" fill="none" stroke="${color}" stroke-width="${width}" opacity="${opacity}"/>`;
  }

  function dot(r, angle, size, color, opacity = 1) {
    const [x, y] = point(r, angle).split(" ");
    return `<circle cx="${x}" cy="${y}" r="${size}" fill="${color}" opacity="${opacity}"/>`;
  }

  function radialTicks(count, inner, outer, include = () => true) {
    let path = "";
    for (let i = 0; i < count; i++) {
      if (include(i)) {
        const angle = 360 * i / count;
        path += `M${point(inner, angle)}L${point(outer, angle)}`;
      }
    }
    return path;
  }

  function esc(value) {
    return String(value).replace(/[&<>"']/g, character => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;"
    })[character]);
  }

  function rim() {
    const etching = [
      linework(rimRing(238.4), 0.8, brass, 0.83),
      linework(rimRing(235.9), 0.45, paper, 0.47),
      linework(rimRing(221.2), 0.65, brass, 0.75),
      linework(rimRing(219.1), 0.36, brass, 0.5),
      ring(205.5, 0.55, brass, 0.46),
      ring(202.9, 0.4, brass, 0.4)
    ];
    // A fine instrument scale with quarter and half divisions at every frame.
    etching.push(linework(radialTicks(240, 228.8, 232.6, i => i % 5 !== 0), 0.57, brass, 0.81));
    etching.push(linework(radialTicks(48, 225.3, 233, i => i % 2 !== 0), 0.85, brass, 0.94));
    etching.push(linework(radialTicks(12, 223.4, 233.3), 1.15, paper, 0.96));
    return etching.join("");
  }

  function ornaments(spec) {
    const pieces = [
      ring(118.5, 0.55, brass, 0.54),
      ring(116.2, 0.85, brass, 0.76),
      ring(109.3, 0.42, brass, 0.59),
      linework(radialTicks(180, 112.4, 114.3), 0.47, brass, 0.65),
      ring(99, 0.5, brass, 0.37),
      ring(84.6, 0.55, brass, 0.56),
      ring(52, 0.55, brass, 0.73),
      ring(48.4, 0.42, brass, 0.65),
      ring(35, 0.87, brass, 0.9),
      ring(32.9, 0.46, brass, 0.61)
    ];
    for (let i = 0; i < 12; i++) {
      const angle = 30 * i;
      pieces.push(linework(arc(96.4, angle - 9, angle + 9), 0.55, brass, 0.47));
      pieces.push(dot(96.4, angle + 15, 1.08, brass, 0.8));
      pieces.push(dot(116.2, angle + 15, 1.18, brass));
      pieces.push(`<g transform="rotate(${angle})"><path d="M0 -93.4l1.5 3.2L0 -87l-1.5 -3.2Z" fill="${brass}" opacity=".8"/></g>`);
      pieces.push(linework(arc(44.7, angle - 9.5, angle + 9.5), 0.55, brass, 0.68));
      pieces.push(dot(44.7, angle + 15, 0.78, brass, 0.96));
    }

    // Three intersecting orbits and their satellites form an armillary vignette.
    for (const angle of [-64, 0, 64]) {
      pieces.push(`<ellipse rx="76.5" ry="29.5" transform="rotate(${angle})" fill="none" stroke="${brass}" stroke-width=".8" opacity=".73"/>`);
    }
    pieces.push(dot(76.5, 90, 2.15, spec.accent), dot(76.5, 270, 1.6, brass));
    pieces.push(dot(76.5, 26, 1.75, brass), dot(76.5, 206, 2.25, spec.accent));
    pieces.push(dot(76.5, 154, 1.75, brass), dot(76.5, 334, 2.25, spec.accent));
    pieces.push(`<circle r="35" fill="${spec.bg}" stroke="${brass}" stroke-width=".85"/>`, ring(32.9, 0.46, brass, 0.74));
    pieces.push(linework("M-12 -5.6h7.2M4.8 -5.6H12M0 -15.8v5M-2 -12.8l2 -5 2 5", 0.58, brass, 0.87));
    pieces.push(`<circle r="2.2" fill="none" stroke="${paper}" stroke-width=".75"/><circle r=".7" fill="${paper}"/>`);
    pieces.push(`<text x="0" y="22" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="21" fill="${paper}">${esc(spec.number)}</text>`);
    return pieces.join("");
  }

  const plateOutline = outline();
  const engravedRim = rim();

  globalThis.SA_wheel = function SA_wheel(spec, sequence, { print = false } = {}) {
    const specimens = Array.from({ length: 12 }, (_, cell) => {
      const pose = sequence[cell];
      // Even the limits of the 96 × 90 specimen box fit within a 30° sector.
      const scaleX = print ? -0.72 : 0.72;
      return `<g data-cell="${cell}" data-pose="${esc(pose)}" transform="rotate(${30 * cell}) translate(0 -165)"><g transform="scale(${scaleX} .72)">${spec.draw(pose)}</g></g>`;
    }).join("");
    return `<path d="${plateOutline}" fill="${spec.bg}"/>${engravedRim}${ornaments(spec)}${specimens}`;
  };
})();
