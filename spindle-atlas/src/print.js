(() => {
  const xmlText = value => String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;');

  globalThis.SA_printSheet = function printSheet(spec, sequence) {
    const wheel = globalThis.SA_wheel(spec, sequence, { print: true });
    const name = xmlText(spec.name);
    const latin = xmlText(spec.latin);
    const number = xmlText(spec.number);
    // Each viewBox unit is one millimetre. The wheel has a 480-unit diameter.
    const wheelScale = 180 / 480;

    return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img" aria-labelledby="plate-title plate-description">
  <title id="plate-title">${name} · 动画盘印制图 / Spindle Atlas ${number}</title>
  <desc id="plate-description">A4 装配图，圆盘直径 180 毫米。Printable 180 mm phenakistoscope with twelve viewing slots.</desc>
  <style>@page { size: A4 portrait; margin: 0; }</style>
  <rect width="210" height="297" fill="white"/>
  <g fill="#25251f" font-family="'Noto Sans CJK SC', 'PingFang SC', 'Microsoft YaHei', Arial, sans-serif">
    <path d="M15 17.5H195 M15 33H195" fill="none" stroke="#737268" stroke-width=".25"/>
    <text x="15" y="14" font-size="3">动画盘印制图</text>
    <text x="44" y="14" font-size="2.9" letter-spacing=".45">SPINDLE ATLAS</text>
    <text x="195" y="14" font-size="2.9" text-anchor="end" letter-spacing=".28">图版 / PLATE ${number}</text>
    <text x="15" y="28.2" font-size="7.5" font-family="'Noto Serif CJK SC', 'Songti SC', SimSun, Georgia, serif">${name}</text>
    <text x="195" y="27.5" text-anchor="end" font-size="5" font-family="Georgia, serif" font-style="italic">${latin}</text>
  </g>
  <g id="print-wheel" transform="translate(105 127) scale(${wheelScale})">${wheel}</g>
  <g fill="#25251f" font-family="'Noto Sans CJK SC', 'PingFang SC', 'Microsoft YaHei', Arial, sans-serif">
    <path d="M15 222H195 M15 273H195" fill="none" stroke="#737268" stroke-width=".25"/>
    <text x="15" y="230" font-size="4.2">装配与观察</text>
    <text x="42" y="230" font-size="3.1" letter-spacing=".25">ASSEMBLY &amp; VIEWING</text>
    <text x="195" y="230" text-anchor="end" font-size="3.1">A4　/　Ø 180 mm</text>
    <g font-size="3.5">
      <text x="15" y="238">用厚卡纸按 100% 原尺寸打印。沿外缘剪下圆盘，再剪开十二个槽口。</text>
      <text x="15" y="251">在中心标记处穿孔，用两脚钉把圆盘装在硬纸手柄上，留一点转动余量。</text>
      <text x="15" y="264">印刷面朝镜子。从背面看，顺时针转盘，透过上方槽口看镜中的图像。</text>
    </g>
    <g font-size="2.85" fill="#504f46">
      <text x="15" y="243">Print on card at 100%. Cut around the disk and cut out all twelve rim slots.</text>
      <text x="15" y="256">Pierce the center mark. Attach the disk to a card handle with a split pin, leaving room for it to turn.</text>
      <text x="15" y="269">Face the print toward a mirror. From the back, spin clockwise and look through the top slots at the reflection.</text>
    </g>
    <text x="15" y="283" font-size="3.2">打印后用直尺核对</text>
    <text x="48" y="283" font-size="2.95">Check the scale after printing.</text>
    <text x="170" y="279" text-anchor="middle" font-size="3.15">50 mm</text>
    <g fill="none" stroke="#25251f" stroke-width=".35">
      <line id="scale-50mm" x1="145" y1="283" x2="195" y2="283"/>
      <path d="M145 281v4 M155 282v2 M165 282v2 M175 282v2 M185 282v2 M195 281v4"/>
    </g>
  </g>
</svg>`;
  };
})();
