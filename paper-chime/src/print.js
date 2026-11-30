(() => {
  'use strict';

  // SVG user units equal millimetres on the physical sheet.
  const STRIP_X = 39;
  const STRIP_WIDTH = 41;
  const ROW_MARGIN = 6.5;
  const ROW_SPACING = 2;
  const STEP_LENGTH = 4;
  const STEPS_PER_STRIP = 32;
  const PITCHES = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
    'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6'];
  const ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' };

  function escapeText(value) {
    return String(value)
      .replace(/[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]/gu, '')
      .replace(/[&<>"']/g, character => ENTITIES[character]);
  }

  function text(x, y, content, size, attributes = '') {
    return `<text x="${x}" y="${y}" font-size="${size}" ${attributes}>${escapeText(content)}</text>`;
  }

  function line(x1, y1, x2, y2, className) {
    return `<line class="${className}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`;
  }

  function strip(y, index, total, notes) {
    const firstStep = index * STEPS_PER_STRIP;
    const last = index === total - 1;
    const leader = index === 0 ? 24 : 0;
    const musicX = STRIP_X + leader;
    const musicEnd = musicX + STEPS_PER_STRIP * STEP_LENGTH;
    const right = musicEnd + (last ? 16 : 0);
    const items = [
      text(16, y - 6, `第 ${index + 1} 段   ·   第 ${firstStep + 1}–${firstStep + STEPS_PER_STRIP} 格`, 3.6, 'font-weight="650"'),
      `<rect class="cut" x="${STRIP_X}" y="${y}" width="${right - STRIP_X}" height="${STRIP_WIDTH}"/>`
    ];

    function rowY(pitch) {
      return y + ROW_MARGIN + (PITCHES.length - 1 - pitch) * ROW_SPACING;
    }
    function stepX(step) {
      return musicX + (step - firstStep + 0.5) * STEP_LENGTH;
    }

    for (let pitch = 0; pitch < PITCHES.length; pitch++) {
      const cy = rowY(pitch);
      const labelX = pitch % 2 === 0 ? STRIP_X - 4 : STRIP_X - 10;
      items.push(
        text(labelX, cy + 0.8, PITCHES[pitch], 2.45, 'text-anchor="end"'),
        line(labelX + 0.8, cy, STRIP_X - 0.6, cy, 'grid'),
        line(musicX, cy, musicEnd, cy, 'grid')
      );
    }

    for (let offset = 0; offset < STEPS_PER_STRIP; offset++) {
      const x = stepX(firstStep + offset);
      const barStart = offset % 8 === 0;
      items.push(line(x, rowY(14) - 0.8, x, rowY(0) + 0.8, barStart ? 'bar' : 'grid'));
      if (barStart) {
        items.push(text(x, y + 3.9, `${1 + (firstStep + offset) / 8} 小节`, 2.6));
      }
    }
    for (const [step, pitch] of notes) {
      if (step >= firstStep && step < firstStep + STEPS_PER_STRIP) {
        items.push(`<circle class="punch" cx="${stepX(step)}" cy="${rowY(pitch)}" r="0.69"/>`);
      }
    }

    const middle = y + STRIP_WIDTH / 2;
    if (index === 0) {
      items.push(text(STRIP_X + leader / 2, middle, '起点', 3.7, 'text-anchor="middle"'),
        text(STRIP_X + leader / 2, middle + 4.7, '此端先入', 2.5, 'text-anchor="middle"'));
    } else {
      items.push(text(STRIP_X, y + STRIP_WIDTH + 5, '接缝 A · 左端', 2.9));
    }
    if (last) {
      items.push(text(musicEnd + 8, middle, '终点', 3, 'text-anchor="middle"'));
    } else {
      items.push(text(right, y + STRIP_WIDTH + 5, '接缝 A · 右端', 2.9, 'text-anchor="end"'));
    }
    return items.join('');
  }

  function directions(hasJoin) {
    const x = 221;
    const items = [
      text(x, 49, '打孔与裁切', 4.1, 'font-weight="650"'),
      '<circle cx="222.2" cy="58" r="0.69"/>',
      text(226, 59, '对准黑点中心打孔', 3.2),
      line(x, 67, x + 4, 67, 'outline'),
      text(227, 68, '沿实线外框裁切', 3.2),
      text(x, 82, '模板尺寸', 3.6, 'font-weight="650"'),
      text(x, 90, '纸带宽 41 mm', 3),
      text(x, 96, '相邻音道中心距 2 mm', 3),
      text(x, 102, '外侧音道中心至纸边 6.5 mm', 3),
      text(x, 108, '每个八分音符占 4 mm', 3),
      text(x, 122, '先对照机芯原纸带，核对宽度、', 3),
      text(x, 128, '音道间距及高低音方向。同音', 3),
      text(x, 134, '最短可奏间隔取决于机芯。', 3)
    ];
    if (hasJoin) {
      items.push(text(x, 148, '拼接', 3.6, 'font-weight="650"'),
        text(x, 156, '将两个 A 端平接，音道对齐。', 3),
        text(x, 162, '在背面贴合，避开音孔。', 3));
    }
    return items.join('');
  }

  function calibration() {
    const items = [
      line(16, 177, 281, 177, 'divider'),
      text(16, 187, '打印校准', 4.1, 'font-weight="650"'),
      text(16, 195, '使用 A4 横向、实际大小（100%）打印。用直尺核对右侧标尺全长为 50 mm。', 3.3),
      text(221, 186, '0', 2.9, 'text-anchor="middle"'),
      text(271, 186, '50 mm', 2.9, 'text-anchor="middle"'),
      line(221, 194, 271, 194, 'calibration')
    ];
    for (let mm = 0; mm <= 50; mm++) {
      const height = mm % 10 === 0 ? 4.5 : mm % 5 === 0 ? 3 : 1.5;
      items.push(line(221 + mm, 194 - height, 221 + mm, 194, 'ruler-tick'));
    }
    return items.join('');
  }

  function pages(score = {}) {
    const steps = score.steps === 64 ? 64 : 32;
    const total = steps / STEPS_PER_STRIP;
    const title = String(score.title || '未命名纸带');
    const characters = Array.from(title);
    const heading = characters.length > 27 ? characters.slice(0, 26).join('') + '…' : title;
    const notes = [];
    const taken = new Set();
    for (const note of Array.isArray(score.notes) ? score.notes : []) {
      if (!Array.isArray(note)) continue;
      const [step, pitch] = note;
      if (!Number.isInteger(step) || step < 0 || step >= steps ||
          !Number.isInteger(pitch) || pitch < 0 || pitch >= PITCHES.length) continue;
      const position = step * PITCHES.length + pitch;
      if (!taken.has(position)) {
        notes.push([step, pitch]);
        taken.add(position);
      }
    }

    const sheet = [
      '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" xml:lang="zh-CN" role="img">',
      `<title>${escapeText(title)} · 纸带打孔图</title>`,
      '<desc>从起点端送入机芯，按段号排列纸带。黑点标示打孔中心。</desc>',
      `<style>
        text { font-family: Arial, "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif; fill: #202724; }
        .grid { stroke: #b9bdba; stroke-width: .13; }
        .bar { stroke: #878e88; stroke-width: .20; }
        .cut, .outline { fill: none; stroke: #202724; stroke-width: .28; }
        .divider { stroke: #67716a; stroke-width: .24; }
        .punch { fill: #111; }
        .calibration, .ruler-tick { stroke: #202724; stroke-width: .20; stroke-linecap: butt; }
      </style>`,
      '<rect width="297" height="210" fill="white"/>',
      text(16, 15, '15 音纸带打孔图', 3.7),
      text(16, 29, heading, 6.8, 'font-weight="650"'),
      text(281, 16, 'A4 横向    /    1∶1', 3.3, 'text-anchor="end"'),
      text(281, 29, `C4–C6    ·    ${steps} 格    ·    ${total} 段`, 3.4, 'text-anchor="end"'),
      line(16, 37, 281, 37, 'divider'),
      strip(54, 0, total, notes)
    ];
    if (total === 2) sheet.push(strip(122, 1, total, notes));
    sheet.push(directions(total === 2), calibration(), '</svg>');
    return [sheet.join('')];
  }

  function open(score) {
    const preview = window.open('', '_blank');
    if (!preview) return false;
    const sheets = pages(score).map(svg => '<div class="sheet">' + svg + '</div>').join('');
    const doc = preview.document;
    doc.open();
    doc.write(`<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1"><title>纸带打印</title>
      <style>
        @page { size: A4 landscape; margin: 0; }
        * { box-sizing: border-box; }
        body { margin: 0; background: #ededeb; color: #242a24; font: 15px system-ui, sans-serif; }
        header { display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
          gap: 12px; padding: 12px; background: #f8f9f6; }
        button { padding: 8px 20px; font: inherit; cursor: pointer; }
        .sheet { width: min(297mm, 100%); aspect-ratio: 297 / 210; margin: 12px auto; background: white; }
        .sheet svg { display: block; width: 100%; height: 100%; }
        @media print {
          body { background: white; }
          header { display: none; }
          .sheet { width: 297mm; height: 210mm; margin: 0; break-inside: avoid; }
          .sheet + .sheet { break-before: page; }
        }
      </style></head><body><header><button type="button">打印纸带</button>
      <span>A4 横向 · 实际大小 100% · 关闭页眉页脚</span></header><main>${sheets}</main></body></html>`);
    doc.close();
    doc.title = (score.title || '未命名纸带') + ' · 纸带打印';

    let printRequested = false;
    const print = () => {
      if (preview.closed) return;
      printRequested = true;
      preview.focus();
      preview.print();
    };
    doc.querySelector('button').addEventListener('click', print);
    const ready = doc.fonts ? doc.fonts.ready : Promise.resolve();
    ready.then(() => {
      if (preview.closed) return;
      preview.requestAnimationFrame(() => preview.requestAnimationFrame(() => {
        if (!printRequested) print();
      }));
    });
    return true;
  }

  globalThis.ChimePrint = Object.freeze({ pages, open });
})();
