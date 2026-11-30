(() => {
  'use strict';

  let audio = null;
  let voice = null;
  let closeTimer = null;
  const tracks = new Map();

  function makeTrack(context, scene) {
    // An eight-second stereo loop. The overlap preserves room tone across the splice.
    const rate = 24000;
    const length = rate * 8;
    const overlap = Math.round(rate * 0.08);
    const channels = [new Float32Array(length + overlap), new Float32Array(length + overlap)];
    let seed = 472931;
    const random = () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 2147483648 - 1;
    };
    let lowL = 0,
      lowR = 0,
      midL = 0,
      midR = 0;
    const tau = Math.PI * 2;

    for (let i = 0; i < channels[0].length; i++) {
      const t = i / rate;
      const noiseL = random(),
        noiseR = random();
      lowL += (noiseL - lowL) * 0.023;
      lowR += (noiseR - lowR) * 0.023;
      midL += (noiseL - midL) * 0.22;
      midR += (noiseR - midR) * 0.22;
      const turn = (t * 18 + 0.012 * Math.sin(tau * t * 0.5)) % 1;
      const click = Math.exp(-19 * turn);
      const motor = 0.033 * Math.sin(tau * 54 * t) + 0.012 * Math.sin(tau * 108 * t);
      const gate = click * (0.045 * Math.sin(tau * 465 * t) + 0.19 * (midL - lowL));
      let left = motor + gate + 0.025 * midL;
      let right = 0.8 * motor + 0.65 * gate + 0.036 * midR;

      if (scene === 'ferry') {
        const wash = 0.18 + 0.14 * Math.sin(tau * (t / 4 - 0.17));
        const hornTime = (t - 3.0) / 2.3;
        const horn =
          hornTime > 0 && hornTime < 1
            ? Math.sin(Math.PI * hornTime) ** 3 *
              (0.048 * Math.sin(tau * 137.5 * t) + 0.016 * Math.sin(tau * 206.25 * t))
            : 0;
        left += wash * lowL + horn * 0.58;
        right += (0.4 - wash * 0.5) * lowR + horn;
      } else if (scene === 'press') {
        const drum = (t * 1.5) % 1;
        const paper = Math.sin(Math.PI * drum) ** 7;
        const contact = Math.exp(-16 * drum);
        left += 0.14 * paper * (midL - lowL) + contact * 0.072 * Math.sin(tau * 96 * t);
        right += 0.21 * paper * (midR - lowR) + contact * 0.047 * Math.sin(tau * 96 * t);
      } else {
        const breeze = 0.19 + 0.07 * Math.sin((tau * t) / 8);
        const cricketTime = ((t + 0.5) % 4) / 1.35;
        const cricket =
          cricketTime < 1
            ? 0.01 *
              Math.sin(Math.PI * cricketTime) ** 3 *
              Math.sin(Math.PI * 6 * t) ** 4 *
              Math.sin(tau * 1860 * t)
            : 0;
        left += breeze * lowL + cricket;
        right += breeze * lowR + cricket * 0.28;
      }
      channels[0][i] = left;
      channels[1][i] = right;
    }

    const buffer = context.createBuffer(2, length, rate);
    channels.forEach((samples, channel) => {
      const output = buffer.getChannelData(channel);
      output.set(samples.subarray(0, length));
      for (let i = 0; i < overlap; i++) {
        const mix = i / overlap;
        output[i] = samples[length + i] * (1 - mix) + samples[i] * mix;
      }
    });
    return buffer;
  }

  function closeWhenIdle() {
    if (closeTimer !== null) return;
    closeTimer = setTimeout(() => {
      closeTimer = null;
      if (voice || !audio) return;
      const context = audio;
      audio = null;
      if (context.state !== 'closed') context.close().catch(() => {});
    }, 240);
  }

  function fadeOut() {
    if (!voice) return;
    const { context, source, gain, start } = voice;
    voice = null;
    const now = context.currentTime;
    const level = 0.72 * Math.min(1, Math.max(0, (now - start) / 0.32));
    gain.gain.cancelScheduledValues(now);
    gain.gain.setValueAtTime(level, now);
    gain.gain.linearRampToValueAtTime(0, now + 0.15);
    source.stop(now + 0.16);
  }

  function sound(on, caseId) {
    if (!on) {
      fadeOut();
      if (audio) closeWhenIdle();
      return;
    }
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return;
    const scene = caseId === 'ferry' || caseId === 'press' ? caseId : 'cinema';
    const contextResume = (context) => {
      if (context.state === 'running') return;
      context.resume().catch(() => {
        if (voice?.context === context && context.state !== 'running') sound(false);
      });
    };
    try {
      clearTimeout(closeTimer);
      closeTimer = null;
      if (!audio || audio.state === 'closed') audio = new Audio();
      contextResume(audio);
      if (voice?.scene === scene) return;
      fadeOut();
      if (!tracks.has(scene)) tracks.set(scene, makeTrack(audio, scene));
      const source = audio.createBufferSource();
      const gain = audio.createGain();
      source.buffer = tracks.get(scene);
      source.loop = true;
      source.connect(gain);
      gain.connect(audio.destination);
      const start = audio.currentTime;
      gain.gain.setValueAtTime(0, start);
      gain.gain.linearRampToValueAtTime(0.72, start + 0.32);
      source.onended = () => {
        source.disconnect();
        gain.disconnect();
      };
      source.start(start);
      voice = { context: audio, source, gain, start, scene };
    } catch {
      fadeOut();
      if (audio) closeWhenIdle();
    }
  }

  const paper = '#eee8d7';
  const ink = '#211e19';
  const muted = '#665f51';
  const red = '#a33724';
  const serif = '"Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", SimSun, serif';
  const sans = '"PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif';
  const mono = '"Courier New", monospace';
  const num = (value) => String(value).padStart(2, '0');
  const archiveId = (item) => String(item.archiveId || item.year + ' / ' + item.id.toUpperCase());
  const attemptCount = (value) => (Number.isSafeInteger(value) && value > 0 ? value : 0);
  const stampText = (value) => (attemptCount(value) ? '第 ' + num(value) + ' 次校剪' : '修复定本');

  function loadImage(src) {
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error('未能读取底片图像'));
      image.src = new URL(src, document.baseURI).href;
    });
  }

  function paintSheet(item, images, attempts) {
    const canvas = document.createElement('canvas');
    canvas.width = 1600;
    canvas.height = 2272;
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;
    const fill = (x, y, w, h, color) => {
      ctx.fillStyle = color;
      ctx.fillRect(x, y, w, h);
    };
    const type = (content, x, y, font, color = ink, align = 'left') => {
      ctx.font = font;
      ctx.fillStyle = color;
      ctx.textAlign = align;
      ctx.fillText(content, x, y);
    };
    const paragraph = (content, x, y, width, leading, font, color) => {
      ctx.font = font;
      const units =
        typeof Intl.Segmenter === 'function'
          ? Array.from(
              new Intl.Segmenter('zh', { granularity: 'word' }).segment(content),
              (part) => part.segment,
            )
          : Array.from(content);
      const words = [];
      for (const unit of units) {
        if (words.length && /^[，。！？、；：”》）]+$/.test(unit)) words[words.length - 1] += unit;
        else words.push(unit);
      }
      const wrap = (limit) => {
        const lines = [];
        let line = '';
        for (const word of words) {
          if (line && ctx.measureText(line + word).width > limit) {
            lines.push(line);
            line = '';
          }
          line += word;
        }
        if (line) lines.push(line);
        return lines;
      };
      const fullLines = wrap(width);
      const target =
        ctx.measureText(content).width / Math.max(fullLines.length, 1) + ctx.measureText('字').width;
      const lines = wrap(Math.min(width, target));
      const balanced = lines.length === fullLines.length ? lines : fullLines;
      balanced.forEach((line, index) => type(line, x, y + leading * index, font, color));
    };

    fill(0, 0, 1600, 2272, paper);
    // Reprographic grain stays light enough to preserve details in the stills.
    let grain = 983;
    for (let i = 0; i < 24000; i++) {
      grain = (Math.imul(grain, 1664525) + 1013904223) >>> 0;
      const x = grain % 1600;
      grain = (Math.imul(grain, 1664525) + 1013904223) >>> 0;
      fill(x, grain % 2272, (grain % 4) + 1, 1, 'rgba(75,54,25,0.08)');
    }
    // The desk's rewind mark, transferred in the same vermilion as its index numbers.
    ctx.save();
    ctx.translate(90, 64);
    ctx.scale(0.9, 0.9);
    ctx.fillStyle = red;
    ctx.fill(
      new Path2D(
        'M22 2v29L1 16.5 22 2ZM42 2v29L21 16.5 42 2ZM17 12v9l-6.5-4.5L17 12ZM37 12v9l-6.5-4.5L37 12Z',
      ),
      'evenodd',
    );
    ctx.restore();
    type('倒片室  /  CUTBACK ROOM', 136, 91, '600 23px ' + sans);
    type('16 MM    /    ' + archiveId(item), 1510, 91, '600 23px ' + mono, ink, 'right');
    fill(90, 118, 1420, 3, ink);
    type('修复接触印样   /   CONTACT SHEET', 90, 177, '600 26px ' + sans, red);
    type(item.title, 84, 289, '700 101px ' + serif);
    type(item.year, 1512, 284, 'italic 88px Georgia, serif', ink, 'right');
    type(item.english.toUpperCase(), 93, 344, '600 29px ' + mono, muted);
    type(item.location, 1510, 344, '500 27px ' + sans, muted, 'right');

    const frameW = 687;
    const frameH = 432;
    const rowH = 558;
    const cardY = 402;
    item.frames.forEach((frame, index) => {
      const x = index % 2 ? 823 : 90;
      const y = cardY + Math.floor(index / 2) * rowH;
      fill(x, y, frameW, frameH, '#24231e');
      const image = images[index];
      const width = frameW - 64;
      const height = frameH - 16;
      const scale = Math.min(width / image.naturalWidth, height / image.naturalHeight);
      const w = image.naturalWidth * scale,
        h = image.naturalHeight * scale;
      ctx.drawImage(image, x + (frameW - w) / 2, y + (frameH - h) / 2, w, h);
      for (let hole = 0; hole < 10; hole++) {
        const top = y + 18 + hole * 43;
        fill(x + 8, top, 13, 13, paper);
        fill(x + frameW - 21, top, 13, 13, paper);
      }
      type(num(index + 1), x, y + frameH + 55, '700 39px ' + mono, red);
      type(frame.title, x + 78, y + frameH + 56, '700 39px ' + serif);
      type('FR. ' + frame.id, x + frameW, y + frameH + 50, '600 20px ' + mono, muted, 'right');
      type(frame.subtitle, x + 79, y + frameH + 101, '25px ' + sans, muted);
    });

    const x = 823,
      y = cardY + 2 * rowH;
    fill(x, y, frameW, 3, ink);
    type('归档附记', x, y + 74, '700 45px ' + serif);
    type('COLOPHON', x + frameW, y + 69, '700 23px ' + mono, red, 'right');
    paragraph(item.epilogue, x, y + 151, frameW - 14, 55, '34px ' + serif, ink);
    fill(x, y + 421, frameW, 1, muted);
    type('完成顺序', x, y + 473, '600 23px ' + sans, muted);
    type(item.frames.map((f) => f.id).join('  /  '), x + frameW, y + 473, '700 28px ' + mono, ink, 'right');
    type(stampText(attempts), x, y + 526, '600 25px ' + sans, red);

    fill(90, 2118, 1420, 3, ink);
    type('倒片室藏   ·   十六毫米胶片修复记录', 90, 2180, '600 25px ' + serif);
    type('5 FRAMES    /    SHEET 01 OF 01', 1510, 2178, '600 22px ' + mono, muted, 'right');
    return canvas;
  }

  const printStyle = `
    @page { size: A4 portrait; margin: 10mm; }
    * { box-sizing: border-box; }
    html,body { margin: 0; padding: 0; }
    body { background: #eee8d7; color: #211e19; font-family: ${sans}; }
    .sheet { width: 190mm; min-height: 270mm; padding: 4mm 6mm 3mm;
      background: #eee8d7; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
    header,footer,.line,.caption { display: flex; justify-content: space-between; align-items: baseline; gap: 2mm; }
    header,footer { border-color: #211e19; border-style: solid; border-width: 0 0 .45mm; padding-bottom: 2.5mm;
      font: 600 8pt ${mono}; }
    header b { font-family: ${sans}; }
    header b::before { content: ''; display: inline-block; width: 5.1mm; height: 3.5mm; margin-right: 1.8mm; background: #a33724; clip-path: polygon(0 50%,50% 0,50% 44%,100% 0,100% 100%,50% 55%,50% 100%); }
    .kicker { color: #a33724; font-weight: 650; font-size: 9pt; margin: 3.5mm 0 1mm; }
    h1,h2,h3,p,figure { margin: 0; }
    h1 { font: 700 32pt/1.25 ${serif}; }
    .year { font: italic 30pt Georgia, serif; }
    .metadata { margin: 1mm 0 4mm; color: #665f51; font: 600 8.5pt ${sans}; }
    main { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 3mm 5.5mm; }
    figure { break-inside: avoid; }
    .film { height: 51mm; padding: 1.1mm 4.2mm; background: #24231e; position: relative; }
    .film img { width: 100%; height: 100%; display: block; object-fit: contain; }
    .film::before,.film::after { content: ''; position: absolute; top: 2.2mm; bottom: 1mm; width: 1.8mm;
      background: repeating-linear-gradient(to bottom,#eee8d7 0 1.7mm,transparent 1.7mm 5.5mm); }
    .film::before { left: .9mm; } .film::after { right: .9mm; }
    .caption { margin: 1.4mm 0 .8mm; align-items: baseline; }
    h2 { font: 700 12.5pt ${serif}; flex: 1; }
    .caption strong { color: #a33724; font: 700 12pt ${mono}; }
    small { font: 600 6.5pt ${mono}; color: #665f51; }
    figcaption p { color: #665f51; font-size: 8pt; line-height: 1.5; }
    aside { border-top: .45mm solid; padding-top: 4mm; display: flex; flex-direction: column; }
    h3 { font: 700 15pt ${serif}; }
    aside .line small, .stamp { color: #a33724; }
    .note { margin-top: 3mm; font: 10.5pt/1.7 ${serif}; flex: 1; }
    .sequence { padding-top: 2mm; border-top: .2mm solid #665f51; font: 600 8pt ${sans}; }
    .stamp { margin-top: 2mm; font: 650 8pt ${sans}; }
    footer { margin-top: 4mm; padding-top: 2.5mm; border-width: .45mm 0 0; }
    footer b { font-family: ${serif}; }
  `;

  let printFrame;
  let printTimer;
  async function printSheet(item, attempts) {
    clearTimeout(printTimer);
    printFrame?.remove();
    const iframe = document.createElement('iframe');
    iframe.title = '修复接触印样打印';
    iframe.style.cssText = 'position:fixed;left:-10000px;top:0;width:210mm;height:297mm;border:0';
    document.body.append(iframe);
    printFrame = iframe;
    const cleanup = () => {
      iframe.remove();
      if (printFrame === iframe) printFrame = null;
    };
    try {
      const doc = iframe.contentDocument;
      const w = iframe.contentWindow;
      if (!doc || !w || typeof w.print !== 'function') throw new Error('浏览器无法打印印样');
      doc.title = item.title + ' · 修复接触印样';
      doc.documentElement.lang = 'zh-CN';
      const charset = doc.createElement('meta');
      charset.setAttribute('charset', 'utf-8');
      doc.head.prepend(charset);
      const add = (parent, tag, value = '', className = '') => {
        const el = doc.createElement(tag);
        if (className) el.className = className;
        if (value !== '') el.textContent = value;
        parent.append(el);
        return el;
      };
      add(doc.head, 'style', printStyle);
      const sheet = add(doc.body, 'article', '', 'sheet');
      const brand = add(sheet, 'header');
      add(brand, 'b', '倒片室  /  CUTBACK ROOM');
      add(brand, 'span', '16 MM   /   ' + archiveId(item));
      add(sheet, 'p', '修复接触印样   /   CONTACT SHEET', 'kicker');
      const heading = add(sheet, 'div', '', 'line');
      add(heading, 'h1', item.title);
      add(heading, 'span', item.year, 'year');
      const meta = add(sheet, 'div', '', 'line metadata');
      add(meta, 'span', item.english.toUpperCase());
      add(meta, 'span', item.location);
      const grid = add(sheet, 'main');
      const pending = [];
      item.frames.forEach((frame, index) => {
        const figure = add(grid, 'figure');
        const image = add(add(figure, 'div', '', 'film'), 'img');
        image.alt = frame.observation;
        pending.push(
          new Promise((resolve, reject) => {
            image.onload = resolve;
            image.onerror = () => reject(new Error('无法打印底片图像'));
          }),
        );
        image.src = new URL(frame.image, document.baseURI).href;
        const caption = add(figure, 'figcaption');
        const line = add(caption, 'div', '', 'caption');
        add(line, 'strong', num(index + 1));
        add(line, 'h2', frame.title);
        add(line, 'small', 'FR. ' + frame.id);
        add(caption, 'p', frame.subtitle);
      });
      const notes = add(grid, 'aside');
      const head = add(notes, 'div', '', 'line');
      add(head, 'h3', '归档附记');
      add(head, 'small', 'COLOPHON');
      add(notes, 'p', item.epilogue, 'note');
      const seq = add(notes, 'div', '', 'line sequence');
      add(seq, 'span', '完成顺序');
      add(seq, 'b', item.frames.map((f) => f.id).join('  /  '));
      add(notes, 'p', stampText(attempts), 'stamp');
      const foot = add(sheet, 'footer');
      add(foot, 'b', '倒片室藏   ·   十六毫米胶片修复记录');
      add(foot, 'small', '5 FRAMES  /  SHEET 01 OF 01');
      await Promise.all(pending);
      if (doc.fonts) await doc.fonts.ready;
      w.addEventListener('afterprint', () => setTimeout(cleanup, 1000), { once: true });
      w.print();
      // Some browsers omit afterprint. Keep the frame available to slow print previews.
      printTimer = setTimeout(cleanup, 300000);
      return 'print';
    } catch (error) {
      cleanup();
      throw error;
    }
  }

  async function exportSheet(item, attempts = 0) {
    if (!Array.isArray(item?.frames) || item.frames.length !== 5) {
      throw new Error('导出需要一卷完整的五格底片');
    }
    const images = await Promise.all(item.frames.map((frame) => loadImage(frame.image)));
    if (document.fonts) await document.fonts.ready;
    const canvas = paintSheet(item, images, attempts);
    let blob;
    if (canvas?.toBlob && typeof URL.createObjectURL === 'function') {
      try {
        blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
      } catch (error) {
        // Browsers may assign every local photograph its own opaque file origin.
        if (error.name !== 'SecurityError') throw error;
      }
    }
    if (!blob) return printSheet(item, attempts);
    const href = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = href;
    link.download = item.year + '-' + item.title + '-修复接触印样.png';
    document.body.append(link);
    try {
      link.click();
    } finally {
      link.remove();
      setTimeout(() => URL.revokeObjectURL(href), 30000);
    }
    return 'png';
  }

  window.addEventListener('pagehide', () => {
    sound(false);
    clearTimeout(closeTimer);
    if (audio && audio.state !== 'closed') audio.close().catch(() => {});
    audio = null;
  });
  window.CutbackMedia = { sound, exportSheet };
})();
