(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else if (typeof define === "function" && define.amd) {
    define([], factory);
  } else {
    root.Seam = factory();
  }
})(typeof globalThis === "object" ? globalThis : self, function () {
  "use strict";

  function cellCount(w, h) {
    if (!Number.isSafeInteger(w) || !Number.isSafeInteger(h) || w < 1 || h < 1 ||
        w > 0x7fffffff || !Number.isSafeInteger(w * h * 4)) {
      throw new RangeError("Image dimensions must be positive integers within array bounds.");
    }
    return w * h;
  }

  function checkLength(buffer, length, name) {
    if (buffer == null || buffer.length !== length) {
      throw new RangeError(name + " length does not match the image dimensions.");
    }
  }

  function energy(rgba, w, h) {
    const cells = cellCount(w, h);
    checkLength(rgba, cells * 4, "RGBA");
    const result = new Float32Array(cells);
    const stride = w * 4;

    for (let y = 0; y < h; y++) {
      const upOffset = y > 0 ? -stride : 0;
      const downOffset = y + 1 < h ? stride : 0;
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        const p = i * 4;
        const left = x > 0 ? p - 4 : p;
        const right = x + 1 < w ? p + 4 : p;
        const up = p + upOffset;
        const down = p + downOffset;
        const rx = rgba[right] - rgba[left];
        const gx = rgba[right + 1] - rgba[left + 1];
        const bx = rgba[right + 2] - rgba[left + 2];
        const ry = rgba[down] - rgba[up];
        const gy = rgba[down + 1] - rgba[up + 1];
        const by = rgba[down + 2] - rgba[up + 2];
        result[i] = Math.sqrt(rx * rx + gx * gx + bx * bx + ry * ry + gy * gy + by * by);
      }
    }
    return result;
  }

  function findSeam(energies, w, h, mask = null) {
    const cells = cellCount(w, h);
    checkLength(energies, cells, "Energy");
    if (mask != null) checkLength(mask, cells, "Mask");

    // Each RGB energy is at most sqrt(6) * 255. One protected cell thus
    // costs more than the largest possible unprotected seam of this height.
    const protectionCost = 625 * h + 1;
    const parent = new Int8Array(cells);
    let previous = new Float64Array(w + 2);
    let current = new Float64Array(w + 2);
    previous[0] = previous[w + 1] = current[0] = current[w + 1] = Infinity;

    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        const base = energies[i];
        if (!Number.isFinite(base)) throw new RangeError("Energy values must be finite.");
        // A tie keeps the seam straight. Equally good diagonals favor the left.
        let step = 0;
        let best = previous[x + 1];
        if (previous[x] < best) {
          best = previous[x];
          step = -1;
        }
        if (previous[x + 2] < best) {
          best = previous[x + 2];
          step = 1;
        }
        parent[i] = step;
        current[x + 1] = best + base + (mask && mask[i] ? protectionCost : 0);
      }
      const swap = previous;
      previous = current;
      current = swap;
    }

    // Equal-cost endpoints favor the center, with the left one winning a tie.
    // A featureless image therefore sheds a center column instead of an edge.
    const center = (w - 1) / 2;
    let end = Math.floor(center);
    for (let x = 0; x < w; x++) {
      if (previous[x + 1] < previous[end + 1] ||
          (previous[x + 1] === previous[end + 1] && Math.abs(x - center) < Math.abs(end - center))) {
        end = x;
      }
    }

    const seam = new Int32Array(h);
    for (let y = h - 1; y >= 0; y--) {
      seam[y] = end;
      end += parent[y * w + end];
    }
    return seam;
  }

  function removeSeam(rgba, mask, w, h, seam) {
    const cells = cellCount(w, h);
    if (w < 2) throw new RangeError("Removing a seam requires at least two columns.");
    checkLength(rgba, cells * 4, "RGBA");
    if (mask != null) checkLength(mask, cells, "Mask");
    checkLength(seam, h, "Seam");
    for (let y = 0; y < h; y++) {
      const x = seam[y];
      if (!Number.isInteger(x) || x < 0 || x >= w || (y > 0 && Math.abs(x - seam[y - 1]) > 1)) {
        throw new RangeError("Seam columns must be in bounds and connected across rows.");
      }
    }

    const source = rgba.subarray ? rgba : Uint8ClampedArray.from(rgba);
    const sourceMask = mask == null || mask.subarray ? mask : Uint8Array.from(mask);
    const pixels = new Uint8ClampedArray((cells - h) * 4);
    const nextMask = sourceMask == null ? null : new Uint8Array(cells - h);
    for (let y = 0; y < h; y++) {
      const start = y * w;
      const cut = start + seam[y];
      const dest = start - y;
      pixels.set(source.subarray(start * 4, cut * 4), dest * 4);
      pixels.set(source.subarray((cut + 1) * 4, (start + w) * 4), (cut - y) * 4);
      if (nextMask) {
        nextMask.set(sourceMask.subarray(start, cut), dest);
        nextMask.set(sourceMask.subarray(cut + 1, start + w), cut - y);
      }
    }
    return {pixels, mask: nextMask};
  }

  return {energy, findSeam, removeSeam};
});
