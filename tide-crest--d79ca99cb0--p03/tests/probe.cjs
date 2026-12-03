const assert = require('node:assert/strict')
const T = 745.236
for (const b of [0.18, 0.25, 0.26, 0.32, 0.40]) {
  const x = b <= 0.25 ? 0 : Math.acos(1/(4*b))
  const height = u => Math.cos(u) - b*Math.cos(2*u)
  const drop = height(x)-height(0)
  const separation = x*T/Math.PI
  const formula = b <= 0.25 ? 0 : 1/(8*b) + 2*b - 1
  assert.ok(Math.abs(drop-formula)<1e-12)
  console.log(b, separation.toFixed(3), drop.toFixed(6), separation >= 30 && drop >= 0.015)
}
