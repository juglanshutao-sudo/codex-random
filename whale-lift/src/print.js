(function () {
  'use strict';

  const commonJS = typeof module !== 'undefined' && module.exports;
  const mechanism = commonJS ? require('./mechanism.js') : globalThis.WhaleMechanism;

  function sheet(knots, solution) {
    const columns = Array.from(knots, (target, i) => ({
      x: 59 + i * 18.25,
      phase: i * 45,
      target: target.toFixed(1),
      actual: mechanism.actual(solution, i * 45).toFixed(1)
    }));
    const outline = solution.points.map(({ x, y }, i) =>
      `${i ? 'L' : 'M'}${x.toFixed(4)} ${y.toFixed(4)}`
    ).join(' ') + ' Z';
    const table = columns.map(({ x, phase, target, actual }) => `
      <text x="${x}" y="183" class="phase">${phase}°</text>
      <text x="${x}" y="193" data-phase="${phase}" data-series="target">${target}</text>
      <text x="${x}" y="203" class="actual" data-phase="${phase}" data-series="actual">${actual}</text>`).join('');
    const readings = columns.map(c => `${c.phase}° 目标 ${c.target}，实际 ${c.actual}`).join('。');
    const loss = solution.maxLoss.toFixed(1);
    const travel = solution.travel.toFixed(1);
    const lossDetail = solution.maxLoss < 0.05
      ? '各采样相位的削低量均小于 0.05 mm。'
      : `出现在 ${solution.worstAngle}° 相位。`;

    return `<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" lang="zh-CN" xml:lang="zh-CN" role="img" aria-labelledby="sheet-title sheet-desc">
  <title id="sheet-title">鲸跃机 · 凸轮纸样</title>
  <desc id="sheet-desc">A4 等大凸轮纸样。以 100% 打印，两端校准刻线相距 50 mm。沿外轮廓裁切，轴心位于十字交点。零位朝上，从正面顺时针转动。平底推杆的计算升程以毫米计。${readings}。一圈实际行程 ${travel} mm，最大削低 ${loss} mm。${lossDetail}</desc>
  <style>
    @page { size: A4 portrait; margin: 0; }
    text { font-family: "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif; font-size: 3.5px; fill: #173239; }
    .display { font-family: "Noto Serif CJK SC", "Songti SC", "SimSun", serif; font-weight: bold; }
    .mono { font-family: "Courier New", monospace; }
    .small { font-size: 3px; }
    .phase { font-size: 3px; }
    .metric { font-size: 7.5px; font-weight: bold; }
    .actual { font-weight: bold; }
    .rule { fill: none; stroke: #173239; stroke-width: .28; }
    .fine { fill: none; stroke: #849193; stroke-width: .2; }
    .cut { fill: none; stroke: #173239; stroke-width: .35; stroke-linejoin: round; }
    .mark { fill: none; stroke: #97452f; stroke-width: .28; }
    .accent { fill: #97452f; }
  </style>
  <text x="16" y="18" class="mono small" letter-spacing=".5">WHALE LIFT</text>
  <text x="194" y="18" class="mono small" text-anchor="end">A4  /  1:1</text>
  <text x="15.5" y="35" class="display" style="font-size:9px">鲸跃机 · 凸轮纸样</text>
  <path d="M16 42H194" class="rule"/>
  <text x="16" y="52" class="small">凸轮正面</text>

  <g id="cam-template" transform="translate(73 106)">
    <path id="cam-outline" d="${outline}" class="cut"/>
    <path id="shaft-center" d="M-3.5 0H3.5 M0 -3.5V3.5" class="mark"/>
    <path d="M0 -6V-22" class="mark" stroke-dasharray="1.3 1"/>
    <text x="-2" y="-17.3" class="small accent" text-anchor="end">0°</text>
    <path d="M4 -14.46 A15 15 0 0 1 14.52 -3.76 M12.63 -5.43 L14.52 -3.76 L15.13 -6.20" class="mark"/>
  </g>
  <g transform="translate(129 0)">
    <text x="0" y="77" class="display" style="font-size:4.8px">装配标记</text>
    <path d="M0 87H8" class="cut"/>
    <text x="12" y="88">沿实线外轮廓裁切。</text>
    <path d="M1.5 97H6.5 M4 94.5V99.5" class="mark"/>
    <text x="12" y="98">十字交点为轴孔中心。</text>
    <path d="M0 107H8" class="mark" stroke-dasharray="1.3 1"/>
    <text x="12" y="108">虚线朝上为零位。</text>
    <text x="0" y="123">从纸样正面看，顺时针转动。</text>
    <text x="0" y="130">80 mm 平底推杆须对中。</text>
    <text x="0" y="137">轴心上方 25 mm 为升程零点。</text>
    <text x="0" y="144">轴孔直径按所用转轴确定。</text>
  </g>

  <path d="M16 159H194" class="rule"/>
  <text x="16" y="172" class="display" style="font-size:5.8px">一圈升程</text>
  <text x="194" y="172" class="small" text-anchor="end">每 45° 取一点 · 单位 mm</text>
  <path d="M16 186H194 M16 196H194 M16 207H194" class="fine"/>
  <text x="16" y="183" class="small">转角</text>
  <text x="16" y="193">目标升程</text>
  <text x="16" y="203" class="actual">实际升程</text>
  <g class="mono" text-anchor="middle">${table}
  </g>

  <text x="16" y="220" class="small">实际行程</text>
  <text x="105" y="220" class="small">最大削低</text>
  <text x="16" y="232" class="mono metric" id="cam-travel">${travel} mm</text>
  <text x="105" y="232" class="mono metric" id="cam-loss">${loss} mm</text>
  <text x="16" y="240" class="small">全圈最高与最低实际升程之差。</text>
  <text x="105" y="240" class="small">${lossDetail}</text>
  <text x="16" y="250" class="small">实际升程取自纸样轮廓的几何计算。实物行程受裁切精度、轴孔间隙与推杆接触影响。</text>

  <path d="M16 258H194" class="rule"/>
  <g class="rule">
    <line id="calibration" x1="16" y1="271" x2="66" y2="271"/>
    <path d="M16 268V274 M26 269.5V271 M36 269.5V271 M46 269.5V271 M56 269.5V271 M66 268V274"/>
  </g>
  <text x="16" y="280" class="mono small">0</text>
  <text x="66" y="280" class="mono small" text-anchor="end">50 mm</text>
  <text x="90" y="271" class="actual">使用 A4 纵向，以 100% 实际大小打印。</text>
  <text x="90" y="279" class="small">用尺量两端刻线，纸上间距应为 50 mm。</text>
</svg>`;
  }

  const api = { sheet };
  if (commonJS) module.exports = api;
  else globalThis.WhalePrint = api;
})();
