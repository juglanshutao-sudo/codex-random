(function (root) {
  'use strict';

  const ink = '#253c33';
  const muted = '#59685c';
  const rule = '#a7ab99';
  const paper = '#f6f2e5';
  const copper = '#8c5b3f';
  const blue = '#265b73';
  const basinColors = ['#afbda5', '#d8be97'];
  const serif = 'Georgia, "Noto Serif CJK SC", "Songti SC", "SimSun", serif';
  const sans = '"Noto Sans CJK SC", "Microsoft YaHei", sans-serif';

  function canvas(width, height) {
    const surface = document.createElement('canvas');
    surface.width = width;
    surface.height = height;
    return surface;
  }

  function words(ctx, value, x, y, font, color = ink, align = 'left') {
    ctx.font = font;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.fillText(value, x, y);
  }

  function spaced(ctx, value, x, y, font, spacing, color = muted) {
    ctx.font = font;
    ctx.fillStyle = color;
    ctx.textAlign = 'left';
    for (const letter of value) {
      ctx.fillText(letter, x, y);
      x += ctx.measureText(letter).width + spacing;
    }
  }

  function line(ctx, x1, y1, x2, y2, color, width = 1) {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
  }

  function routeKilometers(path, terrain) {
    let cells = 0;
    for (let i = 1; i < path.length; i++) {
      const previous = path[i - 1];
      const current = path[i];
      const dx = current % terrain.w - previous % terrain.w;
      const dy = Math.floor(current / terrain.w) - Math.floor(previous / terrain.w);
      cells += Math.hypot(dx, dy);
    }
    return cells * terrain.cellSize / 1000;
  }

  function header(ctx, plate, plateIndex) {
    spaced(ctx, '分水岭图志', 76, 78, '600 29px ' + serif, 3, ink);
    spaced(ctx, 'DIVIDE ATLAS', 250, 76, '500 19px Georgia, serif', 3.2);
    const folio = String(plateIndex + 1).padStart(2, '0');
    words(ctx, '水文地形图版', 1558, 77, '22px ' + sans, muted, 'right');
    line(ctx, 1588, 55, 1588, 80, rule);
    spaced(ctx, 'PL. ' + folio, 1622, 77, '600 24px Georgia, serif', 2, ink);
    line(ctx, 76, 104, 1724, 104, ink, 2);

    const titleFont = '700 72px ' + serif;
    words(ctx, plate.name, 74, 190, titleFont);
    const titleEnd = 74 + ctx.measureText(plate.name).width;
    words(ctx, plate.en, titleEnd + 30, 187, 'italic 41px Georgia, serif', muted);
    if (plate.description) words(ctx, plate.description, 77, 237, '24px ' + serif, muted);
  }

  function drawMap(ctx, state) {
    const { terrain, flow, plate, basins, contours, selected, path, basePath } = state;
    const scale = Math.min(1260 / terrain.w, 890 / terrain.h);
    const width = Math.round(terrain.w * scale);
    const height = Math.round(terrain.h * scale);
    const x = Math.round(76 + (1260 - width) / 2);
    const y = Math.round(266 + (890 - height) / 2);
    const map = canvas(width, height);
    const overlay = canvas(width, height);
    root.Cartography.draw(map, terrain, flow, {basins, contours, logicalWidth: 860});
    root.MapInk.draw(overlay, terrain, flow, plate, {selected, path, progress: 1, basePath, logicalWidth: 860});
    ctx.drawImage(map, x, y, width, height);
    ctx.drawImage(overlay, x, y, width, height);
    ctx.strokeStyle = muted;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(x - 0.75, y - 0.75, width + 1.5, height + 1.5);
  }

  function observations(ctx, state) {
    const {terrain, flow, plate, selected, path, basePath, depth} = state;
    const x = 1390;
    const right = 1724;
    const basin = flow.basin[selected];
    const outletLetter = basin === 0 ? 'A' : 'B';
    const row = (label, value, y) => {
      words(ctx, label, x, y, '23px ' + sans, muted);
      words(ctx, value, right, y, '27px ' + serif, ink, 'right');
    };
    line(ctx, 1362, 266, 1362, 1156, rule);
    spaced(ctx, '落雨观测', x, 304, '600 35px ' + serif, 2, ink);
    line(ctx, x, 328, right, 328, rule);

    words(ctx, '雨点流向', x, 385, '23px ' + sans, muted);
    ctx.fillStyle = ink;
    ctx.fillRect(x, 416, 45, 45);
    words(ctx, outletLetter, x + 22.5, 450, 'bold 30px Georgia, serif', paper, 'center');
    words(ctx, plate.outletNames[basin], x + 59, 457, '600 46px ' + serif);
    row('水路长度', routeKilometers(path, terrain).toFixed(2) + ' km', 536);
    row('落点高程', Math.round(terrain.heights[selected]) + ' m', 587);
    row('山口下切', depth + ' m', 638);
    if (basePath && basePath.length) {
      const oldOutlet = terrain.outlets.indexOf(basePath[basePath.length - 1]);
      if (oldOutlet >= 0) row('原貌流向', plate.outletNames[oldOutlet], 689);
    }
    line(ctx, x, 735, right, 735, rule);

    const total = terrain.w * terrain.h;
    const cellArea = terrain.cellSize * terrain.cellSize / 1000000;
    const shares = flow.totals.map(count => count / total);
    spaced(ctx, '集水面积', x, 793, '600 35px ' + serif, 2, ink);
    words(ctx, '合计 ' + (total * cellArea).toFixed(2) + ' km²', x, 839, '24px ' + serif, muted);
    const barWidth = right - x;
    ctx.fillStyle = basinColors[1];
    ctx.fillRect(x, 870, barWidth, 15);
    ctx.fillStyle = basinColors[0];
    ctx.fillRect(x, 870, barWidth * shares[0], 15);
    line(ctx, x + barWidth * shares[0], 870, x + barWidth * shares[0], 885, paper, 2);

    for (let i = 0; i < 2; i++) {
      const y = 943 + i * 120;
      ctx.fillStyle = basinColors[i];
      ctx.fillRect(x, y - 23, 31, 31);
      words(ctx, i === 0 ? 'A' : 'B', x + 15.5, y, 'bold 23px Georgia, serif', ink, 'center');
      words(ctx, plate.outletNames[i], x + 45, y, '600 27px ' + serif);
      words(ctx, (shares[i] * 100).toFixed(1) + '%', right, y, '23px Georgia, serif', muted, 'right');
      words(ctx, (flow.totals[i] * cellArea).toFixed(2) + ' km²', x + 45, y + 45, '32px Georgia, serif');
    }
  }

  function legend(ctx, state) {
    const items = [['water', '水系'], ['current', '当前水路']];
    if (state.basePath && state.basePath.length) items.push(['old', '原水路']);
    items.push(['rain', '落雨点'], ['pass', '山口']);
    if (state.contours) items.push(['contour', '等高线 ' + root.Cartography.contourInterval(state.terrain) + ' m']);
    if (state.basins) items.push(['areaA', 'A 流域'], ['areaB', 'B 流域']);
    const y = 1224;
    words(ctx, '图例', 76, y + 8, '600 30px ' + serif);
    let x = 188;
    for (const [kind, label] of items) {
      ctx.save();
      if (kind === 'rain') {
        ctx.fillStyle = blue;
        ctx.beginPath();
        ctx.arc(x + 18, y, 10, 0, 2 * Math.PI);
        ctx.fill();
        ctx.fillStyle = paper;
        ctx.beginPath();
        ctx.arc(x + 18, y, 3, 0, 2 * Math.PI);
        ctx.fill();
      } else if (kind === 'pass') {
        ctx.beginPath();
        ctx.moveTo(x + 18, y - 10);
        ctx.lineTo(x + 28, y + 8);
        ctx.lineTo(x + 8, y + 8);
        ctx.closePath();
        ctx.lineWidth = 2.8;
        ctx.strokeStyle = copper;
        ctx.stroke();
      } else if (kind === 'areaA' || kind === 'areaB') {
        ctx.fillStyle = basinColors[kind === 'areaA' ? 0 : 1];
        ctx.fillRect(x + 4, y - 8, 28, 16);
      } else {
        const colors = {water: '#407c7e', current: blue, old: '#99623d', contour: '#6c5e3f'};
        const weights = {water: 2.5, current: 5.5, old: 3, contour: 1.5};
        if (kind === 'old') ctx.setLineDash([7, 5]);
        line(ctx, x, y, x + 36, y, colors[kind], weights[kind]);
      }
      ctx.restore();
      words(ctx, label, x + 46, y + 7, '23px ' + sans);
      x += 46 + ctx.measureText(label).width + 30;
    }
  }

  function make(state) {
    const page = canvas(1800, 1440);
    const ctx = page.getContext('2d');
    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, page.width, page.height);
    header(ctx, state.plate, state.plateIndex);
    drawMap(ctx, state);
    observations(ctx, state);
    legend(ctx, state);
    line(ctx, 76, 1290, 1724, 1290, ink, 2);
    const t = state.terrain;
    words(ctx, '地形来源', 76, 1344, '600 24px ' + serif);
    words(ctx, '程序生成的合成高程格网', 210, 1344, '22px ' + sans, muted);
    words(ctx, '排水模型', 76, 1388, '600 24px ' + serif);
    words(ctx, 'Priority-Flood 填洼  ·  D8 八邻域单流向', 210, 1388, '22px ' + sans, muted);
    words(ctx, t.w + ' × ' + t.h + ' 格  ·  格边长 ' + t.cellSize + ' m', 1724, 1344, '23px ' + serif, muted, 'right');
    const sideKm = cells => (cells * t.cellSize / 1000).toFixed(2);
    words(ctx, '图幅 ' + sideKm(t.w) + ' × ' + sideKm(t.h) + ' km', 1724, 1388, '23px ' + serif, muted, 'right');
    return page;
  }

  root.AtlasPrint = {make};
})(globalThis);
