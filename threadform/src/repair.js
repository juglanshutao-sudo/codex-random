(function () {
  'use strict';

  const commonJS = typeof module !== 'undefined' && module.exports;
  const solver = commonJS ? require('./solver.js') : globalThis.ThreadSolver;
  // Roundoff should not distinguish mirror-image alternatives on the 200 mm ring.
  const tieTolerance = 1e-10;

  function separated(a, b, count) {
    const gap = Math.abs(a - b);
    return Math.min(gap, count - gap) >= Math.ceil(count / 24);
  }

  // For one contiguous run of blocked landings, each row contains the cheapest
  // route arriving at each open pin. Unchanged pins on either side are anchors.
  function replaceRun(path, start, end, openPins, points) {
    const count = points.length;
    const predecessors = [];
    let previous = [{ pin: path[start - 1], dx: 0, dy: 0, squared: 0, cost: 0 }];

    for (let step = start; step < end; step++) {
      const original = points[path[step]];
      const parents = new Int16Array(openPins.length).fill(-1);
      const next = openPins.map((pin, j) => {
        const dx = points[pin].x - original.x;
        const dy = points[pin].y - original.y;
        const squared = dx * dx + dy * dy;
        let cost = Infinity;
        for (let k = 0; k < previous.length; k++) {
          const from = previous[k];
          if (!separated(from.pin, pin, count)) continue;
          // Integrate squared displacement between corresponding points on the
          // original and replacement chords as their endpoint shifts interpolate.
          const strokeCost = (from.squared + from.dx * dx + from.dy * dy + squared) / 3;
          const candidate = from.cost + strokeCost;
          if (candidate < cost - tieTolerance) {
            cost = candidate;
            parents[j] = k;
          }
        }
        return { pin, dx, dy, squared, cost };
      });
      previous = next;
      predecessors.push(parents);
    }

    let best = Infinity;
    let arrival = -1;
    const hasOutgoing = end < path.length;
    for (let j = 0; j < previous.length; j++) {
      const last = previous[j];
      if (hasOutgoing && !separated(last.pin, path[end], count)) continue;
      // The outgoing anchor has zero displacement. A final landing has no outgoing chord.
      const cost = last.cost + (hasOutgoing ? last.squared / 3 : 0);
      if (cost < best - tieTolerance) {
        best = cost;
        arrival = j;
      }
    }
    if (arrival === -1) throw new RangeError('No legal winding route through the open pins.');
    for (let step = end - 1; step >= start; step--) {
      path[step] = openPins[arrival];
      arrival = predecessors[step - start][arrival];
    }
    return best;
  }

  function repair(basePath, pinCount, prefix, center) {
    const ring = solver.pins(pinCount);
    if (!Array.isArray(basePath) && !(ArrayBuffer.isView(basePath) && Number.isInteger(basePath.length))) {
      throw new TypeError('Expected an ordered pin sequence.');
    }
    const path = Array.from(basePath);
    const total = Math.max(0, path.length - 1);
    if (!Number.isInteger(prefix) || prefix < 0 || prefix > total) {
      throw new RangeError('Wound segment count lies outside the issued plan.');
    }
    if (!Number.isInteger(center) || center < 0 || center >= pinCount) {
      throw new RangeError('Closure center lies outside the pin ring.');
    }
    for (let i = 0; i < path.length; i++) {
      if (!Number.isInteger(path[i]) || path[i] < 0 || path[i] >= pinCount) {
        throw new RangeError('Issued plan contains an invalid pin.');
      }
      if (i > 0 && !separated(path[i - 1], path[i], pinCount)) {
        throw new RangeError('Issued plan contains pins below the minimum winding separation.');
      }
    }
    const blocked = Array.from({ length: 5 }, (_, i) => (center - 2 + i + pinCount) % pinCount);
    const closed = new Set(blocked);
    const openPins = [];
    for (let pin = 0; pin < pinCount; pin++) {
      if (!closed.has(pin)) openPins.push(pin);
    }
    const scale = 100 / (.5 - ring[0].y);
    const points = ring.map(p => ({ x: (p.x - .5) * scale, y: (p.y - .5) * scale }));

    let cost = 0;
    const changed = [];
    for (let i = prefix + 1; i < path.length;) {
      if (!closed.has(path[i])) {
        i++;
        continue;
      }
      const start = i;
      while (i < path.length && closed.has(path[i])) {
        changed.push(i);
        i++;
      }
      cost += replaceRun(path, start, i, openPins, points);
    }
    return { path, blocked, changed, cost };
  }

  const api = { repair };
  if (commonJS) module.exports = api;
  else globalThis.ThreadRepair = api;
})();
