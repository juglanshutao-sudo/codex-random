/* The downloadable plate is drawn entirely from the active restoration. */
(() => {
  'use strict';

  const paper = '#f4f0e5';
  const ink = '#263d34';
  const russet = '#a73e29';
  const muted = '#586657';
  const rule = '#b8bbab';
  const display = '"Sherd Display", "Noto Serif CJK SC", "Songti SC", SimSun, serif';
  const sans = '"Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif';
  const mono = 'Consolas, "Liberation Mono", monospace';
  const latin = 'Georgia, "Times New Roman", serif';

  // Source pixels in each 640 × 800 museum photograph.
  const details = {
    '001': { x: 225, y: 310, width: 323, caption: '黑彩鹿首与角枝' },
    '002': { x: 173, y: 410, width: 311, caption: '青釉下的莲瓣与叶脉' },
    '003': { x: 81, y: 352, width: 310, caption: '钴蓝鱼首与鳞纹' }
  };

  function canvasOf(width, height) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    return canvas;
  }

  function text(ctx, content, x, y, font, color, align = 'left') {
    ctx.font = font;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.fillText(content, x, y);
  }

  function line(ctx, x1, y1, x2, y2, color, width = 1) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  }

  function proofImage(image, game) {
    const art = canvasOf(640, 800);
    const ctx = art.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(image, 0, 0, art.width, art.height);

    // Measure the fired object itself. Transparent margins are outside the scale.
    const { data } = ctx.getImageData(0, 0, art.width, art.height);
    let top = art.height;
    let bottom = -1;
    for (let y = 0; y < art.height; y++) {
      for (let x = 0; x < art.width; x++) {
        if (data[(y * art.width + x) * 4 + 3] > 128) {
          top = Math.min(top, y);
          bottom = y + 1;
          break;
        }
      }
    }
    if (bottom <= top) throw new Error('未能读取器物轮廓');

    const seams = new Path2D();
    for (const { polygon } of game.pieces) {
      seams.moveTo(polygon[0].x, polygon[0].y);
      for (const p of polygon.slice(1)) seams.lineTo(p.x, p.y);
      seams.closePath();
    }
    ctx.globalCompositeOperation = 'source-atop';
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(54, 35, 24, 0.57)';
    ctx.lineWidth = 1.55;
    ctx.stroke(seams);
    ctx.translate(-0.38, -0.44);
    ctx.strokeStyle = 'rgba(248, 223, 176, 0.68)';
    ctx.lineWidth = 0.76;
    ctx.stroke(seams);
    return { art, top, bottom };
  }

  function header(ctx) {
    ctx.save();
    ctx.translate(68, 56);
    ctx.scale(1.12, 1.12);
    ctx.fillStyle = russet;
    ctx.fill(new Path2D('M12 2h16v4l-3 2v4c0 2 7 4 9 9 3 7-2 14-9 18v2H15v-2C8 35 3 28 6 21c2-5 9-7 9-9V8l-3-2z'));
    ctx.lineWidth = 1.7;
    ctx.strokeStyle = paper;
    ctx.stroke(new Path2D('m23 5-5 11 5 7-7 6 3 11'));
    ctx.lineWidth = 0.9;
    ctx.stroke(new Path2D('M14 5h12M14 38h12'));
    ctx.restore();
    text(ctx, '合器', 126, 99, '650 46px ' + display, ink);
    line(ctx, 249, 63, 249, 96, rule);
    text(ctx, 'The Sherd Room', 274, 93, 'italic 34px ' + latin, muted);
    text(ctx, '修复图版', 1526, 77, '650 29px ' + display, ink, 'right');
    text(ctx, 'CONSERVATION PLATE', 1526, 102, '17px ' + mono, muted, 'right');
    line(ctx, 74, 128, 1526, 128, ink, 1.6);
  }

  function frontView(ctx, proof, height) {
    const panel = { x: 74, y: 169, w: 855, h: 873 };
    const { art, top, bottom } = proof;
    const scale = 752 / (bottom - top);
    const baseY = 981;
    const gradient = ctx.createRadialGradient(423, 472, 40, 449, 532, 620);
    gradient.addColorStop(0, '#3d5548');
    gradient.addColorStop(0.72, '#294338');
    gradient.addColorStop(1, '#233c33');
    ctx.fillStyle = gradient;
    ctx.fillRect(panel.x, panel.y, panel.w, panel.h);
    ctx.drawImage(art, 474 - art.width * scale / 2, baseY - bottom * scale,
      art.width * scale, art.height * scale);

    // The top and bottom endpoints correspond to the visible lip and foot.
    const rulerX = 851;
    const topY = baseY - 752;
    line(ctx, rulerX, topY, rulerX, baseY, '#afbc9f');
    for (let cm = 0; cm <= height; cm++) {
      const y = baseY - 752 * cm / height;
      const major = cm % 5 === 0;
      const endpoint = cm === height;
      line(ctx, rulerX, y, rulerX + (major || endpoint ? 15 : 7), y, '#bec8ad');
      if (cm === 0 || endpoint || (major && height - cm > 2)) {
        text(ctx, String(cm), rulerX + 22, y + 6, '17px ' + mono, '#e1e5cd');
      }
    }
    text(ctx, 'cm', rulerX, baseY + 32, '17px ' + mono, '#d5dcc2');
    text(ctx, 'A', 102, 212, '20px ' + mono, '#e5e4ca');
    line(ctx, 126, 203, 163, 203, '#a1af94');
    text(ctx, '正视图', 175, 211, '20px ' + sans, '#e5e4ca');
  }

  function seal(ctx) {
    ctx.save();
    ctx.translate(1421, 187);
    ctx.rotate(-0.057);
    ctx.strokeStyle = russet;
    ctx.lineWidth = 2.2;
    ctx.strokeRect(0, 0, 103, 42);
    ctx.lineWidth = 0.8;
    ctx.strokeRect(3, 3, 97, 36);
    text(ctx, '已修复', 52, 30, '650 24px ' + display, russet, 'center');
    ctx.restore();
  }

  function entry(ctx, item, proof, count) {
    const left = 987;
    const right = 1526;
    const width = right - left;
    const detail = details[item.code] || { x: 177, y: 342, width: 300, caption: '器腹纹样' };
    line(ctx, left, 206, left + 37, 206, russet, 3);
    text(ctx, '器物档案', left + 51, 214, '23px ' + sans, russet);
    seal(ctx);
    text(ctx, item.name, left - 2, 320, '650 76px ' + display, ink);
    text(ctx, item.english, left, 370, 'italic 39px ' + latin, muted);
    line(ctx, left, 405, right, 405, ink, 1.6);

    const rows = [['胎釉', item.material], ['器高', String(item.height) + ' cm'], ['拼合陶片', count + ' 片']];
    rows.forEach(([label, value], index) => {
      const y = 450 + index * 60;
      text(ctx, label, left, y, '21px ' + sans, muted);
      text(ctx, value, right, y, '25px ' + sans, ink, 'right');
      line(ctx, left, y + 16, right, y + 16, rule);
    });

    text(ctx, 'B', left, 670, '20px ' + mono, russet);
    line(ctx, left + 24, 663, left + 61, 663, russet);
    text(ctx, '腹部纹样', left + 73, 670, '22px ' + sans, ink);
    const cropHeight = 275;
    const magnification = (width / detail.width) / (752 / (proof.bottom - proof.top));
    text(ctx, magnification.toFixed(1) + '×', right, 670, '20px ' + mono, muted, 'right');
    const cropY = 693;
    ctx.fillStyle = '#294338';
    ctx.fillRect(left, cropY, width, cropHeight);
    ctx.drawImage(proof.art, detail.x, detail.y, detail.width, detail.width * cropHeight / width,
      left, cropY, width, cropHeight);
    text(ctx, detail.caption, left, 1007, '24px ' + sans, ink);
  }

  window.saveSherdPlate = async function saveSherdPlate(item, image, game) {
    const link = document.createElement('a');
    if (!('download' in link) || typeof URL.createObjectURL !== 'function') {
      throw new Error('当前浏览器不支持保存图版');
    }
    if (image.decode) await image.decode();
    if (document.fonts) {
      await document.fonts.load('650 76px "Sherd Display"', item.name + '合器已修复修复图版').catch(() => []);
    }

    const proof = proofImage(image, game);
    const canvas = canvasOf(1600, 1200);
    const ctx = canvas.getContext('2d', { alpha: false });
    ctx.imageSmoothingQuality = 'high';
    ctx.fillStyle = paper;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    header(ctx);
    frontView(ctx, proof, item.height);
    entry(ctx, item, proof, game.pieces.length);
    line(ctx, 74, 1086, 1526, 1086, ink, 1.6);
    text(ctx, '游戏原创器物 · 数字拼合记录', 74, 1143, '22px ' + sans, muted);
    text(ctx, 'SR / ' + item.code, 1526, 1143, '24px ' + mono, ink, 'right');

    const blob = await new Promise((resolve, reject) => canvas.toBlob(result => {
      if (result) resolve(result);
      else reject(new Error('图版生成失败'));
    }, 'image/png'));
    const url = URL.createObjectURL(blob);
    try {
      link.href = url;
      link.download = '合器-SR' + item.code + '-' + item.name + '-修复图版.png';
      document.body.append(link);
      link.click();
    } finally {
      link.remove();
      // Some browsers consume the download after the click handler returns.
      window.setTimeout(() => URL.revokeObjectURL(url), 60000);
    }
  };
})();
