"use strict";
const assert = require("node:assert/strict");
const G = require("../geometry.js");
const dist = ([x, y], [u, v]) => Math.hypot(x - u, y - v);
const hyperbolic = (p, q) =>
  Math.acosh(
    1 +
      (2 * dist(p, q) ** 2) /
        ((1 - Math.hypot(...p) ** 2) * (1 - Math.hypot(...q) ** 2)),
  );
let maxError = 0;
for (const sides of [5, 6, 7]) {
  const { mirrors } = G.mirrorSystem(sides);
  for (const [i, m] of mirrors.entries()) {
    const p = [0.15, 0.2],
      q = [0.31, -0.18],
      next = mirrors[(i + 1) % sides];
    assert.ok(
      Math.abs(m.x * m.x + m.y * m.y - m.radius * m.radius - 1) < 1e-12,
    );
    assert.ok(
      Math.abs(
        dist([m.x, m.y], [next.x, next.y]) ** 2 - 2 * m.radius * m.radius,
      ) < 1e-12,
    );
    const vector = [p[0] - m.x, p[1] - m.y],
      k = (m.radius * m.radius) / (vector[0] ** 2 + vector[1] ** 2);
    assert.ok(
      dist(G.point(m.map, p), [m.x + k * vector[0], m.y + k * vector[1]]) <
        1e-12,
    );
    const inverse = G.point(m.map, G.point(m.map, p));
    const error = dist(p, inverse);
    maxError = Math.max(maxError, error);
    assert.ok(error < 1e-13);
    assert.ok(
      Math.abs(
        hyperbolic(p, q) - hyperbolic(G.point(m.map, p), G.point(m.map, q)),
      ) < 1e-12,
    );
    assert.ok(
      dist(
        G.point(G.compose(m.map, next.map), p),
        G.point(m.map, G.point(next.map, p)),
      ) < 1e-12,
    );
  }
  const o = G.orbit(sides, 5);
  assert.equal(G.orbit(sides, 0).total, 1);
  assert.equal(G.orbit(sides, 1).total, 1 + sides);
  assert.equal(G.orbit(sides, 2).total, 1 + sides + sides * (sides - 2));
  const uncensored = G.orbit(sides, 5, 0);
  const keys = uncensored.visible.map((tile) =>
    tile.center.map((n) => Math.round(n * 1e8)).join(","),
  );
  assert.equal(new Set(keys).size, uncensored.total);
  const byWord = new Map(
    uncensored.visible.map((tile) => [tile.word.join(","), tile]),
  );
  for (const tile of uncensored.visible.slice(1)) {
    const parent = byWord.get(tile.word.slice(0, -1).join(","));
    const neighbor = G.compose(parent.t, mirrors[tile.last].map);
    assert.ok(dist(G.point(neighbor, [0, 0]), tile.center) < 1e-12);
    assert.equal(tile.word.length, tile.depth);
  }
  assert.ok(o.duplicate > 0 && o.culled > 0);
  assert.ok(o.visible.every(({ center }) => Math.hypot(...center) < 1));
  console.log(
    JSON.stringify({
      sides,
      depth: 5,
      total: o.total,
      visible: o.visible.length,
      culled: o.culled,
      duplicate: o.duplicate,
    }),
  );
}
console.log("Maximum double-reflection error:", maxError);
