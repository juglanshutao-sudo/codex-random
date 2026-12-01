(() => {
  "use strict";

  const xmlEntities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" };

  function escapeXml(value) {
    return String(value)
      .replace(/[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]/gu, "")
      .replace(/[&<>"']/g, character => xmlEntities[character]);
  }

  // Keep long names inside their printed field. Metadata retains the full text.
  function printedName(value, limit) {
    const characters = Array.from(value);
    let width = 0;
    for (let index = 0; index < characters.length; index++) {
      width += /^[a-z0-9 .,-]$/.test(characters[index]) ? 0.7 : 1;
      if (width > limit) return escapeXml(characters.slice(0, index).join("") + "…");
    }
    return escapeXml(value);
  }

  const coord = number => Number(number.toFixed(4));
  const measured = number => Number(number.toFixed(1));

  // Traverse from the right lip, down and across the floor, then up to the left lip.
  function contour(points) {
    const right = points.slice().reverse().map(({ r, z }) => `${coord(r)} ${coord(z)}`);
    const left = points.map(({ r, z }) => `${coord(-r)} ${coord(z)}`);
    return "M" + right.concat(left).join(" L");
  }

  function metric(x, label, value, ink = "#272c29") {
    const reading = value > 0 && measured(value) === 0 ? "＜0.1" : measured(value);
    return `<g transform="translate(${x} 0)" fill="${ink}">
      <text y="248" class="small">${label}</text>
      <text y="256.5" class="reading">${reading}<tspan class="unit"> mL</tspan></text>
    </g>`;
  }

  function svg(model, { name = "未命名器形", glazeName = "素胎", water = 0 } = {}) {
    const { outer, inner, maxRadius, height, wall, capacity } = model;
    const title = String(name);
    const glaze = String(glazeName);
    const poured = Math.max(0, Number(water) || 0);
    const retained = Math.min(capacity, poured);
    const overflow = Math.max(0, poured - capacity);
    const level = model.levelFor(retained);
    const outerPath = contour(outer);
    const innerPath = contour(inner);
    const outerLip = outer[outer.length - 1].r;
    const innerLip = inner[inner.length - 1].r;
    const axis = 106;
    const base = 140 + height / 2;
    const top = base - height;
    const left = axis - maxRadius;
    const right = axis + maxRadius;
    const widest = outer.reduce((a, b) => b.r > a.r ? b : a);
    const widthY = base + 8.5;
    const heightX = left - 6;
    let waterDrawing = "";
    if (retained > 0) {
      const upper = inner.findIndex(point => point.z >= level);
      const b = inner[upper < 0 ? inner.length - 1 : upper];
      const a = inner[Math.max(0, upper - 1)];
      const waterRadius = a.z === b.z ? a.r : a.r + (b.r - a.r) * (level - a.z) / (b.z - a.z);
      const wet = inner.filter(point => point.z < level);
      wet.push({ z: level, r: waterRadius });
      waterDrawing = `<path d="${contour(wet)} Z" fill="#e8f0ed"/>
        <line id="waterline" x1="${coord(-waterRadius)}" x2="${coord(waterRadius)}" y1="${coord(level)}" y2="${coord(level)}"
          stroke="#326c68" stroke-width=".5" stroke-dasharray="3 1.2"/>`;
    }

    return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" lang="zh-CN" role="img" aria-labelledby="sheet-title sheet-description">
  <title id="sheet-title">${escapeXml(title)} · 器形剖面图</title>
  <desc id="sheet-description">釉色 ${escapeXml(glaze)}。器高 ${measured(height)} mm，最大外径 ${measured(maxRadius * 2)} mm，壁厚 ${measured(wall)} mm。总容量 ${measured(capacity)} mL，注水 ${measured(poured)} mL，留存 ${measured(retained)} mL，溢出 ${measured(overflow)} mL。</desc>
  <defs>
    <pattern id="section-hatch" width="2.1" height="2.1" patternUnits="userSpaceOnUse">
      <rect width="2.1" height="2.1" fill="#f5f1ea"/>
      <path d="M-.5 .5 L.5 -.5 M-.5 2.6 L2.6 -.5 M1.6 2.6 L2.6 1.6" fill="none" stroke="#ad9981" stroke-width=".17"/>
    </pattern>
    <style>
      @page { size: A4 portrait; margin: 0; }
      svg { font-family: "Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif; color: #272c29; }
      text { fill: currentColor; }
      .small { font-size: 2.9px; fill: #505750; }
      .dimension { font-size: 3.1px; fill: #414b47; }
      .reading { font: 6.1px Georgia,"Noto Serif CJK SC",serif; fill: inherit; }
      .unit { font: 2.9px Arial,sans-serif; }
      .rule { fill: none; stroke: #a4a9a0; stroke-width: .21; }
      .measure { fill: none; stroke: #647067; stroke-width: .22; }
    </style>
  </defs>
  <rect width="210" height="297" fill="white"/>
  <g>
    <text x="12" y="13.5" class="small" letter-spacing=".55">器形剖面图</text>
    <text x="12" y="27.4" font-family="'Noto Serif CJK SC','Songti SC',serif" font-size="8" font-weight="600">${printedName(title, 16)}</text>
    <text x="198" y="25.5" text-anchor="end" font-size="4">A4　/　1∶1</text>
    <path d="M12 32.5H198" fill="none" stroke="#363e38" stroke-width=".42"/>
    <text x="12" y="40.3" class="small">釉色　${printedName(glaze, 24)}</text>
    <text x="138" y="40.3" class="small">壁厚　${measured(wall)} mm</text>
    <text x="198" y="40.3" class="small" text-anchor="end">单位　mm</text>
  </g>
  <g id="vessel-section" transform="translate(${axis} ${coord(base)}) scale(1,-1)">
    ${waterDrawing}
    <path d="${outerPath} Z ${innerPath} Z" fill="url(#section-hatch)" fill-rule="evenodd"/>
    <g stroke="#333d36" fill="none" stroke-linejoin="round" stroke-linecap="round">
      <path id="outer-contour" d="${outerPath}" stroke-width=".48"/>
      <path id="inner-contour" d="${innerPath}" stroke-width=".33"/>
      <path d="M${coord(outerLip)} ${coord(height)}H${coord(innerLip)} M${coord(-outerLip)} ${coord(height)}H${coord(-innerLip)}" stroke-width=".43"/>
    </g>
    <line id="center-axis" x1="0" x2="0" y1="-2.2" y2="${coord(height + 4)}" stroke="#778178" stroke-width=".21" stroke-dasharray="6 1.2 1 1.2"/>
  </g>
  <g id="height-dimension">
    <path class="rule" d="M${coord(heightX - 1.2)} ${coord(top)}H${coord(axis - outerLip - 1)} M${coord(heightX - 1.2)} ${coord(base)}H${coord(axis - outer[0].r - 1)}"/>
    <line class="measure" x1="${coord(heightX)}" y1="${coord(top)}" x2="${coord(heightX)}" y2="${coord(base)}"/>
    <path fill="#647067" d="M${coord(heightX)} ${coord(top)}l-.72 2.9h1.44z M${coord(heightX)} ${coord(base)}l-.72 -2.9h1.44z"/>
    <text class="dimension" text-anchor="middle" transform="translate(${coord(heightX - 1.6)} 140) rotate(-90)">器高　${measured(height)} mm</text>
  </g>
  <g id="diameter-dimension">
    <path class="rule" d="M${coord(left)} ${coord(base - widest.z + 1)}V${coord(widthY + 1.1)} M${coord(right)} ${coord(base - widest.z + 1)}V${coord(widthY + 1.1)}"/>
    <line class="measure" x1="${coord(left)}" y1="${coord(widthY)}" x2="${coord(right)}" y2="${coord(widthY)}"/>
    <path fill="#647067" d="M${coord(left)} ${coord(widthY)}l2.9 -.72v1.44z M${coord(right)} ${coord(widthY)}l-2.9 -.72v1.44z"/>
    <text x="${axis}" y="${coord(widthY - 1.4)}" class="dimension" text-anchor="middle">最大外径　${measured(2 * maxRadius)} mm</text>
  </g>
  <path d="M12 240H198" fill="none" stroke="#363e38" stroke-width=".42"/>
  ${metric(12, "总容量", capacity)}
  ${metric(60, "注水量", poured)}
  ${metric(108, "留存水量", retained, "#326c68")}
  ${metric(156, "溢出量", overflow, overflow > 0 ? "#945132" : "#272c29")}
  <path d="M12 261.4H198" class="rule"/>
  <g class="small">
    <rect x="12" y="266.2" width="6.4" height="3" fill="url(#section-hatch)" stroke="#4a534b" stroke-width=".25"/>
    <text x="21" y="269">胎体剖面</text>
    <path d="M51 267.8h9" stroke="#778178" stroke-width=".27" stroke-dasharray="4 1 1 1"/>
    <text x="62.5" y="269">中心轴</text>
    <path d="M92 267.8h9" stroke="#326c68" stroke-width=".5" stroke-dasharray="3 1.2"/>
    <text x="103.5" y="269">水位线</text>
    <text x="198" y="269" text-anchor="end">${retained > 0 ? `水面距器底　${measured(level)} mm` : "空器"}</text>
  </g>
  <g id="scale">
    <line id="calibration-bar" x1="12" y1="282" x2="62" y2="282" stroke="#313a34" stroke-width=".4"/>
    <path d="M12 279.6v3.8 M22 280.5v1.5 M32 280.5v1.5 M42 280.5v1.5 M52 280.5v1.5 M62 279.6v3.8" stroke="#313a34" fill="none" stroke-width=".32"/>
    <text x="12" y="288" class="small">0</text>
    <text x="62" y="288" class="small" text-anchor="end">50 mm</text>
  </g>
  <text x="198" y="284.5" text-anchor="end" font-size="3.55">以 100% 实际大小打印</text>
</svg>`;
  }

  globalThis.KilnExport = Object.freeze({ svg });
})();
