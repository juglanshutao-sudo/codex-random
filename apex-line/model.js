/* Planar, flying-lap point mass. Coordinates and distances are meters, time
   is seconds, speeds are m/s. Grip, acceleration and braking are independent
   constants; elevation, tire transients, combined grip and drag are omitted. */
(function (root, factory) {
  const model = factory();
  if (typeof module === 'object' && module.exports) module.exports = model;
  else root.ApexModel = model;
})(globalThis, function () {
  'use strict';

  const vehicle = Object.freeze({lateral: 14, acceleration: 4.3, braking: 9.5, topSpeed: 70});
  const halfWidth = 14;
  const maxOffset = 11;

  // Control polygon of the original periodic uniform cubic B-spline.
  const anchors = [
    [265,350], [375,350], [510,350], [576,340], [595,281],
    [671,253], [740,209], [728,152], [674,88], [615,61],
    [551,82], [529,148], [470,213], [411,186], [374,106],
    [300,65], [214,94], [185,152], [112,165], [65,205],
    [91,263], [159,326], [218,349]
  ];
  function trackPoint(t) {
    const i = Math.floor(t), u = t - i, v = 1 - u, m = anchors.length;
    const a = anchors[(i + m - 1) % m], b = anchors[i % m];
    const c = anchors[(i + 1) % m], d = anchors[(i + 2) % m];
    const w0 = v*v*v/6, w1 = (3*u*u*u-6*u*u+4)/6;
    const w2 = (-3*u*u*u+3*u*u+3*u+1)/6, w3 = u*u*u/6;
    const x = a[0]*w0 + b[0]*w1 + c[0]*w2 + d[0]*w3;
    const y = a[1]*w0 + b[1]*w1 + c[1]*w2 + d[1]*w3;
    const q0 = -v*v/2, q1 = 1.5*u*u-2*u, q2 = -1.5*u*u+u+0.5, q3 = u*u/2;
    const dx = a[0]*q0 + b[0]*q1 + c[0]*q2 + d[0]*q3;
    const dy = a[1]*q0 + b[1]*q1 + c[1]*q2 + d[1]*q3;
    const norm = Math.hypot(dx, dy);
    return {x, y, nx: -dy/norm, ny: dx/norm};
  }
  const distance = (a, b) => Math.hypot(b.x-a.x, b.y-a.y);
  function sampleTrack(count) {
    const steps = anchors.length * 64;
    const cumulative = [0];
    let prev = trackPoint(0);
    for (let i = 1; i <= steps; i++) {
      const p = trackPoint(i / 64);
      cumulative.push(cumulative[i-1] + distance(prev, p));
      prev = p;
    }
    const result = [];
    let end = 1;
    for (let i = 0; i < count; i++) {
      const s = i / count * cumulative[steps];
      while (cumulative[end] < s) end++;
      const u = (s - cumulative[end-1]) / (cumulative[end] - cumulative[end-1]);
      const p = trackPoint((end - 1 + u) / 64);
      p.station = i === 0 ? 0 : result[i-1].station + distance(result[i-1], p);
      result.push(p);
    }
    return result;
  }
  const center = sampleTrack(640);
  const n = center.length;
  const trackLength = center[n-1].station + distance(center[n-1], center[0]);
  const gates = [
    ['南岸弯', 565, 326], ['折桥弯', 613, 270], ['东发夹', 727, 183],
    ['望海弯', 607, 74], ['内湾', 462, 194], ['北岬弯', 299, 80],
    ['林间弯', 183, 145], ['西回头', 78, 212]
  ].map(([name, x, y]) => {
    let index = 0;
    for (let i = 1; i < n; i++) {
      if (distance(center[i], {x, y}) < distance(center[index], {x, y})) index = i;
    }
    return {name, index};
  });
  const zero = Object.freeze(gates.map(() => 0));
  // Periodic quintic smoothstep is monotone with zero slope and curvature at both gates.
  const weights = center.map((_, i) => {
    let k = gates.findIndex(g => g.index > i);
    if (k === -1) k = 0;
    const j = (k + gates.length - 1) % gates.length;
    const gap = (gates[k].index - gates[j].index + n) % n;
    const u = ((i - gates[j].index + n) % n) / gap;
    return {j, k, w: u*u*u*(10+u*(-15+6*u))};
  });

  function solvePath(points, car = vehicle) {
    const count = points.length;
    const edges = points.map((p, i) => distance(p, points[(i+1) % count]));
    // Circumcircle curvature from three successive stations. Squared speed
    // makes both longitudinal limits linear in the distance of each segment.
    const squared = points.map((p, i) => {
      const prev = points[(i+count-1) % count], next = points[(i+1) % count];
      const cross = (p.x-prev.x)*(next.y-p.y) - (p.y-prev.y)*(next.x-p.x);
      const denominator = edges[(i+count-1) % count] * edges[i] * distance(prev, next);
      const curvature = 2*Math.abs(cross) / denominator;
      return Math.min(car.topSpeed ** 2, car.lateral / curvature);
    });
    // Start at the globally slowest corner. Every monotone propagation can
    // travel around the entire ring, including across the start/finish.
    const slowest = squared.indexOf(Math.min(...squared));
    for (let s = 0; s < count; s++) {
      const i = (slowest+s) % count, j = (i+1) % count;
      squared[j] = Math.min(squared[j], squared[i] + 2*car.acceleration*edges[i]);
    }
    for (let s = count-1; s >= 0; s--) {
      const i = (slowest+s) % count, j = (i+1) % count;
      squared[i] = Math.min(squared[i], squared[j] + 2*car.braking*edges[i]);
    }
    const speeds = squared.map(Math.sqrt), times = [0], distances = [0];
    edges.forEach((ds, i) => {
      times.push(times[i] + 2*ds/(speeds[i] + speeds[(i+1) % count]));
      distances.push(distances[i] + ds);
    });
    return {points, speeds, times, distances, length: distances[count], lap: times[count]};
  }

  function solve(offsets = zero) {
    const values = gates.map((_, i) => {
      const raw = offsets[i];
      return Number.isFinite(raw) ? Math.max(-maxOffset, Math.min(maxOffset, raw)) : 0;
    });
    const points = center.map((p, i) => {
      const {j, k, w} = weights[i];
      const offset = values[j] + (values[k]-values[j])*w;
      return {x: p.x+p.nx*offset, y: p.y+p.ny*offset};
    });
    return solvePath(points);
  }

  function atTime(run, time) {
    let t = time % run.lap;
    if (t < 0) t += run.lap;
    let i = 0, hi = run.points.length;
    while (i+1 < hi) {
      const mid = Math.floor((i+hi)/2);
      if (run.times[mid] <= t) i = mid;
      else hi = mid;
    }
    const j = (i+1) % run.points.length;
    const p = run.points[i], q = run.points[j];
    const elapsed = t-run.times[i], duration = run.times[i+1]-run.times[i];
    const speed = run.speeds[i] + (run.speeds[j]-run.speeds[i]) * elapsed/duration;
    const traveled = (run.speeds[i]+speed)*elapsed/2;
    const fraction = traveled / (run.distances[i+1]-run.distances[i]);
    return {index: i, fraction, speed, x: p.x + fraction*(q.x-p.x), y: p.y + fraction*(q.y-p.y)};
  }

  return {center, gates, zero, halfWidth, maxOffset, trackLength, vehicle, solve, solvePath, atTime};
});
