import {BEAT, clamp, position, segment} from './engine.mjs';

export function addPoint(points, t, value, disc = false) {
  t = clamp(t, 0, 8);
  const last = points.at(-1);
  if (t < last[0]) return;
  if (t === last[0]) {
    last[1] = value;
    return;
  }
  if (last[1] === value) return;
  // Protect a rest before the first movement following an idle gap.
  if (disc && (t - last[0]) * BEAT > .065) points.push([t - .012 / BEAT, last[1]]);
  points.push([t, value]);
}

export function setMidpoint(points, beat, value) {
  const anchors = new Map(points);
  for (const t of [beat, beat + 1]) anchors.set(t, position(points, t));
  anchors.set(beat + .5, value);
  return [...anchors].sort((a,b) => a[0] - b[0]);
}

export function flipGate(points, beat) {
  const anchors = new Map(points);
  anchors.set(beat, points[segment(points, beat)][1]);
  if (beat + 1 < 8) anchors.set(beat + 1, points[segment(points, beat + 1)][1]);
  const sorted = [...anchors].sort((a,b) => a[0] - b[0])
    .map(([t,v]) => [t, t >= beat && t < beat + 1 ? 1-v : v]);
  return sorted.filter((p,i) => !i || p[1] !== sorted[i-1][1]);
}
