(() => {
  'use strict';

  const engine = window.SherdEngine;
  const { BOARD, TARGET } = engine;
  const radians = Math.PI / 180;
  const ringOffsets = Array.from({ length: 12 }, (_, index) => {
    const direction = index * Math.PI / 6;
    return [Math.cos(direction), Math.sin(direction)];
  });
  const bodies = [
    { clay: [198, 135, 91], side: '#65432f', width: 6.0, grit: 32 },
    { clay: [173, 167, 140], side: '#59594a', width: 4.5, grit: 21 },
    { clay: [218, 213, 195], side: '#686962', width: 3.6, grit: 13 }
  ];

  function surface(width, height) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    return canvas;
  }

  function tinted(face, color) {
    const layer = surface(face.width, face.height);
    const context = layer.getContext('2d');
    context.drawImage(face, 0, 0);
    context.globalCompositeOperation = 'source-in';
    context.fillStyle = color;
    context.fillRect(0, 0, layer.width, layer.height);
    return layer;
  }

  function shapePath(polygon) {
    const path = new Path2D();
    path.moveTo(polygon[0].x, polygon[0].y);
    for (const point of polygon.slice(1)) path.lineTo(point.x, point.y);
    path.closePath();
    return path;
  }

  function vesselAlpha(image) {
    const { width, height } = TARGET;
    const context = surface(width, height).getContext('2d', { willReadFrequently: true });
    context.drawImage(image, 0, 0, width, height);
    try {
      const pixels = context.getImageData(0, 0, width, height).data;
      const alpha = new Uint8Array(width * height);
      for (let i = 0; i < alpha.length; i++) alpha[i] = pixels[4 * i + 3];
      return alpha;
    } catch (error) {
      if (error.name !== 'SecurityError') throw error;
      return null;
    }
  }

  // All layers use the intersection of the fracture polygon and the vessel's alpha.
  function cutFragment(image, piece, originalAlpha, body) {
    const xs = piece.polygon.map(point => point.x);
    const ys = piece.polygon.map(point => point.y);
    const left = Math.floor(Math.min(...xs)) - 8;
    const top = Math.floor(Math.min(...ys)) - 8;
    const width = Math.ceil(Math.max(...xs)) - left + 9;
    const height = Math.ceil(Math.max(...ys)) - top + 9;
    const path = shapePath(piece.polygon);
    const face = surface(width, height);
    const context = face.getContext('2d', { willReadFrequently: true });
    context.save();
    context.translate(-left, -top);
    context.clip(path);
    context.drawImage(image, 0, 0, TARGET.width, TARGET.height);
    context.restore();

    const sprite = {
      left, top, width, height, path, face,
      dx: left - piece.center.x, dy: top - piece.center.y,
      joined: surface(width, height),
      side: tinted(face, body.side),
      guide: surface(width, height),
      mobileGuide: surface(width, height),
      highlight: surface(width, height),
      alpha: null,
      outline: [],
      bounds: { left: 0, top: 0, right: width - 1, bottom: height - 1 }
    };
    const joined = sprite.joined.getContext('2d');
    joined.drawImage(face, 0, 0);

    let plate;
    try {
      plate = context.getImageData(0, 0, width, height);
    } catch (error) {
      // Browsers that restrict sibling images in directly opened documents still support compositing.
      if (error.name !== 'SecurityError') throw error;
      const chalk = tinted(face, '#c1c4a8');
      for (const [layer, opacity] of [[sprite.guide, 0.44], [sprite.highlight, 0.93]]) {
        const brush = layer.getContext('2d');
        brush.globalAlpha = opacity;
        for (const [x, y] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) brush.drawImage(chalk, x, y);
        brush.globalAlpha = 1;
        brush.globalCompositeOperation = 'destination-out';
        brush.drawImage(chalk, 0, 0);
        brush.globalCompositeOperation = 'source-over';
        brush.globalAlpha = opacity * 0.15;
        brush.drawImage(chalk, 0, 0);
      }
      sprite.mobileGuide = sprite.guide;
      return sprite;
    }

    const pixels = plate.data;
    const count = width * height;
    const alpha = new Uint8Array(count);
    const rowLeft = new Int32Array(height).fill(width);
    const rowRight = new Int32Array(height).fill(-1);
    let minX = width, minY = height, maxX = 0, maxY = 0;
    for (let i = 0; i < count; i++) {
      alpha[i] = pixels[i * 4 + 3];
      if (alpha[i] > 32) {
        const x = i % width;
        const y = Math.floor(i / width);
        minX = Math.min(minX, x);
        maxX = Math.max(maxX, x);
        minY = Math.min(minY, y);
        maxY = Math.max(maxY, y);
        rowLeft[y] = Math.min(rowLeft[y], x);
        rowRight[y] = Math.max(rowRight[y], x);
      }
    }
    sprite.alpha = alpha;
    if (minX < maxX) sprite.bounds = { left: minX, top: minY, right: maxX, bottom: maxY };
    for (let y = minY; y <= maxY; y++) {
      if (rowRight[y] >= rowLeft[y]) sprite.outline.push([rowLeft[y], y], [rowRight[y] + 1, y]);
    }

    const guideContext = sprite.guide.getContext('2d');
    const mobileContext = sprite.mobileGuide.getContext('2d');
    const highlightContext = sprite.highlight.getContext('2d');
    const guide = guideContext.createImageData(width, height);
    const mobileGuide = mobileContext.createImageData(width, height);
    const highlight = highlightContext.createImageData(width, height);
    const { data: ink } = guide;
    const { data: mobileInk } = mobileGuide;
    const { data: chalk } = highlight;
    // The transparent gutter keeps every neighbouring sample on the sprite.
    for (let y = 7; y < height - 7; y++) {
      for (let x = 7; x < width - 7; x++) {
        const i = y * width + x;
        const a = alpha[i];
        if (!a) continue;
        const j = i * 4;
        const near = Math.min(alpha[i - 1], alpha[i + 1], alpha[i - width], alpha[i + width]);
        const lit = Math.min(alpha[i - 2], alpha[i - 2 * width], alpha[i - width - 1]);
        const shade = Math.min(alpha[i + 2], alpha[i + 2 * width], alpha[i + width + 1]);
        const rim = Math.max(0, a - Math.min(lit, shade)) / 255;
        const narrow = Math.max(0, a - near) / 255;
        const broad = Math.max(0, a - Math.min(alpha[i - 3], alpha[i + 3],
          alpha[i - 3 * width], alpha[i + 3 * width])) / 255;
        const wide = Math.max(0, a - Math.min(alpha[i - 5], alpha[i + 5],
          alpha[i - 5 * width], alpha[i + 5 * width])) / 255;
        const luma = (pixels[j] * 0.28 + pixels[j + 1] * 0.58 + pixels[j + 2] * 0.14) / 255;
        const source = (top + y) * TARGET.width + left + x;
        // A fracture uncovers the body. Factory rims, handles and the vessel's
        // outside contour retain their original photographed glaze and finish.
        const edge = Math.min(alpha[i - 7], alpha[i + 7], alpha[i - 7 * width], alpha[i + 7 * width]);
        if (edge < 160 && originalAlpha &&
            Math.min(originalAlpha[source - 6], originalAlpha[source + 6],
              originalAlpha[source - 6 * TARGET.width], originalAlpha[source + 6 * TARGET.width]) > 210) {
          let depth = 1;
          while (depth < 7 && Math.min(alpha[i - depth], alpha[i + depth],
            alpha[i - depth * width], alpha[i + depth * width]) > 148) depth++;
          const facet = Math.sin((x + left) * 0.16 + (y + top) * 0.11);
          const grain = ((x * 23 + y * 67 + x * y * 13) % 53) / 52;
          const thickness = body.width + 1.4 * facet + (grain - 0.5) * 1.7;
          const coverage = Math.min(0.92, Math.max(0, thickness - depth + 0.35));
          const light = (alpha[i + 7 * width] - alpha[i - 7 * width]) / 255 * 16;
          const texture = (grain - 0.5) * body.grit + facet * 9 + light +
            (depth === 1 ? -19 : depth >= Math.floor(thickness) ? 14 : 0);
          for (let c = 0; c < 3; c++) pixels[j + c] += (body.clay[c] + texture - pixels[j + c]) * coverage;
        }
        mobileInk[j] = ink[j] = 191;
        mobileInk[j + 1] = ink[j + 1] = 199;
        mobileInk[j + 2] = ink[j + 2] = 169;
        ink[j + 3] = a * (0.030 + 0.045 * luma + 0.37 * rim + 0.23 * narrow);
        mobileInk[j + 3] = a * (0.040 + 0.045 * luma + 0.35 * rim + 0.38 * wide);
        chalk[j] = 250;
        chalk[j + 1] = 218;
        chalk[j + 2] = 153;
        chalk[j + 3] = a * (0.83 * broad + 0.12 * narrow);
      }
    }
    context.putImageData(plate, 0, 0);
    joined.globalAlpha = 0.22;
    joined.drawImage(face, 0, 0);
    guideContext.putImageData(guide, 0, 0);
    mobileContext.putImageData(mobileGuide, 0, 0);
    highlightContext.putImageData(highlight, 0, 0);
    return sprite;
  }

  function rotatedPoint(x, y, cos, sin) {
    return { x: x * cos - y * sin, y: x * sin + y * cos };
  }

  class SherdBoard {
    constructor(canvas, callbacks = {}) {
      this.canvas = canvas;
      this.context = canvas.getContext('2d');
      this.callbacks = callbacks;
      this.selectedId = null;
      this.tag = null;
      this.game = null;
      this.guide = true;
      this.sprites = new Map();
      this.order = [];
      this.drag = null;
      this.hinted = null;
      this.frame = 0;
      this.hintTimer = null;
      this.disposed = false;
      this.scale = 1;
      this.offset = { x: 0, y: 0 };
      this.events = new AbortController();
      const listen = (name, handler) => canvas.addEventListener(name, handler.bind(this),
        { signal: this.events.signal });
      listen('pointerdown', this.pointerDown);
      listen('pointermove', this.pointerMove);
      listen('pointerup', this.pointerUp);
      listen('pointercancel', this.pointerCancel);
      listen('lostpointercapture', this.pointerCancel);
      listen('keydown', this.keyDown);
      canvas.style.touchAction = 'none';
      if (!canvas.hasAttribute('tabindex')) canvas.tabIndex = 0;
      if (!canvas.hasAttribute('aria-label')) canvas.setAttribute('aria-label', '陶瓷碎片修复工作台');
      this.resizeObserver = new ResizeObserver(() => this.invalidate());
      this.resizeObserver.observe(canvas);
      window.addEventListener('resize', () => this.invalidate(), { signal: this.events.signal });
      this.invalidate();
    }

    load(image, game) {
      this.cancelDrag();
      clearTimeout(this.hintTimer);
      this.selectedId = null;
      this.tag = null;
      this.hinted = null;
      this.game = game;
      this.order = game.pieces.map(piece => piece.id);
      const originalAlpha = vesselAlpha(image);
      this.sprites = new Map(game.pieces.map(piece =>
        [piece.id, cutFragment(image, piece, originalAlpha, bodies[game.level])]));
      this.showFoot = engine.fittedCount(game) === 1;
      this.canvas.style.cursor = 'default';
      this.callbacks.onSelect?.(null);
      this.invalidate();
    }

    invalidate() {
      if (this.frame || this.disposed) return;
      this.frame = requestAnimationFrame(() => {
        this.frame = 0;
        this.render();
      });
    }

    layout() {
      const { width, height } = this.canvas.getBoundingClientRect();
      if (!width || !height) return false;
      const density = Math.min(window.devicePixelRatio || 1, 3);
      const pixelsWide = Math.max(1, Math.round(width * density));
      const pixelsHigh = Math.max(1, Math.round(height * density));
      if (this.canvas.width !== pixelsWide) this.canvas.width = pixelsWide;
      if (this.canvas.height !== pixelsHigh) this.canvas.height = pixelsHigh;
      this.scale = Math.min(width / BOARD.width, height / BOARD.height);
      this.offset = {
        x: (width - BOARD.width * this.scale) / 2,
        y: (height - BOARD.height * this.scale) / 2
      };
      this.density = density;
      return true;
    }

    render() {
      if (!this.layout()) return;
      const ctx = this.context;
      this.tag = null;
      const pixelScale = this.density * this.scale;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
      if (!this.game) return;
      ctx.setTransform(pixelScale, 0, 0, pixelScale,
        this.offset.x * this.density, this.offset.y * this.density);
      ctx.imageSmoothingQuality = 'high';
      if (this.guide) {
        for (const piece of this.game.pieces) {
          const sprite = this.sprites.get(piece.id);
          this.drawTarget(ctx, piece, this.scale < 0.62 ? sprite.mobileGuide : sprite.guide);
        }
      }
      const hinted = this.piece(this.hinted);
      if (hinted && !hinted.locked) {
        ctx.save();
        const distance = Math.hypot(hinted.target.x - hinted.x, hinted.target.y - hinted.y);
        if (distance > 100) {
          ctx.strokeStyle = 'rgba(231,207,151,0.49)';
          ctx.lineWidth = 1.4;
          ctx.setLineDash([2, 8]);
          ctx.beginPath();
          ctx.moveTo(hinted.x, hinted.y);
          ctx.lineTo(hinted.target.x, hinted.target.y);
          ctx.stroke();
        }
        this.drawTarget(ctx, hinted, this.sprites.get(hinted.id).highlight);
        ctx.restore();
      }
      for (const piece of this.orderedPieces()) {
        const sprite = this.sprites.get(piece.id);
        const { face, joined, side, dx, dy } = sprite;
        const lifted = piece.id === this.drag?.id && this.drag?.moved;
        const height = piece.locked ? 0 : lifted ? 3.6 : 2.2;
        ctx.save();
        ctx.translate(piece.x, piece.y);
        ctx.rotate(piece.angle * radians);
        ctx.scale(TARGET.scale, TARGET.scale);
        if (height > 0) {
          // Cast shadows and the thickness of the ceramic follow the table's light.
          const downX = Math.sin(piece.angle * radians) / TARGET.scale;
          const downY = Math.cos(piece.angle * radians) / TARGET.scale;
          ctx.save();
          ctx.translate(downX * height, downY * height);
          ctx.shadowColor = lifted ? 'rgba(5,14,12,0.65)' : 'rgba(4,12,12,0.60)';
          ctx.shadowBlur = (lifted ? 12 : 6) * pixelScale;
          ctx.shadowOffsetX = (lifted ? 3 : 1.4) * pixelScale;
          ctx.shadowOffsetY = (lifted ? 8 : 3.2) * pixelScale;
          ctx.drawImage(side, dx, dy);
          ctx.restore();
          ctx.drawImage(side, dx + downX * height * 0.46, dy + downY * height * 0.46);
        }
        if (piece.id === this.selectedId && !piece.locked) {
          // Flat, opaque registration lines retain their width at phone scale.
          if (!sprite.selectionMasks) {
            sprite.selectionMasks = [tinted(face, '#17231e'), tinted(face, '#fff0ac')];
          }
          const mobile = this.scale < 0.62;
          const rings = mobile ? [3.1, 2.05] : [2.6, 1.65];
          for (const [index, radius] of rings.entries()) {
            const offset = radius / (this.scale * TARGET.scale);
            for (const [u, v] of ringOffsets) {
              ctx.drawImage(sprite.selectionMasks[index], dx + u * offset, dy + v * offset);
            }
          }
        }
        ctx.drawImage(piece.locked ? joined : face, dx, dy);
        ctx.restore();
        if (piece.locked && this.showFoot) this.drawFootLabel(ctx, piece);
      }
      const selected = this.piece();
      if (selected && !selected.locked && !this.drag?.moved) this.drawSelectionTag(ctx, selected);
    }

    drawSelectionTag(ctx, piece) {
      const sprite = this.sprites.get(piece.id);
      const { left, right, top, bottom } = sprite.bounds;
      const outline = sprite.outline.length ? sprite.outline :
        [[left, top], [right, top], [right, bottom], [left, bottom]];
      const angle = piece.angle * radians;
      const cos = Math.cos(angle), sin = Math.sin(angle);
      const points = outline.map(([x, y]) => {
        const p = rotatedPoint((x + sprite.dx) * TARGET.scale, (y + sprite.dy) * TARGET.scale, cos, sin);
        return { x: p.x + piece.x, y: p.y + piece.y };
      });
      const number = String(this.game.pieces.indexOf(piece) + 1).padStart(2, '0');
      const label = engine.fittedCount(this.game) === 1 ? '拖动 ' + number : number;
      const unit = 1 / this.scale;
      const padding = 4.5 * unit, height = 18 * unit;
      ctx.save();
      ctx.font = '600 ' + (11.5 * unit) + 'px "Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif';
      const width = ctx.measureText(label).width + 3 * padding;
      let best;
      // Prefer empty felt to the side. Around a board edge or a dense cluster,
      // switch sides or place the slip above/below the fragment instead.
      for (const [u, v] of [[1,-0.45],[-1,-0.45],[1,0.2],[-1,0.2],[0,-1],[0,1],[1,0.9],[-1,0.9]]) {
        const anchor = points.reduce((extreme, p) =>
          p.x * u + p.y * v > extreme.x * u + extreme.y * v ? p : extreme);
        const x = anchor.x + u * 8 * unit - (u < 0 ? width : u === 0 ? width / 2 : 0);
        const y = anchor.y + v * 8 * unit - (v === -1 ? height : v === 1 ? 0 : height / 2);
        const left = Math.max(4 * unit, Math.min(BOARD.width - width - 4 * unit, x));
        const top = Math.max(4 * unit, Math.min(BOARD.height - height - 4 * unit, y));
        let penalty = Math.abs(x - left) + Math.abs(y - top);
        const footer = top + height > BOARD.height - 16 * unit;
        if ((top < 19 * unit || footer) && (left < BOARD.width * 0.29 || left + width > BOARD.width * 0.78)) penalty += 200;
        for (const h of [0.08, 0.50, 0.92]) {
          for (const w of [0.04, 0.35, 0.65, 0.96]) {
            const probe = { x: left + w * width, y: top + h * height };
            if (this.game.pieces.some(p => this.hit(p, probe))) penalty += 70;
          }
        }
        if (!best || penalty < best.penalty) best = { left, top, anchor, hingeRight: u < 0, penalty };
        if (penalty === 0) break;
      }
      const { left: x, top: y, anchor, hingeRight } = best;
      const hingeX = x + (hingeRight ? width - padding : padding), hingeY = y + height / 2;
      ctx.lineWidth = 1.4 * unit;
      ctx.strokeStyle = '#f1e7b8';
      ctx.beginPath();
      ctx.moveTo(anchor.x, anchor.y);
      ctx.lineTo(hingeX, hingeY);
      ctx.stroke();
      ctx.lineWidth = 0.9 * unit;
      ctx.strokeStyle = '#2b3026';
      ctx.fillStyle = '#f3e8c2';
      ctx.fillRect(x, y, width, height);
      ctx.strokeRect(x, y, width, height);
      ctx.beginPath();
      ctx.fillStyle = '#716d55';
      ctx.arc(hingeX, hingeY, 1.05 * unit, 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillStyle = '#252b21';
      ctx.textBaseline = 'middle';
      ctx.textAlign = 'left';
      ctx.fillText(label, x + (hingeRight ? padding : 2 * padding), hingeY);
      ctx.restore();
      this.tag = { id: piece.id, x, y, width, height };
    }

    drawFootLabel(ctx, piece) {
      const sprite = this.sprites.get(piece.id);
      const bounds = sprite.bounds;
      const row = Math.round(bounds.bottom - (bounds.bottom - bounds.top) * 0.12);
      const edge = sprite.outline.find(point => point[1] === row);
      const anchorX = piece.x + ((edge?.[0] ?? bounds.left) + sprite.dx + 2) * TARGET.scale;
      const anchorY = piece.y + (row + sprite.dy) * TARGET.scale;
      const fontSize = Math.max(13.5, 11.5 / this.scale);
      const elbowX = anchorX - 19;
      const elbowY = anchorY + Math.max(22, 7 / this.scale);
      ctx.save();
      ctx.strokeStyle = 'rgba(214,215,181,0.81)';
      ctx.fillStyle = '#e0debf';
      ctx.lineWidth = Math.max(1.1, 0.85 / this.scale);
      ctx.beginPath();
      ctx.moveTo(anchorX, anchorY);
      ctx.lineTo(elbowX, elbowY);
      ctx.lineTo(elbowX - 12, elbowY);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(anchorX, anchorY, Math.max(1.7, 1.3 / this.scale), 0, 2 * Math.PI);
      ctx.fill();
      ctx.font = '500 ' + fontSize + 'px "Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif';
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillText('固定器足', elbowX - 17, elbowY);
      ctx.restore();
    }

    drawPreview(canvas, id = this.selectedId) {
      const rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const density = Math.min(window.devicePixelRatio || 1, 3);
      const width = Math.max(1, Math.round(rect.width * density));
      const height = Math.max(1, Math.round(rect.height * density));
      if (canvas.width !== width) canvas.width = width;
      if (canvas.height !== height) canvas.height = height;
      const ctx = canvas.getContext('2d');
      ctx.resetTransform();
      ctx.clearRect(0, 0, width, height);
      const piece = this.piece(id);
      const sprite = this.sprites.get(id);
      if (!sprite || !piece || piece.locked) return;
      const angle = piece.angle * radians;
      const cos = Math.cos(angle), sin = Math.sin(angle);
      const { left, right, top, bottom } = sprite.bounds;
      // The extreme visible pixels on each row also bound every rotation,
      // including asymmetric sherds with empty space around pierced handles.
      const outline = sprite.outline.length ? sprite.outline :
        [[left, top], [right, top], [right, bottom], [left, bottom]];
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (const [x, y] of outline) {
        const u = x * cos - y * sin, v = x * sin + y * cos;
        minX = Math.min(minX, u); maxX = Math.max(maxX, u);
        minY = Math.min(minY, v); maxY = Math.max(maxY, v);
      }
      const scale = 0.88 * Math.min(width / (maxX - minX + 1), height / (maxY - minY + 1));
      ctx.save();
      ctx.translate(width / 2, height / 2);
      ctx.scale(scale, scale);
      ctx.translate(-(minX + maxX) / 2, -(minY + maxY) / 2);
      ctx.rotate(angle);
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(sprite.face, 0, 0);
      ctx.restore();
    }

    drawTarget(ctx, piece, layer) {
      const sprite = this.sprites.get(piece.id);
      ctx.drawImage(layer,
        piece.target.x + sprite.dx * TARGET.scale,
        piece.target.y + sprite.dy * TARGET.scale,
        sprite.width * TARGET.scale, sprite.height * TARGET.scale);
    }

    piece(id = this.selectedId) {
      return this.game?.pieces.find(item => item.id === id) || null;
    }

    orderedPieces() {
      const pieces = this.order.map(id => this.piece(id));
      return [...pieces.filter(piece => piece.locked), ...pieces.filter(piece => !piece.locked)];
    }

    select(id) {
      const piece = this.piece(id);
      const next = piece && !piece.locked ? piece.id : null;
      if (next === this.selectedId) return piece;
      this.selectedId = next;
      this.tag = null;
      this.hinted = null;
      if (next) {
        this.order = this.order.filter(key => key !== next);
        this.order.push(next);
      }
      this.callbacks.onSelect?.(next);
      this.invalidate();
      return next ? piece : null;
    }

    cycle(direction = 1) {
      const loose = this.game?.pieces.filter(piece => !piece.locked) || [];
      if (!loose.length) return null;
      const index = loose.findIndex(piece => piece.id === this.selectedId);
      const step = Math.sign(direction) || 1;
      const next = index < 0 ? (step > 0 ? 0 : loose.length - 1) :
        (index + step + loose.length) % loose.length;
      const piece = this.select(loose[next].id);
      this.announce('已选中第' + (this.game.pieces.indexOf(piece) + 1) + '片，角度' + piece.angle + '度。');
      return piece;
    }

    active() {
      return this.piece() || this.cycle();
    }

    position(event) {
      const rect = this.canvas.getBoundingClientRect();
      return {
        x: (event.clientX - rect.left - this.offset.x) / this.scale,
        y: (event.clientY - rect.top - this.offset.y) / this.scale
      };
    }

    hit(piece, point) {
      const sprite = this.sprites.get(piece.id);
      const angle = -piece.angle * radians;
      const local = rotatedPoint((point.x - piece.x) / TARGET.scale,
        (point.y - piece.y) / TARGET.scale, Math.cos(angle), Math.sin(angle));
      const sourceX = local.x + piece.center.x;
      const sourceY = local.y + piece.center.y;
      const x = Math.floor(sourceX - sprite.left);
      const y = Math.floor(sourceY - sprite.top);
      if (x < 0 || y < 0 || x >= sprite.width || y >= sprite.height) return false;
      if (sprite.alpha) return sprite.alpha[y * sprite.width + x] > 32;
      const ctx = this.context;
      ctx.save();
      ctx.resetTransform();
      const inside = ctx.isPointInPath(sprite.path, sourceX, sourceY);
      ctx.restore();
      return inside;
    }

    pick(point, touch) {
      const tag = this.tag;
      const onTag = padding => tag && tag.id === this.selectedId &&
        point.x >= tag.x - padding && point.x <= tag.x + tag.width + padding &&
        point.y >= tag.y - padding && point.y <= tag.y + tag.height + padding;
      if (onTag(0)) return this.piece(tag.id);
      const pieces = this.orderedPieces().reverse().filter(piece => !piece.locked);
      const exact = pieces.find(piece => this.hit(piece, point));
      if (exact || !touch) return exact;
      if (onTag(5 / this.scale)) return this.piece(tag.id);
      // Give thin necks and handles a usable touch target as well.
      for (const radius of [5 / this.scale, 11 / this.scale]) {
        for (let i = 0; i < 8; i++) {
          const angle = i * Math.PI / 4;
          const probe = { x: point.x + Math.cos(angle) * radius, y: point.y + Math.sin(angle) * radius };
          const nearby = pieces.find(piece => this.hit(piece, probe));
          if (nearby) return nearby;
        }
      }
      return null;
    }

    moveInside(piece, x, y) {
      this.showFoot = false;
      const sprite = this.sprites.get(piece.id);
      const { left, right, top, bottom } = sprite.bounds;
      const angle = piece.angle * radians;
      const cos = Math.cos(angle), sin = Math.sin(angle);
      const corners = [[left, top], [right, top], [right, bottom], [left, bottom]].map(([u, v]) =>
        rotatedPoint((u + sprite.dx) * TARGET.scale, (v + sprite.dy) * TARGET.scale, cos, sin));
      const margin = 5;
      const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
      const px = clamp(x, margin - Math.min(...corners.map(p => p.x)),
        BOARD.width - margin - Math.max(...corners.map(p => p.x)));
      const py = clamp(y, margin - Math.min(...corners.map(p => p.y)),
        BOARD.height - margin - Math.max(...corners.map(p => p.y)));
      engine.move(this.game, piece.id, px, py);
    }

    pointerDown(event) {
      if (!this.game || this.drag || event.button !== 0) return;
      this.layout();
      const point = this.position(event);
      const tapped = this.pick(point, event.pointerType !== 'mouse');
      const piece = tapped || this.piece();
      if (!piece || piece.locked) return;
      if (point.x < 0 || point.y < 0 || point.x > BOARD.width || point.y > BOARD.height) return;
      this.canvas.focus({ preventScroll: true });
      this.select(piece.id);
      this.drag = {
        id: piece.id, pointerId: event.pointerId, home: { x: piece.x, y: piece.y },
        start: point, moved: false, destination: !tapped
      };
      this.canvas.setPointerCapture(event.pointerId);
      this.canvas.style.cursor = 'grabbing';
      event.preventDefault();
    }

    pointerMove(event) {
      if (!this.game) return;
      const point = this.position(event);
      if (!this.drag) {
        if (event.pointerType === 'mouse') this.canvas.style.cursor = this.pick(point, false) ? 'grab' : 'default';
        return;
      }
      const drag = this.drag;
      if (event.pointerId !== drag.pointerId) return;
      const dx = point.x - drag.start.x, dy = point.y - drag.start.y;
      if (!drag.moved && Math.hypot(dx, dy) * this.scale < 3) return;
      drag.moved = true;
      const piece = this.piece(drag.id);
      if (!drag.destination) this.moveInside(piece, drag.home.x + dx, drag.home.y + dy);
      this.invalidate();
    }

    pointerUp(event) {
      const drag = this.drag;
      if (!drag || event.pointerId !== drag.pointerId) return;
      const piece = this.piece(drag.id);
      const point = this.position(event);
      const dx = point.x - drag.start.x, dy = point.y - drag.start.y;
      const moved = drag.moved || Math.hypot(dx, dy) * this.scale >= 3;
      this.releasePointer();
      if (drag.destination && !moved) this.moveInside(piece, point.x, point.y);
      else if (moved && !drag.destination) this.moveInside(piece, drag.home.x + dx, drag.home.y + dy);
      if ((drag.destination && !moved) || (!drag.destination && moved)) this.commit(piece);
      this.invalidate();
    }

    releasePointer() {
      const id = this.drag?.pointerId;
      this.drag = null;
      if (id !== undefined && this.canvas.hasPointerCapture(id)) this.canvas.releasePointerCapture(id);
      this.canvas.style.cursor = 'default';
    }

    cancelDrag() {
      const drag = this.drag;
      if (!drag) return;
      this.releasePointer();
      engine.move(this.game, drag.id, drag.home.x, drag.home.y);
      this.invalidate();
    }

    pointerCancel(event) {
      if (this.drag?.pointerId === event.pointerId) this.cancelDrag();
    }

    commit(piece, announceMiss = false) {
      const snapped = engine.trySnap(this.game, piece.id);
      if (snapped) {
        this.hinted = null;
        this.select(null);
        this.announce('碎片已归位。已拼合' + engine.fittedCount(this.game) + '片，共' + this.game.pieces.length + '片。');
      } else if (announceMiss) {
        const distance = Math.hypot(piece.target.x - piece.x, piece.target.y - piece.y);
        this.announce(distance > 24 ? '碎片还未到位，请移动到相应轮廓。' : '已接近正确位置，请调整碎片角度。');
      }
      this.callbacks.onChange?.(this.game);
      this.invalidate();
      return snapped;
    }

    rotate(degrees) {
      const piece = this.active();
      if (!piece || !Number.isFinite(degrees)) return false;
      engine.rotate(this.game, piece.id, Math.round(degrees / 15));
      this.moveInside(piece, piece.x, piece.y);
      const snapped = this.commit(piece);
      if (!snapped) this.announce('当前角度' + piece.angle + '度。');
      return snapped;
    }

    tryPlace() {
      const piece = this.active();
      return !!piece && this.commit(piece, true);
    }

    align() {
      const piece = this.active();
      if (!piece) return false;
      this.showFoot = false;
      engine.move(this.game, piece.id, piece.target.x, piece.target.y);
      return this.commit(piece, true);
    }

    setGuide(value) {
      this.guide = Boolean(value);
      this.invalidate();
    }

    hint() {
      const piece = this.active();
      if (!piece) return;
      clearTimeout(this.hintTimer);
      this.hinted = piece.id;
      this.announce('已标出这片碎片的位置。');
      this.invalidate();
      this.hintTimer = setTimeout(() => {
        this.hinted = null;
        this.invalidate();
      }, 5200);
    }

    keyDown(event) {
      if (!this.game || event.altKey || event.ctrlKey || event.metaKey) return;
      const key = event.key.toLowerCase();
      const offsets = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] };
      if (offsets[key]) {
        const piece = this.active();
        if (piece) {
          const step = event.shiftKey ? 3 : 16;
          this.moveInside(piece, piece.x + offsets[key][0] * step, piece.y + offsets[key][1] * step);
          this.commit(piece);
        }
      } else if (key === 'n' || key === ']') this.cycle(1);
      else if (key === 'p' || key === '[') this.cycle(-1);
      else if (key === 'q') this.rotate(-15);
      else if (key === 'e') this.rotate(15);
      else if (key === 'h') this.hint();
      else if (key === 'enter' || key === ' ') this.selectedId ? this.tryPlace() : this.cycle();
      else if (key === 'escape') { this.cancelDrag(); this.select(null); }
      else return;
      event.preventDefault();
    }

    announce(message) {
      this.callbacks.onAnnounce?.(message);
    }

    destroy() {
      this.disposed = true;
      this.cancelDrag();
      this.events.abort();
      this.resizeObserver.disconnect();
      cancelAnimationFrame(this.frame);
      clearTimeout(this.hintTimer);
      this.sprites.clear();
    }
  }

  window.SherdBoard = SherdBoard;
})();
