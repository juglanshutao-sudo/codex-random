(() => {
  'use strict';
  const press = globalThis.Press ||= {};
  const turn = 2 * Math.PI;

  function stats({ fixed, rolling }) {
    let a = fixed;
    let b = rolling;
    while (b) [a, b] = [b, a % b];
    return { orbits: rolling / a, lobes: fixed / a };
  }

  function geometry(layer) {
    const { orbits, lobes } = stats(layer);
    const outside = layer.mode === 'outside';
    // The unit disk holds the entire mechanism, including the far rim outside.
    const unit = layer.scale / (outside ? layer.fixed + 2 * layer.rolling : layer.fixed);
    const fixedRadius = layer.fixed * unit;
    const rollingRadius = layer.rolling * unit;
    return {
      fixedRadius, rollingRadius, lobes,
      centerRadius: fixedRadius + (outside ? rollingRadius : -rollingRadius),
      penRadius: rollingRadius * layer.hole * (outside ? -1 : 1),
      orbitRate: orbits * turn,
      spinRate: (orbits + (outside ? lobes : -lobes)) * turn,
      phase: layer.rotation * turn / 360
    };
  }

  function sample(g, progress) {
    // Use the identical floating-point endpoint for the two ends of the seam.
    const t = progress === 1 ? 0 : progress;
    const orbit = g.phase + t * g.orbitRate;
    const spin = g.phase + t * g.spinRate;
    const cos = Math.cos(orbit);
    const sin = Math.sin(orbit);
    const cx = g.centerRadius * cos;
    const cy = g.centerRadius * sin;
    const px = g.penRadius * Math.cos(spin);
    const py = g.penRadius * Math.sin(spin);
    return {
      x: cx + px, y: cy + py, cx, cy,
      contactX: g.fixedRadius * cos, contactY: g.fixedRadius * sin,
      dx: -cy * g.orbitRate - py * g.spinRate,
      dy: cx * g.orbitRate + px * g.spinRate
    };
  }

  function pose(layer, progress) {
    const g = geometry(layer);
    const { x, y, cx, cy, contactX, contactY } = sample(g, progress);
    return { x, y, cx, cy, contactX, contactY, fixedRadius: g.fixedRadius, rollingRadius: g.rollingRadius };
  }

  const pair = (x, y) => Number(x.toFixed(5)) + ',' + Number(y.toFixed(5));

  function cubic(start, end, duration) {
    const handle = duration / 3;
    return 'C' + pair(start.x + start.dx * handle, start.y + start.dy * handle) + ' ' +
      pair(end.x - end.dx * handle, end.y - end.dy * handle) + ' ' + pair(end.x, end.y);
  }

  let cached;
  function prepare(layer) {
    const key = [layer.fixed, layer.rolling, layer.mode, layer.hole, layer.rotation, layer.scale].join('|');
    if (cached && cached.key === key) return cached;
    const g = geometry(layer);
    // Cubic Hermite interpolation error <= max|p''''| * step^4 / 384.
    // An integer number of spans per lobe places each rim-pen cusp at a knot.
    const derivativeBound = g.centerRadius * g.orbitRate ** 4 + Math.abs(g.penRadius) * g.spinRate ** 4;
    const minSpans = (derivativeBound / (384 * 0.00015)) ** 0.25;
    const count = g.lobes * Math.ceil(minSpans / g.lobes);
    const ends = new Uint32Array(count + 1);
    let last = sample(g, 0);
    const path = ['M' + pair(last.x, last.y)];
    ends[0] = path[0].length;
    for (let i = 1; i <= count; i++) {
      const end = sample(g, i / count);
      const span = cubic(last, end, 1 / count);
      path.push(span);
      ends[i] = ends[i - 1] + span.length;
      last = end;
    }
    // A single indexed repeat serves consecutive animation frames. Edits or a
    // new active layer replace it, even when callers mutate a layer in place.
    path.push('Z');
    cached = { key, g, count, ends, path: path.join('') };
    return cached;
  }

  function trace(layer) {
    return prepare(layer).path;
  }

  function partialTrace(layer, progress) {
    const { g, count, ends, path } = prepare(layer);
    if (progress >= 1) return path;
    if (progress <= 0) return path.slice(0, ends[0]);
    const whole = Math.floor(progress * count);
    const start = whole / count;
    const prefix = path.slice(0, ends[whole]);
    if (progress <= start) return prefix;
    // Retain every finished cubic and evaluate just the growing span from the
    // last knot to the current physical pen position and tangent.
    return prefix + cubic(sample(g, start), sample(g, progress), progress - start);
  }

  press.mechanics = { stats, pose, trace, partialTrace };
})();
