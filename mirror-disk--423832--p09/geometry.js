/* Left-composition in SU(1,1), with an orientation bit for anti-Möbius maps. */
(function (scope) {
  "use strict";
  const identity = [1, 0, 0, 0, 0];
  function mirrorSystem(sides) {
    const angle = Math.PI / sides;
    // Adjacent equal inversion circles meet orthogonally.
    const distance = 1 / Math.sqrt(Math.cos(2 * angle));
    const radius = Math.sqrt(distance * distance - 1);
    const mirrors = Array.from({ length: sides }, (_, i) => {
      const theta = (2 * i + 1) * angle - Math.PI / 2;
      const x = distance * Math.cos(theta),
        y = distance * Math.sin(theta);
      return { x, y, radius, map: [-y, x, 0, -1, 1] };
    });
    return { mirrors, inradius: distance - radius };
  }
  function compose(t, s) {
    const [a, b, c, d, odd] = t;
    const [e, im, f, jm] = s;
    const h = odd ? -im : im,
      j = odd ? -jm : jm;
    const A = a * e - b * h + c * f + d * j,
      B = a * h + b * e + d * f - c * j;
    const C = a * f - b * j + c * e + d * h,
      D = a * j + b * f + d * e - c * h;
    const scale = Math.hypot(A, B);
    return [A / scale, B / scale, C / scale, D / scale, odd ^ s[4]];
  }
  function point(t, p) {
    const [a, b, c, d, odd] = t,
      x = p[0],
      y = odd ? -p[1] : p[1];
    const u = a * x - b * y + c,
      v = a * y + b * x + d;
    const q = c * x + d * y + a,
      r = c * y - d * x - b,
      n = q * q + r * r;
    return [(u * q + v * r) / n, (v * q - u * r) / n];
  }
  function orbit(sides, depth, minSize = 0.007) {
    const { mirrors, inradius } = mirrorSystem(sides);
    const all = [{ t: identity, last: -1, depth: 0, word: [], center: [0, 0] }];
    const seen = new Set(["0,0"]);
    const visible = [];
    let duplicate = 0;
    for (let pos = 0; pos < all.length; pos++) {
      const tile = all[pos];
      const [x, y] = tile.center;
      if ((1 - x * x - y * y) * inradius >= minSize) visible.push(tile);
      if (tile.depth === depth) continue;
      for (let side = 0; side < sides; side++) {
        if (side === tile.last) continue;
        const t = compose(tile.t, mirrors[side].map);
        const center = point(t, [0, 0]);
        const key = center.map((n) => Math.round(n * 1e8)).join(",");
        if (seen.has(key)) {
          duplicate++;
          continue;
        }
        seen.add(key);
        all.push({
          t,
          center,
          last: side,
          depth: tile.depth + 1,
          word: [...tile.word, side],
        });
      }
    }
    return {
      visible,
      total: all.length,
      duplicate,
      culled: all.length - visible.length,
      inradius,
      mirrors,
    };
  }
  const api = { identity, mirrorSystem, compose, point, orbit };
  if (typeof module !== "undefined") module.exports = api;
  else scope.MirrorGeometry = api;
})(globalThis);
