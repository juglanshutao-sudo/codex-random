(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.FloatEngine = api;
})(globalThis, function () {
  'use strict';

  const littleEndian = new Uint8Array(new Uint32Array([1]).buffer)[0] === 1;
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  // Packed words have RGBA byte order when viewed as ImageData on either endian.
  function packColor(hex) {
    if (typeof hex !== 'string' || !/^#[0-9a-f]{6}$/i.test(hex)) {
      throw new TypeError('Ink color must be a six-digit hex color.');
    }
    const rgb = Number.parseInt(hex.slice(1), 16);
    if (!littleEndian) return ((rgb << 8) | 255) >>> 0;
    return (0xff000000 | ((rgb & 255) << 16) | (rgb & 0xff00) | (rgb >>> 16)) >>> 0;
  }

  function drop(src, dst, width, height, cx, cy, radius, color) {
    const radius2 = radius * radius;
    for (let y = 0; y < height; y++) {
      const dy = y - cy;
      const dy2 = dy * dy;
      let i = y * width;
      for (let x = 0; x < width; x++, i++) {
        const dx = x - cx;
        const distance2 = dx * dx + dy2;
        if (distance2 <= radius2) {
          dst[i] = color;
        } else {
          // The annulus between R and d has the area of a disk of radius sqrt(d²−R²).
          const scale = Math.sqrt(1 - radius2 / distance2);
          const sx = clamp(Math.round(cx + dx * scale), 0, width - 1);
          const sy = clamp(Math.round(cy + dy * scale), 0, height - 1);
          dst[i] = src[sy * width + sx];
        }
      }
    }
  }

  // Time coordinate in the moving tip's frame. Its derivative is positive,
  // and equals one outside the tip, where the bath stands still.
  function travelTime(z, reach, extra) {
    const within = Math.max(0, 1 - Math.abs(z) / reach);
    return z + Math.sign(z) * extra * (1 - within * within);
  }

  function positionAtTime(time, reach, extra) {
    const t = Math.abs(time);
    if (t >= reach + extra) return Math.sign(time) * (t - extra);
    // Rationalized smaller root of the quadratic in travelTime avoids cancellation.
    const slope = 1 + 2 * extra / reach;
    const discriminant = slope * slope - 4 * (extra / reach) * (t / reach);
    return Math.sign(time) * 2 * t / (slope + Math.sqrt(Math.max(0, discriminant)));
  }

  function pull(src, dst, width, height, cx, cy, dx, dy, radius, comb) {
    dst.set(src);
    const length = Math.hypot(dx, dy);
    if (length === 0) return;
    const ux = dx / length;
    const uy = dy / length;
    const tineRadius = comb ? radius * 0.48 : radius;
    const reach = tineRadius * 1.2;
    const halfWidth = comb ? 3 * radius + tineRadius : tineRadius;
    const marginX = reach * Math.abs(ux) + halfWidth * Math.abs(uy);
    const marginY = reach * Math.abs(uy) + halfWidth * Math.abs(ux);
    const left = Math.max(0, Math.ceil(Math.min(cx, cx + dx) - marginX));
    const right = Math.min(width - 1, Math.floor(Math.max(cx, cx + dx) + marginX));
    const top = Math.max(0, Math.ceil(Math.min(cy, cy + dy) - marginY));
    const bottom = Math.min(height - 1, Math.floor(Math.max(cy, cy + dy) + marginY));

    for (let y = top; y <= bottom; y++) {
      const ry = y - cy;
      for (let x = left; x <= right; x++) {
        const rx = x - cx;
        const along = rx * ux + ry * uy;
        if (along <= -reach || along >= length + reach) continue;
        let side = -rx * uy + ry * ux;
        if (comb) side -= clamp(Math.round(side / radius), -3, 3) * radius;
        if (Math.abs(side) >= tineRadius) continue;

        const relative = side / tineRadius;
        const taper = 1 - relative * relative;
        const extra = (0.8 * length + 0.65 * reach) * taper * taper * taper;
        // Follow the moving, finite-length tip backwards for the entire drag.
        const startTime = travelTime(along - length, reach, extra) + length;
        const shift = along - positionAtTime(startTime, reach, extra);
        const sx = clamp(Math.round(x - shift * ux), 0, width - 1);
        const sy = clamp(Math.round(y - shift * uy), 0, height - 1);
        dst[y * width + x] = src[sy * width + sx];
      }
    }
  }

  // Geometry uses tray width as the unit on both axes. Pixel centers have
  // coordinates ((x + .5) / width, (y + .5) / width). Sampling uses the
  // nearest pigment and extends the edge pixel when a stroke meets the rim.
  function apply(src, width, height, op, dest = new Uint32Array(src.length)) {
    if (!Number.isInteger(width) || !Number.isInteger(height) || width < 1 || height < 1 ||
        !(src instanceof Uint32Array) || !(dest instanceof Uint32Array) ||
        src.length !== width * height || dest.length !== src.length) {
      throw new RangeError('The tray dimensions and pixel buffer lengths must agree.');
    }
    if (!op || !Number.isFinite(op.x) || !Number.isFinite(op.y) || !Number.isFinite(op.r) || op.r < 0) {
      throw new TypeError('Tool position and radius must be finite, with a nonnegative radius.');
    }
    const isDrop = op.type === 'drop';
    const isComb = op.type === 'comb';
    if (!isDrop && ((!isComb && op.type !== 'stylus') || !Number.isFinite(op.dx) || !Number.isFinite(op.dy))) {
      throw new TypeError('Expected a drop, stylus or comb operation.');
    }
    const color = isDrop ? packColor(op.color) : 0;
    if (op.r === 0) {
      dest.set(src);
      return dest;
    }
    const overlaps = src.buffer === dest.buffer && src.byteOffset < dest.byteOffset + dest.byteLength &&
      dest.byteOffset < src.byteOffset + src.byteLength;
    const previous = overlaps ? src.slice() : src;
    const cx = op.x * width - 0.5;
    const cy = op.y * width - 0.5;
    const radius = op.r * width;
    if (isDrop) drop(previous, dest, width, height, cx, cy, radius, color);
    else pull(previous, dest, width, height, cx, cy, op.dx * width, op.dy * width, radius, isComb);
    return dest;
  }

  return { apply, packColor };
});
