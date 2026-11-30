(() => {
  'use strict';

  const stageWidth = 1000;
  const stageHeight = 490;
  const gifWidth = 600;
  const gifHeight = 294;
  const framesPerSecond = 8;
  const yieldToBrowser = () => new Promise(resolve => setTimeout(resolve, 0));

  function surface(width, height, readPixels) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d', { willReadFrequently: readPixels });
    if (!ctx) throw new Error('浏览器无法创建画布。');
    return ctx;
  }

  async function paint(ctx, svgText, background) {
    const { width, height } = ctx.canvas;
    const url = URL.createObjectURL(new Blob([svgText], { type: 'image/svg+xml;charset=utf-8' }));
    try {
      const img = new Image();
      await new Promise((resolve, reject) => {
        img.onload = resolve;
        img.onerror = () => reject(new Error('无法读取幕布图像。'));
        img.src = url;
      });
      ctx.clearRect(0, 0, width, height);
      if (background) {
        ctx.fillStyle = background;
        ctx.fillRect(0, 0, width, height);
      }
      ctx.drawImage(img, 0, 0, width, height);
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  async function png(svgText) {
    const ctx = surface(stageWidth, stageHeight, false);
    await paint(ctx, svgText);
    return new Promise((resolve, reject) => {
      ctx.canvas.toBlob(blob => {
        if (blob) resolve(blob);
        else reject(new Error('PNG 导出失败。'));
      }, 'image/png');
    });
  }

  // Six bits per channel retain the small changes in the backlit paper.
  function colorKey(r, g, b) {
    return (r >> 2) << 12 | (g >> 2) << 6 | (b >> 2);
  }

  function sampleColors(histogram, pixels) {
    for (let p = 0; p < pixels.length; p += 4) {
      const r = pixels[p], g = pixels[p + 1], b = pixels[p + 2];
      const key = colorKey(r, g, b);
      let bin = histogram.get(key);
      if (!bin) {
        bin = { count: 0, rgb: [0, 0, 0] };
        histogram.set(key, bin);
      }
      bin.count++;
      bin.rgb[0] += r;
      bin.rgb[1] += g;
      bin.rgb[2] += b;
    }
  }

  function colorBox(colors) {
    const sums = [0, 0, 0], squares = [0, 0, 0];
    let weight = 0;
    for (const color of colors) {
      weight += color.weight;
      for (let c = 0; c < 3; c++) {
        const value = color.rgb[c];
        sums[c] += value * color.weight;
        squares[c] += value * value * color.weight;
      }
    }
    const variance = sums.map((sum, c) => squares[c] - sum * sum / weight);
    const axis = variance.indexOf(Math.max(...variance));
    return { colors, axis, weight, score: colors.length > 1 ? variance[axis] : -1 };
  }

  function buildPalette(histogram) {
    const colors = Array.from(histogram.values());
    for (const color of colors) {
      color.rgb = color.rgb.map(sum => sum / color.count);
      // Keep small costume details visible against the much larger paper backdrop.
      color.weight = Math.sqrt(color.count);
    }
    const boxes = [colorBox(colors)];
    while (boxes.length < 256) {
      let best = 0;
      for (let i = 1; i < boxes.length; i++) {
        if (boxes[i].score > boxes[best].score) best = i;
      }
      const box = boxes[best];
      if (box.colors.length === 1) break;
      box.colors.sort((a, b) => a.rgb[box.axis] - b.rgb[box.axis]);
      let cut = 0, weight = 0;
      while (cut < box.colors.length - 1 && weight < box.weight / 2) {
        weight += box.colors[cut++].weight;
      }
      boxes[best] = colorBox(box.colors.slice(0, cut));
      boxes.push(colorBox(box.colors.slice(cut)));
    }
    return boxes.map(box => {
      const sum = [0, 0, 0];
      let count = 0;
      for (const color of box.colors) {
        count += color.count;
        for (let c = 0; c < 3; c++) sum[c] += color.rgb[c] * color.count;
      }
      return sum.map(value => Math.round(value / count));
    });
  }

  function paletteMapper(palette, histogram) {
    const lookup = new Uint16Array(1 << 18);
    return pixels => {
      const indices = new Uint8Array(pixels.length / 4);
      for (let i = 0; i < indices.length; i++) {
        const p = i * 4;
        const key = colorKey(pixels[p], pixels[p + 1], pixels[p + 2]);
        if (!lookup[key]) {
          const rgb = histogram.get(key)?.rgb ||
            [(key >> 12) * 4 + 1.5, (key >> 6 & 63) * 4 + 1.5, (key & 63) * 4 + 1.5];
          let closest = 0, smallest = Infinity;
          for (let j = 0; j < palette.length; j++) {
            const dr = rgb[0] - palette[j][0];
            const dg = rgb[1] - palette[j][1];
            const db = rgb[2] - palette[j][2];
            const distance = 3 * dr * dr + 4 * dg * dg + 2 * db * db;
            if (distance < smallest) { closest = j; smallest = distance; }
          }
          lookup[key] = closest + 1;
        }
        indices[i] = lookup[key] - 1;
      }
      return indices;
    };
  }

  function changedArea(current, previous) {
    if (!previous) return { x: 0, y: 0, width: gifWidth, height: gifHeight };
    let left = gifWidth, right = -1, top = gifHeight, bottom = -1;
    for (let y = 0, i = 0; y < gifHeight; y++) {
      for (let x = 0; x < gifWidth; x++, i++) {
        if (current[i] === previous[i]) continue;
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        bottom = y;
      }
    }
    if (right < left) return { x: 0, y: 0, width: 1, height: 1 };
    return { x: left, y: top, width: right - left + 1, height: bottom - top + 1 };
  }

  function compress(indices, area) {
    const bytes = new Uint8Array(area.width * area.height * 2 + 16);
    const dictionary = new Map();
    const clear = 256, stop = 257;
    let codeSize = 9, nextCode = 258, bits = 0, pending = 0, length = 0;
    function write(code) {
      pending |= code << bits;
      bits += codeSize;
      while (bits >= 8) {
        bytes[length++] = pending & 255;
        pending >>>= 8;
        bits -= 8;
      }
    }
    function writePrefix(prefix) {
      write(prefix);
      // The decoder creates its dictionary entry one emitted code later.
      if (nextCode === 1 << codeSize && codeSize < 12) codeSize++;
    }
    write(clear);
    let prefix = -1;
    for (let y = area.y; y < area.y + area.height; y++) {
      const start = y * gifWidth + area.x;
      for (let i = start; i < start + area.width; i++) {
        const pixel = indices[i];
        if (prefix < 0) { prefix = pixel; continue; }
        const key = prefix << 8 | pixel;
        const code = dictionary.get(key);
        if (code !== undefined) { prefix = code; continue; }
        writePrefix(prefix);
        if (nextCode < 4096) {
          dictionary.set(key, nextCode++);
        } else {
          write(clear);
          dictionary.clear();
          codeSize = 9;
          nextCode = 258;
        }
        prefix = pixel;
      }
    }
    writePrefix(prefix);
    write(stop);
    if (bits) bytes[length++] = pending & 255;
    return bytes.subarray(0, length);
  }

  const short = value => [value & 255, value >> 8 & 255];
  const ascii = text => Array.from(text, char => char.charCodeAt(0));

  function gifHeader(palette) {
    const table = new Uint8Array(256 * 3);
    palette.forEach((rgb, i) => table.set(rgb, i * 3));
    return Uint8Array.from([
      ...ascii('GIF89a'), ...short(gifWidth), ...short(gifHeight), 0xf7, 0, 0,
      ...table, 0x21, 0xff, 11, ...ascii('NETSCAPE2.0'), 3, 1, 0, 0, 0
    ]);
  }

  function gifFrame(indices, previous, delay) {
    const area = changedArea(indices, previous);
    const codes = compress(indices, area);
    const header = [
      0x21, 0xf9, 4, 4, ...short(delay), 0, 0,
      0x2c, ...short(area.x), ...short(area.y), ...short(area.width), ...short(area.height), 0, 8
    ];
    const frame = new Uint8Array(header.length + codes.length + Math.ceil(codes.length / 255) + 1);
    frame.set(header);
    let offset = header.length;
    for (let i = 0; i < codes.length; i += 255) {
      const block = codes.subarray(i, i + 255);
      frame[offset++] = block.length;
      frame.set(block, offset);
      offset += block.length;
    }
    return frame;
  }

  async function gif({ renderAt, duration, onProgress = () => {} }) {
    if (!Number.isFinite(duration) || duration <= 0) throw new Error('演出时长必须大于零。');
    const count = Math.max(1, Math.round(duration * framesPerSecond));
    const sampleFrames = new Set([0, Math.floor(count / 3), Math.floor(2 * count / 3), count - 1]);
    const ctx = surface(gifWidth, gifHeight, true);
    const histogram = new Map(), samples = new Map();
    const total = count + sampleFrames.size;
    let done = 0;
    onProgress(0);
    async function pixelsAt(frame) {
      // Preserve the closing pose even when the final keyframes are less than 1/8 s apart.
      const time = count > 1 && frame === count - 1 ? duration : frame * duration / count;
      await paint(ctx, renderAt(time), '#e7c58a');
      return ctx.getImageData(0, 0, gifWidth, gifHeight).data;
    }
    for (const i of sampleFrames) {
      const pixels = await pixelsAt(i);
      sampleColors(histogram, pixels);
      samples.set(i, pixels);
      onProgress(++done / total);
      await yieldToBrowser();
    }
    const palette = buildPalette(histogram);
    const mapPixels = paletteMapper(palette, histogram);
    const chunks = [gifHeader(palette)];
    let previous;
    for (let i = 0; i < count; i++) {
      const pixels = samples.get(i) || await pixelsAt(i);
      samples.delete(i);
      const indices = mapPixels(pixels);
      const centiseconds = n => Math.round(n * duration * 100 / count);
      const delay = Math.max(1, centiseconds(i + 1) - centiseconds(i));
      chunks.push(gifFrame(indices, previous, delay));
      previous = indices;
      onProgress(++done / total);
      await yieldToBrowser();
    }
    chunks.push(Uint8Array.of(0x3b));
    return new Blob(chunks, { type: 'image/gif' });
  }

  window.ShadowExport = Object.freeze({ png, gif });
})();
