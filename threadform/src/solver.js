(function () {
  'use strict';

  const SIZE = 144;
  // The physical thread width is a fraction of the square board side.
  const LINE_WIDTH = 0.0012;
  const LINE_OPACITY = 0.39;

  // Geometry is immutable. A solve keeps all image data and stroke history local.
  const inside = Uint8Array.from({length: SIZE * SIZE}, (_, p) => {
    const x = ((p % SIZE) + .5) / SIZE - .5;
    const y = (Math.floor(p / SIZE) + .5) / SIZE - .5;
    return x * x + y * y <= .49 ** 2;
  });

  function pins(count) {
    if (![96, 144, 192].includes(count)) throw new RangeError('Choose 96, 144, or 192 pins.');
    return Array.from({ length: count }, (_, i) => {
      const angle = 2 * Math.PI * i / count;
      return { x: .5 + .49 * Math.sin(angle), y: .5 - .49 * Math.cos(angle) };
    });
  }

  // Walk the major axis at pixel centers and split coverage across the minor axis.
  // Scale each slice by actual segment length, including fractional end slices.
  function traceChord(a, b) {
    let x1 = a.x * SIZE - .5;
    let y1 = a.y * SIZE - .5;
    let x2 = b.x * SIZE - .5;
    let y2 = b.y * SIZE - .5;
    const steep = Math.abs(y2 - y1) > Math.abs(x2 - x1);
    if (steep) {
      [x1, y1] = [y1, x1];
      [x2, y2] = [y2, x2];
    }
    if (x2 < x1) {
      [x1, x2] = [x2, x1];
      [y1, y2] = [y2, y1];
    }
    const slope = (y2 - y1) / (x2 - x1);
    const opacity = Math.hypot(1, slope) * SIZE * LINE_WIDTH * LINE_OPACITY;
    const first = Math.round(x1);
    const last = Math.round(x2);
    const indices = new Uint16Array((last - first + 1) * 2);
    const coverage = new Float32Array(indices.length);
    let offset = 0;
    for (let x = first; x <= last; x++) {
      const left = Math.max(x1, x - .5);
      const right = Math.min(x2, x + .5);
      const y = y1 + ((left + right) * .5 - x1) * slope;
      const lower = Math.floor(y);
      const fraction = y - lower;
      const dose = opacity * (right - left);
      const p = steep ? x * SIZE + lower : lower * SIZE + x;
      indices[offset] = p;
      coverage[offset++] = inside[p] * dose * (1 - fraction);
      const neighbor = p + (steep ? 1 : SIZE);
      indices[offset] = neighbor;
      coverage[offset++] = inside[neighbor] * dose * fraction;
    }
    const length = Math.hypot(x2 - x1, y2 - y1);
    return { indices, coverage, lengthWeight: 1 / Math.sqrt(length), used: false };
  }

  function detailTarget(gray) {
    let sum = 0;
    let count = 0;
    for (let p = 0; p < gray.length; p++) {
      if (inside[p]) {
        sum += gray[p];
        count++;
      }
    }
    const mean = sum / count;
    const target = new Float32Array(gray.length);
    const weight = new Float32Array(gray.length);
    for (let y = 0; y < SIZE; y++) {
      for (let x = 0; x < SIZE; x++) {
        const p = y * SIZE + x;
        if (!inside[p]) continue;
        // Measure the local tone in an 11 × 11 window clipped to the pin ring.
        const radius = 5;
        const left = Math.max(0, x - radius);
        const right = Math.min(SIZE - 1, x + radius);
        const top = Math.max(0, y - radius);
        const bottom = Math.min(SIZE - 1, y + radius);
        let localSum = 0;
        let localCount = 0;
        for (let row = top; row <= bottom; row++) {
          for (let q = row * SIZE + left; q <= row * SIZE + right; q++) {
            if (inside[q]) {
              localSum += gray[q];
              localCount++;
            }
          }
        }
        // Compress broad tonal differences to leave thread available for features.
        const detail = gray[p] - localSum / localCount;
        target[p] = Math.max(0, Math.min(255, .72 * gray[p] + .28 * mean + 2.09 * detail));
        weight[p] = 1 + 3.8 * (Math.abs(detail) / 32) ** 1.5;
      }
    }
    return { target, weight };
  }

  function solve(gray, pinCount = 144, maxSteps = 1400) {
    if (!(gray instanceof Uint8Array || gray instanceof Uint8ClampedArray)) {
      throw new TypeError('Expected a row-major unsigned 8-bit grayscale raster.');
    }
    if (gray.length !== SIZE * SIZE) throw new RangeError('Expected a 144 × 144 raster.');
    if (!Number.isInteger(maxSteps) || maxSteps < 0) throw new RangeError('Expected a nonnegative integer chord budget.');
    const budget = Math.min(maxSteps, 1800);
    const path = [0];
    const points = pins(pinCount);
    if (budget === 0) return { path };
    const { target, weight } = detailTarget(gray);
    const light = new Float32Array(SIZE * SIZE).fill(255);
    const chords = Array.from({ length: pinCount }, () => new Array(pinCount));
    // A 15° minimum separation avoids stitching around the rim.
    const skip = Math.max(2, Math.ceil(pinCount / 24));
    let from = 0;
    for (let step = 0; step < budget; step++) {
      let bestGain = 0;
      let next = -1;
      for (let to = 0; to < pinCount; to++) {
        const gap = Math.abs(from - to);
        if (Math.min(gap, pinCount - gap) < skip) continue;
        let chord = chords[from][to];
        if (!chord) {
          chord = traceChord(points[from], points[to]);
          chords[from][to] = chord;
          chords[to][from] = chord;
        }
        if (chord.used) continue;
        const { indices, coverage } = chord;
        let gain = 0;
        for (let i = 0; i < indices.length; i++) {
          const p = indices[i];
          const ink = light[p] * coverage[i];
          // Weighted squared-error improvement under source-over compositing.
          gain += weight[p] * ink * (2 * (light[p] - target[p]) - ink);
        }
        // Balance total improvement against the amount of thread consumed.
        gain *= chord.lengthWeight;
        if (gain > bestGain) {
          next = to;
          bestGain = gain;
        }
      }
      // Adding any legal chord would leave the error unchanged or worsen it.
      if (next < 0) break;
      const chord = chords[from][next];
      for (let i = 0; i < chord.indices.length; i++) {
        light[chord.indices[i]] *= 1 - chord.coverage[i];
      }
      path.push(next);
      chord.used = true;
      from = next;
    }
    return { path };
  }

  const api = { SIZE, LINE_WIDTH, LINE_OPACITY, pins, solve };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else globalThis.ThreadSolver = api;
})();
