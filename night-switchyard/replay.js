/* Offline GIF89a exporter. The encoder and palette are built in the browser. */
(() => {
  'use strict';

  const WIDTH = 560, HEIGHT = 324, HEADER = 36, SCENE = 252;
  const paper = '#eee3cb', ink = '#1b2832', brass = '#ffd099';
  const pad = value => String(value).padStart(2, '0');
  const list = cars => cars.map(pad).join(' · ');
  const cjk = '"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif';
  const mono = '"Courier New",monospace';

  // Median-cut a five-bit RGB histogram from the opening scene. The same table
  // colors every frame, so windows, type and dusk tones stay steady in motion.
  function makePalette(data) {
    const points = new Map();
    for (let i = 0; i < data.length; i += 4) {
      const r = data[i], g = data[i+1], b = data[i+2];
      const key = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3);
      let point = points.get(key);
      if (!point) {
        point = { rgb: [0, 0, 0], count: 0 };
        points.set(key, point);
      }
      point.count++;
      point.rgb[0] += r; point.rgb[1] += g; point.rgb[2] += b;
    }
    for (const point of points.values()) point.rgb = point.rgb.map(sum => sum / point.count);
    function box(items) {
      const lo = [255,255,255], hi = [0,0,0];
      let count = 0;
      for (const point of items) {
        count += point.count;
        for (let c = 0; c < 3; c++) {
          lo[c] = Math.min(lo[c], point.rgb[c]); hi[c] = Math.max(hi[c], point.rgb[c]);
        }
      }
      const range = hi.map((v, c) => v - lo[c]);
      const axis = range.indexOf(Math.max(...range));
      return { items, count, axis, priority: range[axis] * Math.sqrt(count) };
    }
    const boxes = [box(Array.from(points.values()))];
    while (boxes.length < 256) {
      let split = 0;
      for (let i = 1; i < boxes.length; i++) if (boxes[i].priority > boxes[split].priority) split = i;
      const selected = boxes[split];
      if (!selected.priority) break;
      const { items, axis, count } = selected;
      items.sort((a,b) => a.rgb[axis] - b.rgb[axis]);
      let half = 0, cut = 0;
      while (cut < items.length - 1 && half < count / 2) half += items[cut++].count;
      boxes[split] = box(items.slice(0, cut));
      boxes.push(box(items.slice(cut)));
    }
    const table = new Uint8Array(768);
    for (let i = 0; i < boxes.length; i++) {
      const { items, count } = boxes[i];
      for (let c = 0; c < 3; c++)
        table[3*i+c] = Math.round(items.reduce((sum, point) => sum + point.rgb[c] * point.count, 0) / count);
    }
    const lut = new Int16Array(32768).fill(-1);
    function index(data, output) {
      for (let i = 0, p = 0; p < output.length; p++, i+=4) {
        const r = data[i], g = data[i+1], b = data[i+2];
        const key = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3);
        let color = lut[key];
        if (color < 0) {
          let best = Infinity;
          for (let j = 0; j < boxes.length; j++) {
            const dr = r-table[3*j], dg = g-table[3*j+1], db = b-table[3*j+2];
            const error = 2*dr*dr + 3*dg*dg + db*db;
            if (error < best) { best = error; color = j; }
          }
          lut[key] = color;
        }
        output[p] = color;
      }
    }
    return { table, index };
  }

  function bounds(frame, previous) {
    if (!previous) return { x:0, y:0, width:WIDTH, height:HEIGHT };
    let left = WIDTH, right = -1, top = HEIGHT, bottom = -1;
    for (let y = 0, i = 0; y < HEIGHT; y++) {
      for (let x = 0; x < WIDTH; x++, i++) {
        if (frame[i] === previous[i]) continue;
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        bottom = y;
      }
    }
    if (right < 0) return { x:0, y:0, width:1, height:1 };
    return { x:left, y:top, width:right-left+1, height:bottom-top+1 };
  }

  // GIF uses least-significant-bit-first LZW codes, starting with an 8-bit palette.
  function compress(frame, area) {
    const bytes = [], dictionary = new Map();
    let bits = 0, pending = 0, width = 9, next = 258, prefix = -1;
    function emit(code) {
      pending |= code << bits;
      bits += width;
      while (bits >= 8) { bytes.push(pending & 255); pending >>>= 8; bits -= 8; }
    }
    function grow() {
      // The decoder learns each phrase one output code later than the encoder.
      if (next === (1 << width) && width < 12) width++;
    }
    emit(256);
    for (let y = area.y; y < area.y+area.height; y++) {
      const begin = y*WIDTH + area.x;
      for (let i = begin; i < begin+area.width; i++) {
        const pixel = frame[i];
        if (prefix < 0) { prefix = pixel; continue; }
        const key = (prefix << 8) | pixel;
        const found = dictionary.get(key);
        if (found !== undefined) { prefix = found; continue; }
        emit(prefix);
        grow();
        if (next < 4096) dictionary.set(key, next++);
        else { emit(256); dictionary.clear(); next = 258; width = 9; }
        prefix = pixel;
      }
    }
    emit(prefix); grow(); emit(257);
    if (bits) bytes.push(pending & 255);
    return Uint8Array.from(bytes);
  }

  const word = n => [n & 255, (n >> 8) & 255];
  function frameParts(parts, data, area, delay) {
    parts.push(Uint8Array.from([
      0x21, 0xf9, 4, 4, ...word(delay), 0, 0, // Keep drawn pixels between frames.
      0x2c, ...word(area.x), ...word(area.y), ...word(area.width), ...word(area.height), 0, 8
    ]));
    const block = compress(data, area);
    for (let i = 0; i < block.length; i+=255) {
      const portion = block.subarray(i, i+255);
      parts.push(Uint8Array.of(portion.length), portion);
    }
    parts.push(Uint8Array.of(0));
  }

  function label(ctx, text, x, y, font, color, align = 'left') {
    ctx.font = font;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.fillText(text, x, y);
  }

  function painter(level, steps) {
    const canvas = document.createElement('canvas');
    const scene = document.createElement('canvas');
    canvas.width = WIDTH; canvas.height = HEIGHT;
    scene.width = 800; scene.height = 360;
    const ctx = canvas.getContext('2d', { willReadFrequently:true });
    ctx.imageSmoothingEnabled = false;
    ctx.textBaseline = 'middle';
    ctx.fillStyle = ink;
    ctx.fillRect(0,0,WIDTH,HEADER);
    const index = YardEngine.levels.findIndex(item => item.id === level.id) + 1;
    label(ctx, 'NS / ' + pad(index), 12, 19, 'bold 15px '+mono, brass);
    label(ctx, '夜班调车场　' + level.name, 97, 18, 'bold 16px '+cjk, paper);
    label(ctx, 'A 道　' + list(level.target), WIDTH-12, 18, 'bold 13px '+cjk, paper, 'right');
    return function paint(state, track, motion, number, caption, complete) {
      YardArt.draw(scene, state, { track, motion });
      ctx.drawImage(scene, 0, HEADER, WIDTH, SCENE);
      const base = HEADER + SCENE;
      ctx.fillStyle = paper; ctx.fillRect(0, base, WIDTH, HEIGHT-base);
      ctx.fillStyle = complete ? '#60856c' : '#b76246'; ctx.fillRect(0, base, 5, HEIGHT-base);
      label(ctx, pad(number)+' / '+pad(steps), 15, base+19, 'bold 15px '+mono, ink);
      label(ctx, caption, steps > 999 ? 147 : steps > 99 ? 116 : 98, base+18, 'bold 15px '+cjk, ink);
      return ctx.getImageData(0,0,WIDTH,HEIGHT).data;
    };
  }

  function framesFor(steps) {
    if (steps <= 32) return [[0.24,13], [0.50,18], [0.66,13], [0.83,13], [1,40]];
    if (steps <= 96) return [[0.39,15], [0.66,16], [1,35]];
    return [[1,45]];
  }

  async function exportGif({ level, history, endState, onProgress = () => {} }) {
    const steps = history.length;
    const sampleCount = Math.min(steps, 256);
    const poses = framesFor(steps);
    const totalFrames = 2 + sampleCount * poses.length;
    const paint = painter(level, steps);
    const first = history[0]?.state || endState;
    const raw = paint(first, history[0]?.move.track || 0, null, 0,
      steps > 256 ? '调车记录摘录　/　开班' : '调车记录　/　开班', false);
    const palette = makePalette(raw);
    const parts = [
      new TextEncoder().encode('GIF89a'),
      Uint8Array.from([...word(WIDTH), ...word(HEIGHT), 0xf7, 0, 0]),
      palette.table, Uint8Array.from([0x21,0xff,11]), new TextEncoder().encode('NETSCAPE2.0'),
      Uint8Array.from([3,1,0,0,0]) // Loop the print continuously.
    ];
    let previous = null, current = new Uint8Array(WIDTH*HEIGHT);
    let frames = 0, lastYield = performance.now();
    function add(data, delay) {
      palette.index(data, current);
      frameParts(parts, current, bounds(current, previous), delay);
      const old = previous;
      previous = current; current = old || new Uint8Array(WIDTH*HEIGHT);
      onProgress(++frames / totalFrames);
    }
    onProgress(0);
    add(raw,91);
    for (let s = 0; s < sampleCount; s++) {
      // Long shifts retain an evenly spaced sample including their last move.
      const i = sampleCount === steps ? s : Math.round(s*(steps-1)/(sampleCount-1));
      const { state, move } = history[i];
      const next = history[i+1]?.state || endState;
      const pull = move.dir === 'pull';
      const cars = pull ? state.tracks[move.track].slice(0,move.count) : state.head.slice(-move.count);
      const caption = (steps > 256 ? '摘录　' : '') + 'ABC'[move.track] + ' 道'
        + (pull ? '拉出　' : '推入　') + list(cars) + ' 号车';
      for (const [progress, delay] of poses) {
        const motion = progress === 1 ? null : { from:state, to:next, move, progress };
        add(paint(next, move.track, motion, i+1, caption, false), delay);
        if (performance.now() - lastYield > 28) {
          await new Promise(resolve => setTimeout(resolve, 0));
          lastYield = performance.now();
        }
      }
    }
    add(paint(endState, 0, null, steps, '编组完成　/　A 道准予发车', true), 175);
    parts.push(Uint8Array.of(0x3b));
    return new Blob(parts, { type:'image/gif' });
  }

  globalThis.YardReplay = { exportGif };
})();
