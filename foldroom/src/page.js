(() => {
  "use strict";

  const W = 400;
  const H = 565;
  const palettes = {
    citrus: { paper: "#ef8049", ink: "#222723", accent: "#ac422c", light: "#ffcc86" },
    ivory:  { paper: "#ede7d4", ink: "#242c30", accent: "#c95f37", light: "#b1ada0" },
    night:  { paper: "#263139", ink: "#f5e8c9", accent: "#ff9257", light: "#a4b4aa" }
  };
  const names = {
    moth: "MOTH", window: "WINDOW", lamp: "LAMP", leaf: "LEAF",
    moon: "MOON", flight: "FLIGHT", seed: "SEED"
  };
  const serif = '"Noto Serif CJK SC", "Songti SC", "STSong", "SimSun", serif';
  const mono = '"IBM Plex Mono", "SFMono-Regular", Consolas, "Liberation Mono", monospace';
  const segmenter = typeof Intl.Segmenter === "function"
    ? new Intl.Segmenter(undefined, { granularity: "grapheme" }) : null;
  const rendered = new WeakMap();
  let grain = null;

  function characters(text) {
    return segmenter ? Array.from(segmenter.segment(text), part => part.segment) : Array.from(text);
  }

  // Keep alphabetic words and closing punctuation together whenever the column allows.
  function tokens(paragraph) {
    const result = [];
    let inWord = false;
    for (const ch of characters(paragraph)) {
      const word = /^[\p{Script=Latin}\p{N}_’'-]/u.test(ch);
      if (result.length && ((word && inWord) || /^[，。、；：！？）》」』】〉,.!?;:%)]/u.test(ch))) {
        result[result.length - 1] += ch;
      } else {
        result.push(ch);
      }
      inWord = word;
    }
    return result;
  }

  function wrapped(ctx, paragraphs, width) {
    const lines = [];
    for (const paragraph of paragraphs) {
      let line = "";
      for (const token of paragraph) {
        if (ctx.measureText(line + token).width <= width) {
          line += token;
          continue;
        }
        if (line) lines.push(line);
        line = token;
        if (ctx.measureText(token).width <= width) continue;
        line = "";
        for (const ch of characters(token)) {
          if (ctx.measureText(ch).width > width) return null;
          if (line && ctx.measureText(line + ch).width > width) {
            lines.push(line);
            line = "";
          }
          line += ch;
        }
      }
      lines.push(line);
    }
    return lines;
  }

  function copy(ctx, text, { x = 26, y, width = 348, height, max, title = false, centered = false }) {
    if (!text) return;
    const paragraphs = text.split(/\r\n|[\r\n\u2028\u2029]/).map(tokens);
    const weight = title ? 900 : 500;
    const leading = title ? 1.09 : 1.48;
    const gap = 13;
    const columnLimit = paragraphs.length > 4 ? Math.min(8, paragraphs.length) : 1;

    // Extra columns give deliberately short, hard-broken lines room on a printed page.
    function attempt(size, columns) {
      ctx.font = weight + " " + size + "px " + serif;
      const columnWidth = (width - (columns - 1) * gap) / columns;
      const lines = wrapped(ctx, paragraphs, columnWidth);
      if (!lines) return null;
      const rows = Math.ceil(lines.length / columns);
      const lead = size * leading;
      return (rows - 1) * lead + size <= height
        ? { size, columns, columnWidth, lines, rows, lead } : null;
    }

    let best = null;
    for (let columns = 1; columns <= columnLimit; columns++) {
      let fit = attempt(max, columns);
      if (!fit) {
        let low = 1;
        let high = max * 2 - 1;
        while (low <= high) {
          const middle = Math.floor((low + high) / 2);
          const candidate = attempt(middle / 2, columns);
          if (candidate) {
            fit = candidate;
            low = middle + 1;
          } else {
            high = middle - 1;
          }
        }
      }
      if (fit && (!best || fit.size > best.size + 0.75)) best = fit;
      if (best && (best.size === max || (columns === 1 && best.size >= (title ? 25 : 14)))) break;
    }
    if (!best) return;

    ctx.font = weight + " " + best.size + "px " + serif;
    ctx.textAlign = centered ? "center" : "left";
    ctx.textBaseline = "alphabetic";
    const metrics = ctx.measureText("國Ag");
    const ascent = metrics.actualBoundingBoxAscent;
    const descent = metrics.actualBoundingBoxDescent;
    const baseline = y + (best.size + ascent - descent) / 2;
    for (let i = 0; i < best.lines.length; i++) {
      const column = Math.floor(i / best.rows);
      const left = x + column * (best.columnWidth + gap);
      ctx.fillText(best.lines[i], left + (centered ? best.columnWidth / 2 : 0),
        baseline + (i % best.rows) * best.lead);
    }
  }

  function rule(ctx, x1, x2, y, opacity = 1) {
    ctx.save();
    ctx.globalAlpha = opacity;
    ctx.lineWidth = 0.85;
    ctx.beginPath();
    ctx.moveTo(x1, y);
    ctx.lineTo(x2, y);
    ctx.stroke();
    ctx.restore();
  }

  function micro(ctx, text, x, y, align = "left") {
    ctx.font = "600 9px " + mono;
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = align;
    ctx.fillText(text, x, y);
  }

  function imprint(ctx, x, y) {
    // Three creased leaves in a single-sheet book.
    ctx.save();
    ctx.translate(x, y);
    ctx.lineWidth = 1.25;
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(5, 2.2);
    ctx.lineTo(10, 0);
    ctx.lineTo(15, 2.2);
    ctx.lineTo(15, 10.2);
    ctx.lineTo(10, 8);
    ctx.lineTo(5, 10.2);
    ctx.lineTo(0, 8);
    ctx.closePath();
    ctx.moveTo(5, 2.2);
    ctx.lineTo(5, 10.2);
    ctx.moveTo(10, 0);
    ctx.lineTo(10, 8);
    ctx.stroke();
    ctx.restore();
  }

  function printFurniture(ctx, palette, index, motif) {
    const number = String(index + 1).padStart(2, "0");
    ctx.fillStyle = ctx.strokeStyle = palette.ink;
    imprint(ctx, 26, 22);
    micro(ctx, "FOLDROOM PRESS", 49, 30);
    micro(ctx, "ONE-SHEET EDITION", W - 26, 30, "right");
    rule(ctx, 26, W - 26, 43);
    rule(ctx, 26, W - 26, 516);
    micro(ctx, names[motif] ? "FIG. " + number + "  /  " + names[motif] : "FOLDROOM PRESS", 26, 539);
    ctx.font = "700 19px " + mono;
    ctx.textAlign = "right";
    ctx.fillText(number, W - 52, 542);
    micro(ctx, "/ 08", W - 26, 539, "right");
  }

  function plate(ctx, motif, palette, x, y, scale = 1) {
    if (motif === "none") return;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.beginPath();
    ctx.rect(0, 0, 400, 250);
    ctx.clip();
    globalThis.FoldPlates.draw(ctx, motif, palette);
    ctx.restore();
  }

  function paperGrain(canvas, ctx) {
    if (!grain) {
      grain = canvas.ownerDocument.createElement("canvas");
      grain.width = grain.height = 158;
      const source = grain.getContext("2d");
      const pixels = source.createImageData(grain.width, grain.height);
      let seed = 72893135;
      for (let i = 0; i < pixels.data.length; i += 4) {
        seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
        const tone = (seed >>> 22) & 1 ? 255 : 0;
        pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = tone;
        pixels.data[i + 3] = (seed >>> 24) % 24;
      }
      source.putImageData(pixels, 0, 0);
    }
    ctx.fillStyle = ctx.createPattern(grain, "repeat");
    ctx.fillRect(0, 0, W, H);
  }

  function paint(canvas, page, index = 0) {
    const { title, body, motif, theme } = page;
    const signature = JSON.stringify([title, body, motif, theme, index]);
    if (canvas.width === 640 && canvas.height === 904 && rendered.get(canvas) === signature) return canvas;
    if (canvas.width !== 640) canvas.width = 640;
    if (canvas.height !== 904) canvas.height = 904;
    const ctx = canvas.getContext("2d");
    const palette = palettes[theme] || palettes.ivory;
    ctx.save();
    ctx.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
    ctx.fillStyle = palette.paper;
    ctx.fillRect(0, 0, W, H);
    printFurniture(ctx, palette, index, motif);
    if (index === 0) {
      copy(ctx, title, { x: 23, y: 59, width: 354, height: 100, max: 85, title: true });
      plate(ctx, motif, palette, -5, 163, 1.025);
      copy(ctx, body, { y: motif === "none" ? 214 : 438, height: motif === "none" ? 268 : 68,
        max: 20 });
    } else if (index === 7) {
      plate(ctx, motif, palette, 86, 85, 0.57);
      copy(ctx, title, { y: motif === "none" ? 160 : 248, height: 86, max: 48, title: true, centered: true });
      copy(ctx, body, { x: 46, y: motif === "none" ? 265 : 348, width: 308, height: 140,
        max: 19, centered: true });
    } else if (index % 2 === 1 && motif !== "none") {
      plate(ctx, motif, palette, 15, 50, 0.925);
      copy(ctx, title, { y: 286, height: 81, max: 53, title: true });
      copy(ctx, body, { y: 373, height: 125, max: 20 });
    } else {
      copy(ctx, title, { y: 66, height: 79, max: 53, title: true });
      copy(ctx, body, { y: 155, height: motif === "none" ? 335 : 111, max: 20 });
      plate(ctx, motif, palette, 17, 272, 0.915);
    }
    paperGrain(canvas, ctx);
    ctx.restore();
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "第 " + (index + 1) + " 页。" + title + "。" + body);
    rendered.set(canvas, signature);
    return canvas;
  }

  globalThis.FoldPage = Object.freeze({ paint });
})();
