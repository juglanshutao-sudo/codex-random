(function () {
  'use strict';

  // Detector coordinates are measured in pixels along the detector normal.
  // The same starting coordinate and steps keep projection and backprojection adjoint.
  function geometry(n, bins, degrees) {
    const radians = degrees * Math.PI / 180;
    const cos = Math.cos(radians);
    const sin = Math.sin(radians);
    const dx = Math.abs(cos) < Number.EPSILON ? 0 : cos;
    const dy = Math.abs(sin) < Number.EPSILON ? 0 : sin;
    const origin = (bins - 1) / 2 - (n - 1) / 2 * (dx + dy);
    return { dx, dy, origin };
  }

  function project(pixels, n, degrees) {
    const minimum = Math.ceil(n * Math.SQRT2) + 2;
    const bins = minimum % 2 ? minimum : minimum + 1;
    const projection = new Float64Array(bins);
    const { dx, dy, origin } = geometry(n, bins, degrees);
    for (let y = 0; y < n; y++) {
      const row = origin + y * dy;
      for (let x = 0; x < n; x++) {
        const position = row + x * dx;
        const left = Math.floor(position);
        const fraction = position - left;
        const value = pixels[y * n + x];
        projection[left] += value * (1 - fraction);
        projection[left + 1] += value * fraction;
      }
    }
    return projection;
  }

  function filter(projection) {
    const bins = projection.length;
    const filtered = Float64Array.from(projection, value => value * 0.25);
    // Each pair of bins contributes both symmetric taps. Samples beyond the
    // detector are zero, so a ray near the edge never wraps to the other side.
    for (let k = 1; k < bins; k += 2) {
      const weight = -1 / (Math.PI * k) ** 2;
      for (let left = 0; left + k < bins; left++) {
        const right = left + k;
        filtered[left] += weight * projection[right];
        filtered[right] += weight * projection[left];
      }
    }
    return filtered;
  }

  function accumulate(sum, n, filtered, degrees) {
    const { dx, dy, origin } = geometry(n, filtered.length, degrees);
    for (let y = 0; y < n; y++) {
      const row = origin + y * dy;
      for (let x = 0; x < n; x++) {
        const position = row + x * dx;
        const left = Math.floor(position);
        const fraction = position - left;
        const a = filtered[left] ?? 0;
        const b = filtered[left + 1] ?? 0;
        sum[y * n + x] += a * (1 - fraction) + b * fraction;
      }
    }
  }

  function image(sum, count) {
    if (count === 0) return new Float32Array(sum.length);
    const scale = Math.PI / count;
    return Float32Array.from(sum, value => value * scale);
  }

  function nextAngle(degrees) {
    const measured = Array.from(degrees, degree => ((degree % 180) + 180) % 180);
    let bestAngle = null;
    let bestDistance = 0;
    for (let candidate = 0; candidate < 180; candidate += 2) {
      let nearest = 180;
      for (const angle of measured) {
        const separation = Math.abs(candidate - angle);
        nearest = Math.min(nearest, separation, 180 - separation);
      }
      if (nearest > bestDistance) {
        bestDistance = nearest;
        bestAngle = candidate;
      }
    }
    return bestAngle;
  }

  const api = { project, filter, accumulate, image, nextAngle };
  globalThis.Tomo = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
})();
