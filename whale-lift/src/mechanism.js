(function () {
  'use strict';

  const BASE = 25;
  const MAX_LIFT = 20;
  const KNOT_INTERVAL = 45;
  const RAD = Math.PI / 180;
  const STEP = 0.5;
  const EPS = 1e-9;

  function normal(degrees) {
    const radians = degrees * RAD;
    // A clockwise turn in SVG maps this local normal to screen up (0, -1).
    return { x: -Math.sin(radians), y: -Math.cos(radians) };
  }
  const normals = Array.from({ length: 360 / STEP }, (_, index) => normal(index * STEP));

  // Uniform-knot monotone cubic Hermite interpolation. A reversal or a flat
  // neighbor gets a horizontal tangent; otherwise take the harmonic mean.
  function tangent(left, right) {
    return left * right > 0 ? 2 * left * right / (left + right) : 0;
  }

  function desired(knots, degrees) {
    const phase = ((degrees % 360) + 360) % 360 / KNOT_INTERVAL;
    const index = Math.floor(phase);
    const t = phase - index;
    const left = knots[index];
    const right = knots[(index + 1) % 8];
    const slope = right - left;
    const m0 = tangent(left - knots[(index + 7) % 8], slope);
    const m1 = tangent(slope, knots[(index + 2) % 8] - right);
    return left + t * (m0 + t * (3 * slope - 2 * m0 - m1 + t * (m0 + m1 - 2 * slope)));
  }

  // Clip a convex polygon to the material side of one follower plane.
  function clip(points, n, offset) {
    const result = [];
    let previous = points[points.length - 1];
    let previousDistance = n.x * previous.x + n.y * previous.y - offset;
    for (const point of points) {
      const distance = n.x * point.x + n.y * point.y - offset;
      if ((distance > 0) !== (previousDistance > 0)) {
        const t = previousDistance / (previousDistance - distance);
        result.push({
          x: previous.x + t * (point.x - previous.x),
          y: previous.y + t * (point.y - previous.y)
        });
      }
      if (distance <= 0) result.push(point);
      previous = point;
      previousDistance = distance;
    }
    return result;
  }

  function supportLift(points, n) {
    let support = -Infinity;
    for (const p of points) support = Math.max(support, p.x * n.x + p.y * n.y);
    const lift = support - BASE;
    return Math.abs(lift) < EPS ? 0 : lift;
  }

  function actual(solution, degrees) {
    return supportLift(solution.points, normal(degrees % 360));
  }

  function solve(knots) {
    if (knots.length !== 8 || !Array.from(knots).every(h => Number.isFinite(h) && h >= 0 && h <= MAX_LIFT)) {
      throw new RangeError('Choose eight lift heights between 0 and 20 mm.');
    }
    const limit = 2 * (BASE + MAX_LIFT);
    let points = [
      { x: -limit, y: -limit }, { x: limit, y: -limit },
      { x: limit, y: limit }, { x: -limit, y: limit }
    ];
    const targets = normals.map((_, index) => desired(knots, index * STEP));
    for (let i = 0; i < normals.length; i++) {
      points = clip(points, normals[i], BASE + targets[i]);
    }
    // Coincident plane intersections can leave two copies of a vertex.
    points = points.filter((p, i) => {
      const prev = points[(i + points.length - 1) % points.length];
      return Math.abs(p.x - prev.x) > EPS || Math.abs(p.y - prev.y) > EPS;
    });

    // Half-degree sampled metrics. Between normals, the polygon can exceed a
    // continuous request by <0.003 mm. The target cubic has |h''| <= 195
    // mm/rad², giving <0.00186 mm linear-interpolation error. Replacing those
    // linear weights with the bounding planes' sine weights adds <0.00058 mm.
    // actual() reads the physical polygon, including this sub-sample difference.
    let minLift = Infinity;
    let maxLift = -Infinity;
    let maxLoss = 0;
    let worstAngle = 0;
    for (let i = 0; i < normals.length; i++) {
      const measured = supportLift(points, normals[i]);
      minLift = Math.min(minLift, measured);
      maxLift = Math.max(maxLift, measured);
      const loss = targets[i] - measured;
      if (loss > maxLoss + EPS) {
        maxLoss = loss;
        worstAngle = i * STEP;
      }
    }
    const travel = maxLift - minLift < EPS ? 0 : maxLift - minLift;
    return { points, maxLoss, worstAngle, travel, minLift, maxLift };
  }

  const api = { BASE, MAX_LIFT, desired, solve, actual };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else globalThis.WhaleMechanism = api;
})();
