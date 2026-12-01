(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory(require("./seam.js"));
  } else if (typeof define === "function" && define.amd) {
    define(["./seam"], factory);
  } else {
    root.Atlas = factory(root.Seam);
  }
})(typeof globalThis === "object" ? globalThis : self, function (Seam) {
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

  function checkCuts(cuts, w, minimum) {
    if (!Number.isInteger(cuts) || cuts < minimum || cuts >= w || cuts > 0xffff) {
      throw new RangeError("Cut count is outside the supported range for this image.");
    }
  }

  function build(pixels, w, h, mask, maxCuts, onProgress) {
    const cells = cellCount(w, h);
    checkLength(pixels, cells * 4, "RGBA");
    if (mask != null) checkLength(mask, cells, "Mask");
    checkCuts(maxCuts, w, 0);
    if (onProgress != null && typeof onProgress !== "function") {
      throw new TypeError("Progress callback must be a function.");
    }
    const ranks = new Uint16Array(cells);
    if (maxCuts === 0) return ranks;

    // Keep the original column of each surviving pixel. Rows have a fixed
    // stride here even as their live prefix and the working image get narrower.
    const sourceColumns = new Int32Array(cells);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) sourceColumns[y * w + x] = x;
    }
    let working = { pixels, mask };
    for (let rank = 1; rank <= maxCuts; rank++) {
      const width = w - rank + 1;
      const energy = Seam.energy(working.pixels, width, h);
      const seam = Seam.findSeam(energy, width, h, working.mask);
      for (let y = 0; y < h; y++) {
        const row = y * w;
        const cut = row + seam[y];
        ranks[row + sourceColumns[cut]] = rank;
        sourceColumns.copyWithin(cut, cut + 1, row + width);
      }
      if (rank < maxCuts) {
        working = Seam.removeSeam(working.pixels, working.mask, width, h, seam);
      }
      if (onProgress) onProgress(rank, maxCuts);
    }
    return ranks;
  }

  function render(pixels, w, h, ranks, cuts) {
    const cells = cellCount(w, h);
    checkLength(pixels, cells * 4, "RGBA");
    checkLength(ranks, cells, "Rank map");
    checkCuts(cuts, w, 0);
    if (cuts === 0) return new Uint8ClampedArray(pixels);
    const width = w - cuts;
    const result = new Uint8ClampedArray(width * h * 4);
    let dest = 0;
    for (let y = 0; y < h; y++) {
      const row = y * w;
      for (let i = row; i < row + w; i++) {
        if (ranks[i] > 0 && ranks[i] <= cuts) continue;
        const p = i * 4;
        result[dest++] = pixels[p];
        result[dest++] = pixels[p + 1];
        result[dest++] = pixels[p + 2];
        result[dest++] = pixels[p + 3];
      }
      if (dest !== (y + 1) * width * 4) {
        throw new RangeError("Rank map does not contain the requested cuts in every row.");
      }
    }
    return result;
  }

  function path(ranks, w, h, rank) {
    const cells = cellCount(w, h);
    checkLength(ranks, cells, "Rank map");
    checkCuts(rank, w, 1);
    const result = new Int32Array(h);
    for (let y = 0; y < h; y++) {
      const row = y * w;
      let column = -1;
      for (let x = 0; x < w; x++) {
        if (ranks[row + x] === rank) {
          if (column !== -1) throw new RangeError("Duplicate seam rank in a source row.");
          column = x;
        }
      }
      if (column === -1) throw new RangeError("Requested seam rank is missing in a source row.");
      result[y] = column;
    }
    return result;
  }

  return { build, render, path };
});
