/* Offline print plates. Coordinates in the drilling diagram are millimetres. */
(function (root) {
  'use strict';

  const columns = 12;
  const rowsPerSheet = 24;
  const sheetCapacity = columns * rowsPerSheet;
  const diagramSize = 194;
  const pinLabel = (pin) => String(pin + 1).padStart(3, '0');
  const fixed = (value) => value.toFixed(3);

  function escapeText(text) {
    return String(text).replace(/[&<>"']/g, char => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[char]));
  }

  function point(pin, pins, radius, center) {
    const theta = 2 * Math.PI * pin / pins;
    return [center + radius * Math.sin(theta), center - radius * Math.cos(theta)];
  }

  function drillDiagram(pins, diameter) {
    const center = diagramSize / 2;
    const radius = diameter / 2;
    const marks = [];
    for (let pin = 0; pin < pins; pin++) {
      // Alternating label tracks keep consecutive three-digit labels apart.
      const outside = pin % 2 === 0;
      const angle = 360 * pin / pins;
      const labelY = -(radius + (outside ? 3.65 : -3.8));
      const flip = angle > 90 && angle < 270 ? 180 : 0;
      const position = point(pin, pins, radius, center);
      marks.push(`<circle class="pin" data-pin="${pinLabel(pin)}" cx="${fixed(position[0])}" cy="${fixed(position[1])}" r=".29"/><g transform="translate(${center} ${center}) rotate(${fixed(angle)})"><path class="tick" d="M0 ${-radius + (outside ? -.55 : .55)}v${outside ? -1.28 : 1.28}"/><text x="0" y="${fixed(labelY)}" transform="rotate(${flip} 0 ${fixed(labelY)})">${pinLabel(pin)}</text></g>`);
    }
    return `<svg class="template" xmlns="http://www.w3.org/2000/svg" width="194mm" height="194mm" viewBox="0 0 194 194" role="img" aria-label="直径 ${diameter} 毫米、${pins} 枚钉的等大定位图"><circle class="guide" cx="97" cy="97" r="${radius}"/>${marks.join('')}<path class="axis" d="M92 97h10m-5 -5v10"/><text class="orientation" x="97" y="79">↑ 001</text><text class="center-note" x="97" y="115">钉位顺时针递增</text></svg>`;
  }

  function thumbnail(path, pins) {
    const points = Array.from({length: pins}, (_, pin) => point(pin, pins, 49, 50).map(fixed).join(' '));
    const strokes = [];
    for (let i = 1; i < path.length; i++) {
      strokes.push(`<path d="M${points[path[i - 1]]}L${points[path[i]]}"/>`);
    }
    return `<svg class="portrait" viewBox="0 0 100 100" role="img" aria-label="本册完整绕线效果"><circle cx="50" cy="50" r="49" fill="#fff" stroke="#c4b7a5" stroke-width=".35"/><g fill="none" stroke="#171a1c" stroke-width=".19" stroke-opacity=".45">${strokes.join('')}</g></svg>`;
  }

  function routeSheet(name, path, first, last, page, pages) {
    const rows = [];
    for (let start = first; start <= last; start += columns) {
      // Each numbered destination is one step. The carry pin is a reference.
      const end = Math.min(start + columns - 1, last);
      const destinations = [];
      for (let step = start; step <= end; step++) {
        destinations.push(`<td data-step="${step}">${pinLabel(path[step])}</td>`);
      }
      rows.push(`<tr><th scope="row">${start}–${end}</th><td class="carry">${pinLabel(path[start - 1])}</td>${destinations.join('')}${'<td></td>'.repeat(columns - destinations.length)}</tr>`);
    }
    const headings = Array.from({length: columns}, (_, i) => `<th scope="col">+${i + 1}</th>`);
    const instructions = first === 1 ? '将线头系在' : '续接上页，线留在';
    return `<article class="sheet route"><header><div><p class="imprint">引线 / THREADPRINT</p><h1>绕线顺序</h1><p class="subtitle">${name}</p></div><span class="folio">${page} / ${pages}</span></header><h2>第 ${first}–${last} 段</h2><p>${instructions} <b>${pinLabel(path[first - 1])}</b> 号钉。按行从左向右，每读一格，就将线绕至该钉。</p><div class="table-wrap"><table><thead><tr><th scope="col">线段</th><th scope="col">起钉</th>${headings.join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div><footer>${last === path.length - 1 ? '收线' : '本页末钉'} <b>${pinLabel(path[last])}</b>　·　第 ${last} 段完成${last === path.length - 1 ? '，在此固定线尾。' : '，保留线头位置接下页。'}</footer></article>`;
  }

  const styles = `
    *{box-sizing:border-box}
    html{color:#242a28;background:#e9e5df;font:15px/1.55 system-ui,"Noto Sans CJK SC",sans-serif}
    body{margin:0}.tools{max-width:210mm;margin:14px auto;display:flex;justify-content:end;padding:0 12px}
    button{border:1px solid #423e38;border-radius:3px;background:#fff;color:#232723;padding:.65em 1em;font:inherit;cursor:pointer}
    button:focus-visible{outline:3px solid #aa4828;outline-offset:3px}
    .sheet{width:210mm;max-width:100%;margin:16px auto;background:#fffefa;padding:8mm;color:#252825}
    header{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;border-bottom:1px solid #413e37;padding-bottom:3mm}
    h1,h2,p{margin:0}h1{font:600 28px/1.25 "Noto Serif CJK SC",serif;margin:1mm 0}
    h2{font:600 18px/1.4 "Noto Serif CJK SC",serif;margin-top:4mm}.imprint,.folio,table,.scale,.measure{font-family:ui-monospace,"Noto Sans Mono CJK SC",monospace}
    .imprint{font-size:10px;letter-spacing:.13em;color:#813d28}.folio{font-size:12px;white-space:nowrap}
    .subtitle{font-size:13px;overflow-wrap:anywhere}.portrait{width:26mm;height:26mm;flex:none;margin-left:auto}
    .spec{display:flex;gap:10px;flex-wrap:wrap;justify-content:space-between;font-size:13px;margin:2mm 0 0}
    .template{display:block;width:100%;height:auto;overflow:visible}
    .template .guide,.tick,.axis{fill:none;stroke:#77776e;stroke-width:.13}.pin{fill:#111}.tick{stroke:#383b36}
    .template text{font:1.9px ui-monospace,monospace;text-anchor:middle;dominant-baseline:central;fill:#262724}
    .template .orientation{font-size:3px;fill:#793c28}.template .center-note{font:2.4px system-ui,sans-serif;fill:#65665e}
    .calibration{display:block;width:55mm;height:7mm;max-width:100%;margin:1.5mm 0 .5mm}
    .note,.route p,footer{font-size:12px}.note{color:#403f37}
    .table-wrap{overflow-x:auto;margin:4mm 0}table{border-collapse:collapse;width:100%;min-width:490px;font-size:12px;text-align:center;font-variant-numeric:tabular-nums}
    th,td{padding:1.35mm .45mm;border-bottom:.2mm solid #d9d4c9}th{font-weight:500}
    thead th{border-top:.35mm solid #514e46;border-bottom:.35mm solid #514e46;color:#604536}
    tbody th{text-align:left;white-space:nowrap}.carry{color:#6c6860;border-right:.2mm solid #d9d4c9}
    tbody tr:nth-child(4n) :is(th,td){border-bottom:.35mm solid #807d71}
    footer{border-top:1px solid #626158;padding-top:2mm}b{font-variant-numeric:tabular-nums}
    @media(max-width:620px){.sheet{padding:15px 12px}.table-wrap{padding-bottom:5px}.portrait{width:18mm;height:18mm}h1{font-size:22px}}
    @page{size:A4 portrait;margin:0}
    @media print{html,body{background:white}.tools{display:none}.sheet{background:white;width:210mm;max-width:none;margin:0;padding:8mm;break-after:page}.sheet:last-child{break-after:auto}.template{width:194mm;height:194mm}.table-wrap{overflow:visible}.portrait{width:26mm;height:26mm}h1{font-size:25px}table{min-width:0}}
  `;

  function booklet({name, path, pins, diameterMM = 180}) {
    if (!Number.isInteger(pins) || pins < 3 || pins > 256) throw new RangeError('Invalid pin count');
    if (!Number.isFinite(diameterMM) || diameterMM < 80 || diameterMM > 180) throw new RangeError('Diameter must fit the A4 template');
    if (!path || !Number.isSafeInteger(path.length) || !path.length || path[0] !== 0) throw new RangeError('Start at pin 001');
    let lengthMM = 0;
    for (let i = 1; i < path.length; i++) {
      const pin = path[i];
      if (!Number.isInteger(pin) || pin < 0 || pin >= pins || pin === path[i - 1]) throw new RangeError('Invalid pin in route');
      lengthMM += diameterMM * Math.sin(Math.PI * Math.abs(pin - path[i - 1]) / pins);
    }
    const title = escapeText(String(name || '未命名作品').slice(0, 96));
    const steps = path.length - 1;
    const pages = 1 + Math.ceil(steps / sheetCapacity);
    const route = [];
    for (let first = 1; first <= steps; first += sheetCapacity) {
      route.push(routeSheet(title, path, first, Math.min(first + sheetCapacity - 1, steps), route.length + 2, pages));
    }
    const calibration = '<svg class="calibration" width="55mm" height="7mm" viewBox="0 0 55 7" role="img" aria-label="五十毫米校准线"><path d="M1 4h50M1 1v6m50 -6v6" fill="none" stroke="#242823" stroke-width=".25"/></svg>';
    return `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title} · 绕线谱</title><style>${styles}</style><body><div class="tools"><button type="button" onclick="window.print()">打印 / 存为 PDF</button></div><main><article class="sheet"><header><div><p class="imprint">引线 / THREADPRINT</p><h1>绕线定位图</h1><p class="subtitle">${title}</p></div>${thumbnail(path, pins)}<span class="folio">1 / ${pages}</span></header><div class="spec"><span>圆径 <b>${diameterMM} mm</b>　·　<b>${pins}</b> 枚钉　·　<b>${steps}</b> 段</span><span>净线长 <b>${(lengthMM / 1000).toFixed(2)} m</b>，另留绕钉与打结用量</span></div>${drillDiagram(pins, diameterMM)}${calibration}<p class="note">校准线应长 <b>50 mm</b>。用 A4 纸按实际大小（100%）打印并关闭页眉页脚。量准后，在圆周黑点处标记各钉中心。钉号从正上方 001 顺时针递增。</p>${steps === 0 ? '<p class="note">当前进度为零，仅含定位图。</p>' : ''}</article>${route.join('')}</main></body></html>`;
  }

  root.ThreadExport = {booklet};
  if (typeof module === 'object' && module.exports) module.exports = root.ThreadExport;
})(globalThis);
