(() => {
  "use strict";

  const fractions = Object.freeze([0, 0.07, 0.22, 0.44, 0.66, 0.84, 1]);

  // One-sided PCHIP derivative, limited to preserve the endpoint's shape.
  function endSlope(width, nextWidth, rise, nextRise) {
    const slope = ((2 * width + nextWidth) * rise - width * nextRise) / (width + nextWidth);
    if (Math.sign(slope) !== Math.sign(rise)) return 0;
    if (Math.sign(rise) !== Math.sign(nextRise) && Math.abs(slope) > 3 * Math.abs(rise)) {
      return 3 * rise;
    }
    return slope;
  }

  function profileSlopes(knots, radii) {
    const widths = knots.slice(1).map((z, i) => z - knots[i]);
    const rises = widths.map((width, i) => (radii[i + 1] - radii[i]) / width);
    const last = rises.length - 1;
    const slopes = [endSlope(widths[0], widths[1], rises[0], rises[1])];
    for (let i = 1; i <= last; i++) {
      const before = rises[i - 1];
      const after = rises[i];
      if (before === 0 || after === 0 || Math.sign(before) !== Math.sign(after)) {
        slopes.push(0);
      } else {
        const w1 = 2 * widths[i] + widths[i - 1];
        const w2 = widths[i] + 2 * widths[i - 1];
        slopes.push((w1 + w2) / (w1 / before + w2 / after));
      }
    }
    slopes.push(endSlope(widths[last], widths[last - 1], rises[last], rises[last - 1]));
    return slopes;
  }

  function sampleProfile(height, radii, wall) {
    const knots = fractions.map(fraction => height * fraction);
    const slopes = profileSlopes(knots, radii);
    const samples = [{ z: 0, r: radii[0] }];
    // Keep ordinary vessels at 1 mm resolution and bound work on oversized inputs.
    const step = Math.max(1, height / 10000);
    for (let i = 0; i < knots.length - 1; i++) {
      const bottom = knots[i];
      const top = knots[i + 1];
      const width = top - bottom;
      const count = Math.ceil(width / step);
      const heights = [];
      for (let j = 1; j < count; j++) heights.push(bottom + width * (j / count));
      if (wall > bottom && wall < top && !heights.includes(wall)) {
        heights.push(wall);
        heights.sort((a, b) => a - b);
      }
      const a = radii[i];
      const b = radii[i + 1];
      for (const z of heights) {
        const t = (z - bottom) / width;
        const u = 1 - t;
        const r = a + (b - a) * t * t * (3 - 2 * t)
          + width * t * u * (u * slopes[i] - t * slopes[i + 1]);
        samples.push({ z, r: Math.max(Math.min(a, b), Math.min(Math.max(a, b), r)) });
      }
      samples.push({ z: top, r: b });
    }
    return samples;
  }

  function frustumMl(depth, bottomR, topR) {
    return Math.PI * depth * (bottomR * bottomR + bottomR * topR + topR * topR) / 3000;
  }

  function lowerBound(values, target) {
    let low = 0;
    let high = values.length - 1;
    while (low < high) {
      const mid = Math.floor((low + high) / 2);
      if (values[mid] < target) low = mid + 1;
      else high = mid;
    }
    return low;
  }

  function model({ height, radii, wall }) {
    if (!Number.isFinite(height) || height <= 0) throw new RangeError("Height must be positive.");
    if (!Number.isFinite(wall) || wall < 0 || wall > height) {
      throw new RangeError("Wall thickness must lie between zero and the vessel height.");
    }
    if (!Array.isArray(radii) || radii.length !== fractions.length
      || !Array.from(radii).every(r => Number.isFinite(r) && r >= 0)) {
      throw new RangeError("The profile needs seven finite, nonnegative radii.");
    }

    const outer = sampleProfile(height, radii, wall);
    const inner = outer.filter(point => point.z >= wall)
      .map(({ z, r }) => ({ z, r: Math.max(0, r - wall) }));
    const levels = inner.map(point => point.z);
    const totals = [0];
    for (let i = 1; i < inner.length; i++) {
      const a = inner[i - 1];
      const b = inner[i];
      totals.push(totals[i - 1] + frustumMl(b.z - a.z, a.r, b.r));
    }
    const capacity = totals[totals.length - 1];
    if (!Number.isFinite(capacity)) throw new RangeError("Dimensions exceed the supported numeric range.");

    function partialVolume(i, z) {
      const a = inner[i - 1];
      const b = inner[i];
      const depth = z - a.z;
      const r = a.r + (b.r - a.r) * (depth / (b.z - a.z));
      return frustumMl(depth, a.r, r);
    }

    function volumeAt(z) {
      if (typeof z !== "number" || Number.isNaN(z)) throw new TypeError("A numeric level is required.");
      if (z <= wall) return 0;
      if (z >= height) return capacity;
      const i = lowerBound(levels, z);
      return totals[i - 1] + partialVolume(i, z);
    }

    function levelFor(ml) {
      if (typeof ml !== "number" || Number.isNaN(ml)) throw new TypeError("A numeric volume is required.");
      if (ml <= 0 || capacity === 0) return wall;
      if (ml >= capacity) return height;
      const i = lowerBound(totals, ml);
      if (ml === totals[i]) return levels[i];
      const target = ml - totals[i - 1];
      let low = levels[i - 1];
      let high = levels[i];
      // The partial frustum volume is monotone even for a pointed cavity.
      for (let j = 0; j < 45; j++) {
        const mid = low + (high - low) / 2;
        if (partialVolume(i, mid) < target) low = mid;
        else high = mid;
      }
      return low + (high - low) / 2;
    }

    return { outer, inner, capacity, maxRadius: Math.max(...radii), height, wall, volumeAt, levelFor };
  }

  globalThis.KilnGeometry = Object.freeze({ fractions, model });
})();
