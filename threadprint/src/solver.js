(function (root) {
  'use strict';

  // Optical coverage of one thread, one sampling pixel wide, on white paper.
  const INK = 0.031;

  function pinPoint(index, pins) {
    const angle = 2 * Math.PI * index / pins;
    return {x: (1 + Math.sin(angle)) / 2, y: (1 - Math.cos(angle)) / 2};
  }

  function chordLength(a, b, pins) {
    return Math.abs(Math.sin(Math.PI * (a - b) / pins));
  }

  // Two-tap coverage along the minor axis of a chord. The slope factor
  // preserves optical weight per unit of geometric length at every angle.
  function rasterChord(start, end, size) {
    let x0 = start.x * (size - 1);
    let y0 = start.y * (size - 1);
    let x1 = end.x * (size - 1);
    let y1 = end.y * (size - 1);
    const steep = Math.abs(y1 - y0) > Math.abs(x1 - x0);
    if (steep) {
      [x0, y0] = [y0, x0];
      [x1, y1] = [y1, x1];
    }
    if (x0 > x1) {
      [x0, x1] = [x1, x0];
      [y0, y1] = [y1, y0];
    }
    const slope = (y1 - y0) / (x1 - x0);
    const weight = Math.hypot(1, slope);
    const first = Math.ceil(x0);
    const length = Math.floor(x1) - first + 1;
    const indices = new Uint16Array(length);
    const fractions = new Float32Array(length);
    for (let i = 0; i < length; i++) {
      const major = first + i;
      const minor = Math.min(size - 1, Math.max(0, y0 + (major - x0) * slope));
      const lower = Math.min(size - 2, Math.floor(minor));
      indices[i] = steep ? major * size + lower : lower * size + major;
      fractions[i] = minor - lower;
    }
    return {indices, fractions, weight, stride: steep ? 1 : size};
  }

  // At brightness b, a thread covering c of a pixel changes b to b(1-INK*c).
  // Its squared-error decrease is linear*c - quadratic*c*c. Keep these
  // signed pixel terms up to date only along the chord that actually won.
  function score(line, linear, quadratic) {
    const {indices, fractions, weight, stride} = line;
    let gain = 0;
    for (let i = 0; i < indices.length; i++) {
      const p = indices[i];
      const q = p + stride;
      const upper = weight * fractions[i];
      const lower = weight - upper;
      gain += lower * (linear[p] - lower * quadratic[p]);
      gain += upper * (linear[q] - upper * quadratic[q]);
    }
    return gain;
  }

  function solve(gray, {size = 128, pins = 144, limit = 1400} = {}) {
    if (!Number.isInteger(size) || size < 16 || size > 256 || gray?.length !== size * size)
      throw new RangeError('Expected a square 16–256 pixel grayscale image');
    if (!Number.isInteger(pins) || pins < 12 || pins > 256)
      throw new RangeError('Expected 12–256 pins');
    if (!Number.isInteger(limit) || limit < 0 || limit > 2400)
      throw new RangeError('Expected a limit of 0–2400 chords');

    const brightness = new Float64Array(gray.length).fill(255);
    const linear = new Float64Array(gray.length);
    const quadratic = new Float64Array(gray.length);
    let initialError = 0;
    for (let i = 0; i < gray.length; i++) {
      if (!Number.isInteger(gray[i]) || gray[i] < 0 || gray[i] > 255)
        throw new RangeError('Invalid grayscale pixel');
      const dx = (i % size) / (size - 1) - 0.5;
      const dy = Math.floor(i / size) / (size - 1) - 0.5;
      if (dx * dx + dy * dy > 0.25) continue;
      const error = 255 - gray[i];
      linear[i] = 2 * error * 255 * INK;
      quadratic[i] = (255 * INK) ** 2;
      initialError += error * error;
    }

    const path = [0];
    const result = {path, size, pins, reduction: 0, reason: 'blank', diameterLengths: 0};
    if (!initialError) return result;

    // A cache belongs to one solve and can be reclaimed with its worker.
    const points = Array.from({length: pins}, (_, i) => pinPoint(i, pins));
    const lines = new Array(pins * pins);
    const minGap = Math.max(2, Math.ceil(pins / 20));
    function applyInk(pixel, coverage) {
      // Pixels outside the disk have zero objective weight.
      if (!quadratic[pixel]) return;
      const light = brightness[pixel] *= 1 - INK * coverage;
      const step = light * INK;
      linear[pixel] = 2 * (light - gray[pixel]) * step;
      quadratic[pixel] = step * step;
    }

    result.reason = 'limit';
    let improvement = 0;
    for (let step = 0; step < limit; step++) {
      const current = path[step];
      const previous = path[step - 1];
      let bestPin = -1;
      let bestLine;
      let bestGain = 0;
      for (let next = 0; next < pins; next++) {
        const gap = Math.abs(next - current);
        if (gap < minGap || pins - gap < minGap || next === previous) continue;
        const key = Math.min(current, next) * pins + Math.max(current, next);
        const line = lines[key] ||= rasterChord(points[current], points[next], size);
        const gain = score(line, linear, quadratic);
        if (gain > bestGain) {
          bestGain = gain;
          bestPin = next;
          bestLine = line;
        }
      }
      if (bestPin < 0) {
        result.reason = 'converged';
        break;
      }
      const {indices, fractions, weight, stride} = bestLine;
      for (let i = 0; i < indices.length; i++) {
        const high = weight * fractions[i];
        applyInk(indices[i], weight - high);
        applyInk(indices[i] + stride, high);
      }
      improvement += bestGain;
      result.diameterLengths += chordLength(current, bestPin, pins);
      path.push(bestPin);
    }
    result.reduction = improvement / initialError;
    return result;
  }

  const api = {solve, pinPoint, chordLength, INK};
  root.ThreadSolver = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
})(globalThis);
