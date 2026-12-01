// Re-run the pre-interface experiment using the shipped implementation.
// Stop after at most three model variants. Pass thresholds below.
const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');
const { measureLine, car } = require('../engine.js');

const samples = 600;
function ellipse(rx, ry, offset) {
  return Array.from({ length: samples }, (_, i) => {
    const angle = i * 2 * Math.PI / samples;
    const c = Math.cos(angle), s = Math.sin(angle);
    const dx = -rx*s, dy = ry*c, norm = Math.hypot(dx, dy);
    const shift = offset * Math.max(0, c)**3;
    assert.ok(Math.abs(shift) <= 10, '10 m half-width exceeded');
    return { x: rx*c-shift*dy/norm, y: ry*s+shift*dx/norm };
  });
}

const analytic = 2*Math.PI*100 / Math.sqrt(car.lateral*100);
const circle = measureLine(ellipse(100, 100, 0));
const errorPercent = 100 * Math.abs(circle.lapTime/analytic - 1);
const baseline = measureLine(ellipse(150,55,0));
const edited = measureLine(ellipse(150,55,9));
for (let i = 0; i < samples; i++) {
  const j = (i+1) % samples, a = edited.points[i], b = edited.points[j];
  const ds = Math.hypot(b.x-a.x, b.y-a.y);
  const delta = edited.speeds[j]**2 - edited.speeds[i]**2;
  assert.ok(delta <= 2*car.accel*ds+1e-9 && -delta <= 2*car.brake*ds+1e-9);
}
const latencies = Array.from({ length: 101 }, () => {
  const start = performance.now();
  measureLine(ellipse(150,55,9));
  return performance.now() - start;
}).sort((a,b) => a-b);
console.log(JSON.stringify({ samples, analytic, circleSeconds: circle.lapTime, errorPercent,
  baselineSeconds: baseline.lapTime, editedSeconds: edited.lapTime,
  timeDifference: edited.lapTime-baseline.lapTime, medianMs: latencies[50] }, null, 2));
assert.ok(errorPercent < 1 && Math.abs(edited.lapTime-baseline.lapTime) > 0.15 && latencies[50] < 35);
