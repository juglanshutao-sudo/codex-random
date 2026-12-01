const { test } = require('node:test');
const assert = require('node:assert/strict');
const { tracks, car, gatePoint, maxOffset, solve, measureLine, atTime } = require('../engine.js');

function close(value, expected, epsilon = 1e-8) {
  assert.ok(Math.abs(value - expected) <= epsilon, `${value} differs from ${expected}`);
}

// Covers both grip-limited and top-speed-limited circles with a known analytic solution.
for (const radius of [40, 100, 600]) {
  test(`constant radius ${radius} m`, () => {
    const n = 600, expectedSpeed = Math.min(car.topSpeed, Math.sqrt(radius * car.lateral));
    const points = Array.from({length:n}, (_,i) => ({
      x: radius*Math.cos(2*Math.PI*i/n), y: radius*Math.sin(2*Math.PI*i/n)
    }));
    const lap = measureLine(points);
    lap.speeds.forEach(speed => close(speed, expectedSpeed));
    close(lap.lapTime, 2*n*radius*Math.sin(Math.PI/n)/expectedSpeed);
  });
}

// These are specific edits, measured against the centerline using the same model.
const fasterGate = { 'salt-quay': [4,-1], switchback: [3,-1], foundry: [1,-1] };
for (const track of tracks) {
  test(`${track.id}: reproducible gain and complete ghost lap`, () => {
    const baseline = solve(track), offsets = Array(6).fill(0);
    const [gate,value] = fasterGate[track.id]; offsets[gate] = value;
    const lap = solve(track,offsets);
    assert.ok(baseline.lapTime-lap.lapTime > 0.15);
    close(lap.lapTime,solve(track,offsets).lapTime,0);
    const p = gatePoint(track,gate,value), exact = lap.points[track.gates[gate].index];
    close(exact.x,p.x); close(exact.y,p.y);
    for (const t of [-1, 0, lap.lapTime, lap.lapTime+1]) {
      const car = atTime(lap,t);
      close(car.x,lap.points[0].x); close(car.y,lap.points[0].y); close(car.speed,lap.speeds[0]);
    }
    for (let i = 0; i < lap.points.length; i++) {
      const ghost = atTime(lap,lap.times[i]);
      close(ghost.x,lap.points[i].x); close(ghost.y,lap.points[i].y);
      assert.equal(ghost.index,i);
    }
    // Relocating the start line changes neither flying lap time nor the speed envelope.
    const shift = 139, points = [...lap.points.slice(shift), ...lap.points.slice(0,shift)];
    const shifted = measureLine(points,track.metersPerUnit);
    close(shifted.lapTime, lap.lapTime);
    shifted.speeds.forEach((v,i) => close(v,lap.speeds[(i+shift)%points.length]));
  });

  test(`${track.id}: all 64 extreme gate settings remain drivable and respect limits`, () => {
    const n = track.points.length;
    for (let mask = 0; mask < 64; mask++) {
      const offsets = track.gates.map((_,i) => mask & (1<<i) ? 1 : -1);
      const lap = solve(track,offsets);
      for (let i = 0; i < n; i++) {
        const j = (i+1)%n, a = lap.points[i], b = lap.points[j], base = track.points[i], baseNext = track.points[j];
        assert.ok(Math.hypot(a.x-base.x,a.y-base.y) <= maxOffset(track)+1e-8);
        // Offset curves must continue forward, including around the tightest inside turn.
        assert.ok((b.x-a.x)*(baseNext.x-base.x) + (b.y-a.y)*(baseNext.y-base.y) > 0);
        const ds = Math.hypot(b.x-a.x,b.y-a.y)*track.metersPerUnit;
        const change = lap.speeds[j]**2-lap.speeds[i]**2;
        assert.ok(change <= 2*car.accel*ds+1e-8 && -change <= 2*car.brake*ds+1e-8);
        assert.ok(lap.speeds[i] > 0 && lap.speeds[i] <= car.topSpeed && lap.times[i+1] > lap.times[i]);
      }
    }
  });
}
