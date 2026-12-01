/* Late Apex · map coordinates increase east and south. Distances are converted to SI for the solver. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ApexEngine = api;
})(globalThis, function () {
  'use strict';

  const SAMPLE_COUNT = 600;
  const car = Object.freeze({ lateral: 11.4, accel: 4.8, brake: 8.8, topSpeed: 67 });
  const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  const mod = (x, n) => (x % n + n) % n;

  // Each closed control polygon defines a periodic C² uniform cubic B-spline.
  // Gate definitions identify the control knots used as editable cross sections.
  const designs = [
    {
      id: 'salt-quay', name: '盐湾码头', en: 'Salt Quay', halfWidth: 25, metersPerUnit: 0.61,
      controls: [
        [435,485],[620,490],[824,496],[878,460],[908,370],[894,285],[844,246],[785,238],
        [749,207],[760,176],[795,149],[817,121],[800,87],[738,78],[675,111],[615,184],
        [562,230],[521,230],[476,192],[390,124],[325,111],[274,127],[195,188],[135,249],
        [111,302],[122,348],[169,371],[254,367],[318,374],[330,407],[323,445],[350,481]
      ],
      landmarks: [[4,'东堤'],[8,'船坞入口'],[12,'防波堤'],[17,'潮沟'],[24,'西码头'],[28,'仓库弯']]
    },
    {
      id: 'switchback', name: '松岭折返', en: 'Pine Switchback', halfWidth: 24, metersPerUnit: 0.61,
      controls: [
        [359,475],[490,440],[570,435],[655,467],[778,509],[842,499],[884,457],[879,413],
        [825,377],[726,347],[624,314],[606,277],[639,244],[743,244],[823,231],[850,192],
        [836,145],[768,106],[603,84],[465,90],[416,121],[420,177],[461,244],[452,280],
        [409,298],[358,269],[294,200],[231,175],[166,185],[120,240],[110,319],[137,406],
        [183,469],[251,497]
      ],
      landmarks: [[4,'南坡'],[7,'崖肩'],[11,'松针发卡'],[15,'观景台'],[20,'北岭'],[24,'山腰折返']]
    },
    {
      id: 'foundry', name: '铸造环线', en: 'Foundry Loop', halfWidth: 24, metersPerUnit: 0.61,
      controls: [
        [366,479],[541,484],[704,485],[797,470],[834,424],[830,358],[852,313],[901,274],
        [909,218],[891,157],[853,125],[789,117],[712,125],[677,164],[668,228],[641,268],
        [591,279],[549,248],[534,180],[508,131],[452,110],[372,107],[265,110],[173,120],
        [135,154],[126,211],[157,244],[234,263],[303,282],[324,320],[302,359],[229,380],
        [168,407],[163,451],[209,480],[280,480]
      ],
      landmarks: [[4,'南门'],[8,'吊车台'],[13,'熔炉入口'],[16,'炉心'],[25,'模具间'],[29,'浇铸弯']]
    }
  ];

  function spline(controls, t) {
    const i = Math.floor(t), f = t - i, g = 1 - f, n = controls.length;
    const basis = [g*g*g/6, (3*f*f*f-6*f*f+4)/6, (-3*f*f*f+3*f*f+3*f+1)/6, f*f*f/6];
    const deriv = [-g*g/2, (3*f*f-4*f)/2, (-3*f*f+2*f+1)/2, f*f/2];
    let x = 0, y = 0, dx = 0, dy = 0;
    for (let j = 0; j < 4; j++) {
      const p = controls[mod(i+j-1, n)];
      x += basis[j]*p[0]; y += basis[j]*p[1];
      dx += deriv[j]*p[0]; dy += deriv[j]*p[1];
    }
    const h = Math.hypot(dx, dy);
    return { x, y, nx: -dy/h, ny: dx/h };
  }

  function makeTrack({ id, name, en, halfWidth, metersPerUnit, controls, landmarks }) {
    // Invert the arc-length table, then evaluate the spline itself for smooth curvature.
    const subdivision = 32, steps = controls.length * subdivision;
    const lengths = [0];
    let prev = spline(controls, 0);
    for (let k = 1; k <= steps; k++) {
      const point = spline(controls, k/subdivision);
      lengths.push(lengths[k-1] + Math.hypot(point.x-prev.x, point.y-prev.y));
      prev = point;
    }
    const perimeter = lengths[steps], points = [];
    let upper = 1;
    for (let i = 0; i < SAMPLE_COUNT; i++) {
      const distance = i * perimeter / SAMPLE_COUNT;
      while (lengths[upper] < distance) upper++;
      const frac = (distance-lengths[upper-1]) / (lengths[upper]-lengths[upper-1]);
      points.push(spline(controls, (upper-1+frac)/subdivision));
    }
    const gates = landmarks.map(([knot, label]) => ({
      name: label, index: Math.round(SAMPLE_COUNT*lengths[knot*subdivision]/perimeter) % SAMPLE_COUNT
    }));
    return { id, name, en, halfWidth, metersPerUnit, points, gates };
  }

  // Reserve clearance for half the car's body either side of the racing line.
  function maxOffset(track) { return track.halfWidth - 5; }

  function gatePoint(track, gate, offset) {
    const p = track.points[track.gates[gate].index];
    const w = clamp(Number.isFinite(offset) ? offset : 0, -1, 1) * maxOffset(track);
    return { x: p.x+p.nx*w, y: p.y+p.ny*w };
  }

  function racingLine(track, offsets) {
    const { points, gates } = track, n = points.length;
    const values = gates.map((_,i) => clamp(Number.isFinite(offsets?.[i]) ? offsets[i] : 0, -1, 1));
    const line = new Array(n);
    for (let g = 0; g < gates.length; g++) {
      const next = (g+1)%gates.length, start = gates[g].index;
      const span = mod(gates[next].index - start, n);
      for (let step = 0; step < span; step++) {
        const i = (start+step)%n, p = points[i], u = step/span;
        // Quintic interpolation has zero first and second derivatives at both gates.
        const blend = u*u*u*(10 + u*(6*u-15));
        const w = (values[g]+(values[next]-values[g])*blend) * maxOffset(track);
        line[i] = { x: p.x+w*p.nx, y: p.y+w*p.ny };
      }
    }
    return line;
  }

  function measureLine(points, metersPerUnit = 1) {
    const n = points.length, squared = new Float64Array(n), ds = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const p = points[(i+n-1)%n], q = points[i], r = points[(i+1)%n];
      const ax = q.x-p.x, ay = q.y-p.y, bx = r.x-q.x, by = r.y-q.y;
      const nextLength = Math.hypot(bx, by);
      ds[i] = nextLength * metersPerUnit;
      // Circumcircle (Menger) curvature is exact on an arc of a circle.
      const denom = Math.hypot(ax,ay) * nextLength * Math.hypot(r.x-p.x,r.y-p.y) * metersPerUnit;
      const curvature = 2*Math.abs(ax*by-ay*bx) / Math.max(denom, 1e-12);
      squared[i] = Math.min(car.topSpeed**2, car.lateral/Math.max(curvature,1e-12));
    }
    // The second sweep carries limits through the start/finish seam of a flying lap.
    for (let j = 0; j < 2*n; j++) {
      const i = j%n, next = (i+1)%n;
      squared[next] = Math.min(squared[next], squared[i]+2*car.accel*ds[i]);
    }
    for (let j = 2*n-1; j >= 0; j--) {
      const i = j%n, next = (i+1)%n;
      squared[i] = Math.min(squared[i], squared[next]+2*car.brake*ds[i]);
    }
    const speeds = Float64Array.from(squared, Math.sqrt), times = new Float64Array(n+1);
    let distance = 0, maxSpeed = 0;
    for (let i = 0; i < n; i++) {
      times[i+1] = times[i] + 2*ds[i] / (speeds[i]+speeds[(i+1)%n]);
      maxSpeed = Math.max(maxSpeed, speeds[i]);
      distance += ds[i];
    }
    return { points, speeds, times, distance, maxSpeed, lapTime: times[n] };
  }

  function solve(track, offsets = []) { return measureLine(racingLine(track, offsets), track.metersPerUnit); }

  function atTime(run, seconds) {
    const n = run.points.length, t = clamp(seconds, 0, run.lapTime);
    let low = 0, high = n;
    while (low+1 < high) {
      const mid = (low+high) >>> 1;
      if (run.times[mid] <= t) low = mid;
      else high = mid;
    }
    const next = (low+1)%n, duration = run.times[low+1]-run.times[low];
    const frac = (t-run.times[low])/duration;
    const fromSpeed = run.speeds[low], toSpeed = run.speeds[next];
    const speed = fromSpeed+(toSpeed-fromSpeed)*frac;
    // Speed is linear in time on a sample edge; integrate it for distance along the edge.
    const u = frac*(fromSpeed+speed)/(fromSpeed+toSpeed);
    const a = run.points[low], b = run.points[next];
    return { x:a.x+(b.x-a.x)*u, y:a.y+(b.y-a.y)*u, angle:Math.atan2(b.y-a.y,b.x-a.x), speed, index:low };
  }

  return { tracks: designs.map(makeTrack), car, maxOffset, gatePoint, solve, measureLine, atTime };
});
