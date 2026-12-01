// Exact planar, point-mass flyby. Positions are in planet radii, velocities in km/s.
(function () {
  'use strict';

  const radiusKm = 4600;
  const mu = 200000; // km³/s²
  const exitRadiusR = 8;
  const degrees = 180 / Math.PI;
  const limits = { bMin: -5, bMax: 5, vMin: 4, vMax: 10, step: 0.1 };

  // Each receiver specifies only an inertial velocity window at infinity.
  const missions = [
    { id: '01', planetSpeed: 8.2, inboundDeg: 74, defaultB: 3.8, defaultV: 6.4,
      targetSpeed: 15.0, targetHeading: 16, speedTolerance: 0.45, headingTolerance: 3 },
    { id: '02', planetSpeed: 9.4, inboundDeg: 42, defaultB: 3.2, defaultV: 7.4,
      targetSpeed: 11.0, targetHeading: 37, speedTolerance: 0.35, headingTolerance: 2.5 },
    { id: '03', planetSpeed: 6.5, inboundDeg: -49, defaultB: -3.3, defaultV: 6.4,
      targetSpeed: 13.4, targetHeading: 1, speedTolerance: 0.22, headingTolerance: 1.5 },
  ];

  function angleDifference(actual, target) {
    return ((actual - target + 180) % 360 + 360) % 360 - 180;
  }

  // Invert e sinh(H) - H = M. For positive M the function is increasing and
  // convex, so Newton iterates from the entry-radius bound stay above the root.
  function anomalyAt(meanAnomaly, eccentricity, bound) {
    if (meanAnomaly === 0) return 0;
    const magnitude = Math.abs(meanAnomaly);
    let h = bound;
    for (let i = 0; i < 24; i++) {
      const correction = (eccentricity * Math.sinh(h) - h - magnitude)
        / (eccentricity * Math.cosh(h) - 1);
      h -= correction;
      if (Math.abs(correction) < 2e-14) break;
    }
    return Math.sign(meanAnomaly) * h;
  }

  function solve(mission, b, vInf, sampleCount = 181) {
    if (!Number.isFinite(b) || !Number.isFinite(vInf) || vInf <= 0) {
      throw new RangeError('Expected finite impact parameter and positive excess speed.');
    }
    if (!Number.isInteger(sampleCount) || sampleCount < 2) {
      throw new RangeError('A replay requires at least two samples.');
    }
    const a = mu / (vInf * vInf); // positive magnitude of the semimajor axis (km)
    const q = Math.abs(b) * radiusKm / a;
    const e = Math.hypot(1, q);
    const periapsisR = a / radiusKm * q * q / (1 + e);
    if (periapsisR >= exitRadiusR) throw new RangeError('Route misses the replay sphere.');

    const collision = periapsisR <= 1 + 1e-13;
    const direction = b < 0 ? 1 : -1;
    const inbound = mission.inboundDeg / degrees;
    const periAxis = inbound - direction * Math.atan(q);
    const cosAxis = Math.cos(periAxis);
    const sinAxis = Math.sin(periAxis);
    const hEntry = Math.acosh((1 + exitRadiusR * radiusKm / a) / e);
    const hEnd = collision ? -Math.acosh(Math.max(1, (1 + radiusKm / a) / e)) : hEntry;
    const initialMean = -e * Math.sinh(hEntry) + hEntry;
    const finalMean = e * Math.sinh(hEnd) - hEnd;
    const samples = [];
    for (let i = 0; i < sampleCount; i++) {
      const fraction = i / (sampleCount - 1);
      const mean = (1 - fraction) * initialMean + fraction * finalMean;
      const t = mean * a / vInf;
      const h = anomalyAt(mean, e, hEntry);
      const ch = Math.cosh(h);
      const sh = Math.sinh(h);
      const p = a / radiusKm * (e - ch);
      const s = direction * a / radiusKm * q * sh;
      const x = cosAxis * p - sinAxis * s;
      const y = sinAxis * p + cosAxis * s;
      const velocityScale = vInf / (e * ch - 1);
      const vp = -velocityScale * sh;
      const vs = velocityScale * direction * q * ch;
      const px = t * mission.planetSpeed / radiusKm;
      samples.push({
        t, x, y, px, py: 0, ix: x + px, iy: y,
        vx: cosAxis * vp - sinAxis * vs,
        vy: sinAxis * vp + cosAxis * vs,
      });
    }

    const inSpeed = Math.hypot(mission.planetSpeed + vInf * Math.cos(inbound), vInf * Math.sin(inbound));
    const route = { collision, samples, periapsisR, inSpeed, bendDeg: null, outSpeed: null,
      outHeading: null, deltaSpeed: null, speedError: null, headingError: null, hit: false };
    if (collision) return route;

    const bend = direction * 2 * Math.atan2(1, q);
    const vxOut = mission.planetSpeed + vInf * Math.cos(inbound + bend);
    const vyOut = vInf * Math.sin(inbound + bend);
    route.bendDeg = bend * degrees;
    route.outSpeed = Math.hypot(vxOut, vyOut);
    route.outHeading = angleDifference(Math.atan2(vyOut, vxOut) * degrees, 0);
    route.deltaSpeed = route.outSpeed - route.inSpeed;
    route.speedError = route.outSpeed - mission.targetSpeed;
    route.headingError = angleDifference(route.outHeading, mission.targetHeading);
    route.hit = Math.abs(route.speedError) <= mission.speedTolerance
      && Math.abs(route.headingError) <= mission.headingTolerance;
    return route;
  }

  const api = { radiusKm, mu, exitRadiusR, missions, limits, angleDifference, solve };
  if (typeof window !== 'undefined') window.Flyby = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
