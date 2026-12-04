// Standalone vector artwork and materials exports. Each grid position is 10 units square.
const TileDraw = (() => {
  const step = 10;
  const paper = '#f8f5eb';
  const mortar = '#aa9f8e';
  const red = '#ab3529';

  function mix(hex, tint, amount) {
    const a = parseInt(hex.slice(1), 16);
    const b = parseInt(tint.slice(1), 16);
    let value = 0;
    for (const shift of [16, 8, 0]) {
      const src = (a >> shift) & 255;
      const dst = (b >> shift) & 255;
      value = (value << 8) + Math.round(src + (dst - src) * amount);
    }
    return '#' + value.toString(16).padStart(6, '0');
  }

  function noise(n) {
    let bits = Math.imul(n ^ (n >>> 16), 0x45d9f3b);
    bits = Math.imul(bits ^ (bits >>> 16), 0x45d9f3b);
    return (bits ^ (bits >>> 16)) >>> 0;
  }

  function xml(value) {
    return String(value).replace(/[&<>"']/g, ch =>
      ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&apos;'})[ch]);
  }

  // Convert the short local contours once. Every face can then share a path with
  // thousands of equally glazed neighbors, keeping the screen and print DOM small.
  function contour(points, close = false) {
    const [start, ...rest] = points;
    let part = 'm' + start.join(' ');
    let previous = start;
    for (const next of rest) {
      part += 'l' + Number((next[0] - previous[0]).toFixed(2)) + ' '
                  + Number((next[1] - previous[1]).toFixed(2));
      previous = next;
    }
    return part + (close ? 'z' : '');
  }

  const stones = Array.from({length: 12}, (_, index) => {
    const drift = k => (noise(index * 9 + k + 17) % 35) / 100;
    const left = .19 + drift(0), top = .22 + drift(1);
    const right = 9.81 - drift(2), bottom = 9.8 - drift(3);
    const face = [
      [left + .38, top], [right - .42, .2 + drift(4)],
      [right, .69 + drift(5)], [9.81 - drift(6), bottom - .48],
      [right - .38, bottom], [left + .37, 9.83 - drift(7)],
      [left, bottom - .47], [.2 + drift(8), top + .46]
    ].map(pair => pair.map(n => Number(n.toFixed(2))));
    const upper = [face[7], face[0], face[1]];
    const lip = [face[2], face[3], face[4], face[5]];
    return {face: contour(face, true), upper: contour(upper), lip: contour(lip)};
  });

  function path(fill, commands) {
    return commands.length ? '<path fill="' + fill + '" d="' + commands.join('') + '"/>' : '';
  }

  function stroke(color, width, commands, opacity = 1) {
    if (!commands.length) return '';
    return '<path fill="none" stroke="' + color + '" stroke-width="' + width
      + '" stroke-linecap="round" stroke-linejoin="round" opacity="' + opacity
      + '" d="' + commands.join('') + '"/>';
  }

  const square = 'h10v10h-10z';
  const isMuted = (color, highlight) => Number.isInteger(highlight) && color !== highlight;

  // Tiled vector gradients keep the reflection local to each piece of glass.
  // They also survive PDF printing and do not require raster noise filters.
  function materials(prefix) {
    const gradients = [22, 68, 43, 88].map((end, i) =>
      '<linearGradient id="' + prefix + '-wash' + i + '" x2="' + end + '%" y2="100%">'
      + '<stop stop-color="#fff5d9" stop-opacity=".19"/>'
      + '<stop offset=".35" stop-color="#fff8df" stop-opacity=".044"/>'
      + '<stop offset=".65" stop-color="#4b4b35" stop-opacity=".023"/>'
      + '<stop offset="1" stop-color="#322b24" stop-opacity=".13"/></linearGradient>').join('');
    let glaze = '';
    for (let i = 0; i < 25; i++) {
      const bits = noise(i + 81);
      const x = i % 5 * step, y = Math.floor(i / 5) * step;
      const sx = 1.6 + (bits % 55) / 10, sy = 1.7 + ((bits >>> 8) % 54) / 10;
      glaze += '<g transform="translate(' + x + ' ' + y + ')">'
        + '<path d="M.65 .75Q4.7 .48 9.31 .73L9.34 9.22Q5.1 9.51 .65 9.26Z"'
        + ' fill="url(#' + prefix + '-wash' + (bits % 4) + ')"/>'
        + '<circle cx="' + sx + '" cy="' + sy + '" r=".13" fill="#392c22" opacity=".19"/>';
      if (bits % 3 === 0) {
        glaze += '<path d="M.9 1.07Q2.6 .78 5.3 .91Q3.4 .92 1.32 1.25Z"'
          + ' fill="#fff4da" opacity=".28"/>';
      }
      glaze += '</g>';
    }
    const grout = '<pattern id="' + prefix + '-grout" patternUnits="userSpaceOnUse" width="6.4" height="7.8">'
      + '<rect width="6.4" height="7.8" fill="' + mortar + '"/>'
      + '<path d="M.28 .63l.3-.09m3.87 1.7l.21 .11M2.4 5.13l.3 .05m2.77 1.9l.18-.1"'
      + ' fill="none" stroke="#453b32" opacity=".33" stroke-width=".19" stroke-linecap="round"/>'
      + '<path d="M.95 3.28l.41-.11m2.1 3.5l.23.04" fill="none" stroke="#fff5da" opacity=".6"'
      + ' stroke-width=".19" stroke-linecap="round"/></pattern>';
    return gradients + grout + '<pattern id="' + prefix + '-glaze" patternUnits="userSpaceOnUse"'
      + ' width="50" height="50">' + glaze + '</pattern>';
  }

  function mosaic(cols, rows, result, palette, highlight, hatch, prefix) {
    const tones = [-.10, -.054, -.027, .006, .024, .049, .077];
    const glazed = palette.map(({hex}, color) => {
      const base = isMuted(color, highlight) ? mix(hex, paper, .92) : hex;
      return tones.map(tone => ({
        color: mix(base, tone < 0 ? '#28251e' : '#fff4db', Math.abs(tone)),
        shapes: []
      }));
    });
    const light = [], shade = [], glints = [], missing = [];
    result.cells.forEach((color, i) => {
      const x = (i % cols) * step, y = Math.floor(i / cols) * step;
      const at = 'M' + x + ' ' + y;
      if (color < 0) {
        missing.push(at + square);
        return;
      }
      const bits = noise(i + 9041);
      const shape = stones[bits % stones.length];
      glazed[color][(bits >>> 8) % tones.length].shapes.push(at + shape.face);
      light.push(at + shape.upper);
      shade.push(at + shape.lip);
      if ((bits & 7) === 3) {
        const gx = 1.2 + (bits >>> 9) % 4;
        const gy = 1 + (bits >>> 15) % 5;
        glints.push(at + 'm' + gx + ' ' + gy + 'l' + (1.5 + (bits >>> 18) % 3)
          + ' ' + ((bits >>> 22) % 7 - 3) / 10);
      }
    });
    return glazed.flat().map(tone => path(tone.color, tone.shapes)).join('')
      + '<rect width="' + cols * step + '" height="' + rows * step + '" fill="url(#' + prefix + '-glaze)"/>'
      + stroke('#fff2d7', .22, light, .41)
      + stroke('#30271f', .28, shade, .31)
      + stroke('#fff4dc', .14, glints, .23)
      + path(hatch, missing);
  }

  function diagram(cols, rows, result, palette, highlight, mode, hatch) {
    const chart = mode === 'chart';
    const buckets = palette.map(() => []);
    const missing = [], changed = [], labels = [];
    result.cells.forEach((color, i) => {
      const x = (i % cols) * step, y = Math.floor(i / cols) * step;
      const at = 'M' + x + ' ' + y;
      if (color < 0) missing.push(at + square);
      else buckets[color].push(at + square);
      if (chart) {
        const muted = color >= 0 && isMuted(color, highlight);
        const ink = color < 0 ? red : muted ? '#68645c' : '#242621';
        labels.push('<text x="' + (x + 5) + '" y="' + (y + 7.03) + '" fill="' + ink
          + '">' + (color < 0 ? '×' : xml(palette[color].code)) + '</text>');
      } else if (color >= 0 && result.base[i] !== color) {
        changed.push(at + 'm.85 .85h8.3v8.3h-8.3z');
      }
    });

    let body = buckets.map((bucket, i) => {
      const tint = chart ? (isMuted(i, highlight) ? .96 : .53) : .29;
      return path(mix(palette[i].hex, paper, tint), bucket);
    }).join('') + path(hatch, missing);

    const minor = [], major = [];
    const w = cols * step, h = rows * step;
    for (let col = 1; col < cols; col++) {
      (col % 5 === 0 ? major : minor).push('M' + col * step + ' 0v' + h);
    }
    for (let row = 1; row < rows; row++) {
      (row % 5 === 0 ? major : minor).push('M0 ' + row * step + 'h' + w);
    }
    body += stroke('#726b5d', chart ? .18 : .23, minor, chart ? .63 : .54)
      + stroke('#5d564a', chart ? .48 : .34, major, chart ? .84 : .65);
    if (chart) {
      body += '<g font-family="Arial, Helvetica, sans-serif" font-weight="600"'
        + ' font-size="5.7" text-anchor="middle">' + labels.join('') + '</g>';
    } else {
      body += stroke('#fffbec', 1.32, changed, .91) + stroke(red, .83, changed);
    }
    return body + '<rect width="' + w + '" height="' + h
      + '" fill="none" stroke="#665e50" stroke-width=".6"/>';
  }

  // Same construction plan, same reference, including limits that do not bind.
  // Hash a versioned UTF-8 record with FNV-1a/64 for offline file pairing.
  function planId(cols, rows, result, palette, caps) {
    const colors = palette.map(({code, name, hex}) => [code, name, hex]);
    const record = JSON.stringify([1, cols, rows, colors, caps, result.cells]);
    let hash = 0xcbf29ce484222325n;
    for (const byte of new TextEncoder().encode(record)) {
      hash = BigInt.asUintN(64, (hash ^ BigInt(byte)) * 0x100000001b3n);
    }
    const digits = hash.toString(16).toUpperCase().padStart(16, '0');
    return 'TL1-' + digits.slice(0, 8) + '-' + digits.slice(8);
  }

  function svg(cols, rows, result, palette, opt = {}) {
    const mode = opt.mode || 'mosaic';
    const prefix = 'tile-' + String(opt.prefix || 'tessera').replace(/[^a-zA-Z0-9_-]/g, '_');
    const id = prefix + '-missing';
    const hatch = 'url(#' + id + ')';
    const w = cols * step, h = rows * step;
    const title = {mosaic: '马赛克方砖预览', chart: '编号施工图', changes: '重配对照图'}[mode];
    const pattern = '<pattern id="' + id + '" patternUnits="userSpaceOnUse" width="5" height="5">'
      + '<rect width="5" height="5" fill="#f6e9d9"/><path d="M-1 1l2-2M0 5l5-5M4 6l2-2"'
      + ' fill="none" stroke="#bb8372" stroke-width=".53"/><path d="M-1 4l2 2M0 0l5 5M4-1l2 2"'
      + ' fill="none" stroke="#bb8372" stroke-width=".33"/></pattern>';
    const defs = pattern + (mode === 'mosaic' ? materials(prefix) : '');
    const ground = mode === 'mosaic' ? 'url(#' + prefix + '-grout)' : paper;
    const artwork = mode === 'mosaic' ? mosaic(cols, rows, result, palette, opt.highlight, hatch, prefix)
      : diagram(cols, rows, result, palette, opt.highlight, mode, hatch);
    const documentTitle = (opt.planId ? xml(opt.planId) + ' · ' : '')
      + title + '，' + cols + ' 列 × ' + rows + ' 行';
    const description = opt.planId
      ? '<desc>配砖单号见文档标题。与用料 CSV 末列核对。左上为第 1 行第 1 列，列向右、行向下，× 留空。</desc>'
      : '';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + ' ' + h
      + '" role="img" aria-label="' + title + '"><title>' + documentTitle
      + '</title>' + description + '<defs>' + defs + '</defs><rect width="' + w + '" height="'
      + h + '" fill="' + ground + '"/>' + artwork + '</svg>';
  }

  function csv(result, palette, caps, id) {
    const fields = [['代码', '色名', 'HEX', '实际用量', '库存上限', '余量']];
    palette.forEach((color, i) => {
      const cap = caps && caps[i];
      const used = result.used[i];
      fields.push([color.code, color.name, color.hex, used,
        Number.isFinite(cap) ? cap : '不限', Number.isFinite(cap) ? cap - used : '不限']);
    });
    fields.push(['×', '缺砖', '', result.missing, '', '']);
    if (id) fields.forEach((row, i) => row.push(i === 0 ? '配砖单号' : id));
    const escape = value => {
      const str = String(value);
      return /[",\r\n]/.test(str) ? '"' + str.replace(/"/g, '""') + '"' : str;
    };
    return '\uFEFF' + fields.map(row => row.map(escape).join(',')).join('\r\n') + '\r\n';
  }

  return {svg, csv, planId};
})();
