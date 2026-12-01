(() => {
  "use strict";

  const Press = globalThis.Press = globalThis.Press || {};
  const paper = "#f8f3e7";
  const lettering = "#41382f";
  const centerX = 300;
  const centerY = 275;
  const artRadius = 225;
  const pathCache = new Map();
  const maxPathCharacters = 4_000_000;
  let cachedCharacters = 0;

  const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" };

  function xml(value) {
    return String(value)
      .replace(/[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/gu, "\ufffd")
      .replace(/[&<>"']/g, character => entities[character]);
  }

  function ink(layer) {
    return /^#[\da-f]{6}$/i.test(layer.ink) ? layer.ink.toLowerCase() : lettering;
  }

  function curve(layer) {
    const key = [layer.fixed, layer.rolling, layer.hole, layer.rotation, layer.scale, layer.mode].join("|");
    if (pathCache.has(key)) {
      const path = pathCache.get(key);
      pathCache.delete(key);
      pathCache.set(key, path);
      return path;
    }

    const path = xml(Press.mechanics.trace(layer));
    if (path.length > maxPathCharacters) return path;
    while (pathCache.size >= 48 || cachedCharacters + path.length > maxPathCharacters) {
      const oldest = pathCache.keys().next().value;
      cachedCharacters -= pathCache.get(oldest).length;
      pathCache.delete(oldest);
    }
    pathCache.set(key, path);
    cachedCharacters += path.length;
    return path;
  }

  function linework(layers, miniature) {
    return layers.map((layer, index) => {
      const lobes = Math.min(72, Press.mechanics.stats(layer).lobes);
      const width = miniature ? 0.013 - lobes * 0.00008 : 0.0061 - lobes * 0.000031;
      const attributes = miniature ? "" : ` data-curve-index="${index}" pathLength="1"`;
      return `<path${attributes} stroke="${ink(layer)}" stroke-width="${width.toFixed(5)}" d="${curve(layer)}"/>`;
    }).join("");
  }

  function registration() {
    return `<g fill="none" stroke="#797466" stroke-width=".8" aria-hidden="true">
      <path d="M24 38V24H38 M562 24H576V38 M24 562V576H38 M562 576H576V562"/>
      <path d="M292 27H297 M303 27H308 M300 20V24 M300 30V34
               M20 275H33 M26.5 268.5V281.5 M567 275H580 M573.5 268.5V281.5"/>
      <circle cx="300" cy="27" r="2.3"/><circle cx="26.5" cy="275" r="3.8"/><circle cx="573.5" cy="275" r="3.8"/>
    </g>`;
  }

  function caption(plate, colors) {
    const ratios = plate.layers.map(layer => `${xml(layer.fixed)}:${xml(layer.rolling)}`).join("  ·  ");
    const swatchEnd = 561;
    const swatches = colors.map((color, index) => {
      const x = swatchEnd - (colors.length - index) * 13;
      return `<rect x="${x}" y="544" width="11" height="8" fill="${color}"/>`;
    }).join("");
    const amount = `${plate.layers.length} 版  /  ${colors.length} 色`;
    return `<path d="M40 526H560" stroke="#8d8778" stroke-width=".8"/>
      <g fill="${lettering}">
        <text x="40" y="555" font-family="'Noto Serif CJK SC','Songti SC','SimSun',serif" font-size="22" font-weight="600" letter-spacing="1">${xml(plate.name)}</text>
        <text x="41" y="574" font-family="Georgia,'Times New Roman',serif" font-size="11" letter-spacing="1.45">${xml(plate.english)}</text>
        <g text-anchor="end" font-family="'Courier New','Noto Sans CJK SC',monospace" font-size="11">
          <text x="${swatchEnd - colors.length * 13 - 9}" y="552">${amount}</text>
          <text x="560" y="573" xml:space="preserve">${ratios}</text>
        </g>
      </g>${swatches}`;
  }

  function sheet(plate) {
    const colors = [...new Set(plate.layers.map(ink))];
    const title = `${xml(plate.name)} · ${xml(plate.english)}`;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="600" height="600" role="img" aria-label="${title}">
      <title>${title}</title><desc>${plate.layers.length} 块印版、${colors.length} 种墨色的滚圆曲线套印。</desc>
      <rect width="600" height="600" fill="${paper}"/>
      ${registration()}
      <g transform="translate(${centerX} ${centerY}) scale(${artRadius})" fill="none" stroke-linejoin="round" stroke-linecap="round">${linework(plate.layers, false)}</g>
      ${caption(plate, colors)}
    </svg>`;
  }

  function thumb(plate) {
    const title = xml(plate.name);
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1.04 -1.04 2.08 2.08" role="img" aria-label="${title}">
      <title>${title}</title>
      <g fill="none" stroke-linejoin="round" stroke-linecap="round">${linework(plate.layers, true)}</g>
    </svg>`;
  }

  function guide(layer, progress) {
    const pose = Press.mechanics.pose(layer, progress);
    const px = coordinate => Number((centerX + artRadius * coordinate).toFixed(3));
    const py = coordinate => Number((centerY + artRadius * coordinate).toFixed(3));
    const cx = px(pose.cx);
    const cy = py(pose.cy);
    const x = px(pose.x);
    const y = py(pose.y);
    const contactX = px(pose.contactX);
    const contactY = py(pose.contactY);
    return `<g aria-hidden="true" pointer-events="none" fill="none" stroke-linecap="round">
        <circle cx="${centerX}" cy="${centerY}" r="${(artRadius * pose.fixedRadius).toFixed(3)}" stroke="#4d5750" stroke-width="1.1" stroke-dasharray="5 4"/>
        <circle cx="${cx}" cy="${cy}" r="${(artRadius * pose.rollingRadius).toFixed(3)}" stroke="#345b55" stroke-width="1.7"/>
        <path d="M${centerX} ${centerY}L${contactX} ${contactY}" stroke="#4d5750" stroke-width=".9" stroke-dasharray="2 3"/>
        <path d="M${cx} ${cy}L${x} ${y}" stroke="${paper}" stroke-width="4.4"/>
        <path d="M${cx} ${cy}L${x} ${y}" stroke="#345b55" stroke-width="1.8"/>
        <circle cx="${contactX}" cy="${contactY}" r="3.2" fill="${paper}" stroke="#345b55" stroke-width="1.5"/>
        <circle cx="${cx}" cy="${cy}" r="2.6" fill="#345b55" stroke="${paper}" stroke-width="1.2"/>
        <circle data-guide-part="pen" cx="${x}" cy="${y}" r="4.6" fill="${ink(layer)}" stroke="${paper}" stroke-width="1.8"/>
    </g>`;
  }

  Press.print = { sheet, thumb, guide };
})();
