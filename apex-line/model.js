(function (root, factory) {
  const model = factory();
  if (typeof module === 'object' && module.exports) module.exports = model;
  else root.ApexModel = model;
})(globalThis, function () {
  'use strict';

  // Energy in kJ, power in kW, mass in kg. Independent longitudinal and
  // lateral grip limits; level road, no aero, battery heat or fuel model.
  const vehicle = Object.freeze({
    lateral: 14, acceleration: 2.45, braking: 9.5, topSpeed: 70,
    mass: 850, startSpeed: 34, motorAcceleration: 3.8,
    motorPower: Object.freeze([0, 70, 155]), driveEfficiency: 0.9,
    regenPower: 48, regenEfficiency: 0.65
  });
  const capacity = 1200, startCharge = 700, reserve = 400;
  const halfWidth = 14;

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
  // The first sector starts on the main straight. Interior cuts fall between
  // neighbouring named corners, so each sector contains its map marker.
  const starts = gates.map((g, i) => i === 0 ? 0 : Math.round((g.index+gates[i-1].index)/2));
  const zones = gates.map((g, i) => ({
    name: g.name, index: starts[i], end: starts[i+1] ?? n, gateIndex: g.index
  }));
  const zoneAt = new Uint8Array(n);
  zones.forEach((z, k) => zoneAt.fill(k, z.index, z.end));
  const baseLevels = Object.freeze([0,1,0,1,0,0,0,1]);
  const initial = Object.freeze([0,1,0,2,0,0,0,1]);
  const distances = center.map(p => p.station).concat(trackLength);
  const edges = center.map((_, i) => distances[i+1]-distances[i]);
  const baseWork = edges.map(ds => vehicle.mass*vehicle.acceleration*ds/1000);
  // The backward envelope reserves enough road to brake into each downstream
  // corner and to cross the line at the common specified terminal speed.
  const envelope = new Float64Array(n+1);
  envelope[n] = vehicle.startSpeed ** 2;
  for (let i = n-1; i >= 0; i--) {
    const previous = (i+n-1)%n, next = (i+1)%n;
    const p = center[i], a = center[previous], b = center[next];
    const cross = (p.x-a.x)*(b.y-p.y) - (p.y-a.y)*(b.x-p.x);
    const curvature = 2*Math.abs(cross)/(edges[previous]*edges[i]*distance(a,b));
    envelope[i] = Math.min(vehicle.topSpeed**2, vehicle.lateral/curvature,
      envelope[i+1] + 2*vehicle.braking*edges[i]);
  }

  const newState = () => ({speed: vehicle.startSpeed, energy: startCharge, time: 0});
  function sector(entry, k, level, trace) {
    const zone = zones[k], power = vehicle.motorPower[level];
    let {speed, energy, time} = entry;
    let used = 0, recovered = 0;
    for (let i = zone.index; i < zone.end; i++) {
      const ds = edges[i], squared = speed*speed;
      // Conservative power integration: even at maximum torque the edge
      // cannot be traversed sooner than this. Actual electric draw is then
      // limited to wheel work that combustion propulsion cannot supply.
      const maxSpeed = Math.sqrt(squared+2*(vehicle.acceleration+vehicle.motorAcceleration)*ds);
      const motorWork = Math.min(power*2*ds/(speed+maxSpeed), vehicle.mass*vehicle.motorAcceleration*ds/1000,
        energy*vehicle.driveEfficiency);
      const nextSquared = Math.min(envelope[i+1], squared+2000*(baseWork[i]+motorWork)/vehicle.mass);
      const nextSpeed = Math.sqrt(nextSquared), dt = 2*ds/(speed+nextSpeed);
      const deltaK = vehicle.mass*(nextSquared-squared)/2000;
      const spent = Math.min(energy, motorWork/vehicle.driveEfficiency, Math.max(0, deltaK-baseWork[i])/vehicle.driveEfficiency);
      const harvest = Math.min(Math.max(0,-deltaK)*vehicle.regenEfficiency, vehicle.regenPower*dt, capacity-energy);
      energy += harvest-spent;
      used += spent;
      recovered += harvest;
      if (trace) {
        trace.speeds[i] = speed;
        trace.times[i+1] = time+dt;
        trace.charge[i+1] = energy;
      }
      time += dt;
      speed = nextSpeed;
    }
    if (trace) trace.zones[k] = {used, recovered, time: time-entry.time};
    return {speed, energy, time};
  }
  function solve(input = initial) {
    const levels = zones.map((_, i) => [0,1,2].includes(input?.[i]) ? input[i] : 0);
    const result = {points: center, distances, length: trackLength, levels, zones: [], zoneAt,
      speeds: new Float64Array(n), times: new Float64Array(n+1), charge: new Float64Array(n+1)};
    let state = newState();
    result.charge[0] = state.energy;
    for (let k = 0; k < zones.length; k++) state = sector(state, k, levels[k], result);
    return Object.assign(result, {
      lap: state.time, finishSpeed: state.speed, finishCharge: state.energy,
      valid: state.energy >= reserve,
      used: result.zones.reduce((sum, z) => sum+z.used, 0),
      recovered: result.zones.reduce((sum, z) => sum+z.recovered, 0)
    });
  }
  function atTime(run, time) {
    let t = time % run.lap;
    if (t < 0) t += run.lap;
    let i = 0, hi = n;
    while (i+1 < hi) {
      const mid = Math.floor((i+hi)/2);
      if (run.times[mid] <= t) i = mid;
      else hi = mid;
    }
    const j = (i+1)%n, p = center[i], q = center[j];
    const elapsed = t-run.times[i], duration = run.times[i+1]-run.times[i];
    const speed = run.speeds[i]+(run.speeds[j]-run.speeds[i])*elapsed/duration;
    const fraction = (run.speeds[i]+speed)*elapsed/(2*edges[i]);
    return {index:i, fraction, speed, x:p.x+fraction*(q.x-p.x), y:p.y+fraction*(q.y-p.y)};
  }

  // Prefixes of identical sector settings have identical entry states. Share
  // their integration while still checking every complete strategy.
  function search() {
    const levels = [], summary = {lap:Infinity, examined:0, feasible:0, levels:null};
    function* visit(k, entry) {
      for (let level = 0; level <= 2; level++) {
        levels[k] = level;
        const exit = sector(entry, k, level);
        if (k+1 < zones.length) yield* visit(k+1, exit);
        else {
          summary.examined++;
          if (exit.energy >= reserve) {
            summary.feasible++;
            if (exit.time < summary.lap) {
              summary.lap = exit.time;
              summary.levels = levels.slice();
            }
          }
          yield;
        }
      }
    }
    return {iterator:visit(0,newState()), summary};
  }
  function searchResult(summary) {
    return Object.assign(solve(summary.levels), {examined:summary.examined, feasible:summary.feasible});
  }
  function best() {
    const {iterator, summary} = search();
    while (!iterator.next().done) { /* exhaust every policy */ }
    return searchResult(summary);
  }
  async function bestAsync() {
    const {iterator, summary} = search();
    let started = Date.now();
    for (const ignored of iterator) {
      if (Date.now()-started >= 16) {
        await new Promise(resolve => setTimeout(resolve,0));
        started = Date.now();
      }
    }
    return searchResult(summary);
  }
  return {center, gates, zones, zoneAt, halfWidth, trackLength, vehicle, capacity, startCharge, reserve,
    initial, baseLevels, solve, atTime, best, bestAsync};
});
