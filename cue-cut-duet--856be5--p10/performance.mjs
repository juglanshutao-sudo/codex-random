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

// Rebuild one interval from a snapshot; the destination may overlap the source.
export function phraseEdit(score, {start, length, source = start, track, reverse}) {
  if (![start, length, source].every(Number.isInteger) || length < 1 ||
      Math.min(start, source) < 0 || Math.max(start, source) + length > 8 ||
      !['disc', 'gate', 'both'].includes(track)) throw Error('选区超出八拍动作谱');
  const end = start + length, sourceEnd = source + length;
  const atSource = time => reverse ? sourceEnd - (time - start) : source + (time - start);
  const atDest = time => reverse ? start + (sourceEnd - time) : start + (time - source);
  const next = {...score};

  if (track !== 'gate') {
    // Keep the neighbouring phrase's needle position; a 12 ms splice lies
    // entirely inside the selection at any edge meeting an untouched phrase.
    const join = .012 / BEAT;
    const left = start === 0 ? start : start + join;
    const right = end === 8 ? end : end - join;
    const points = score.disc.filter(([t]) => t < start || t > end);
    if (left > start) points.push([start, position(score.disc, start)]);
    points.push([left, position(score.disc, atSource(left))]);
    for (const [time, value] of score.disc) {
      const t = atDest(time);
      if (t > left && t < right) points.push([t, value]);
    }
    points.push([right, position(score.disc, atSource(right))]);
    if (right < end) points.push([end, position(score.disc, end)]);
    next.disc = points.sort((a,b) => a[0] - b[0]);
  }
  if (track !== 'disc') {
    const gates = score.gate;
    const points = gates.filter(([time]) => time < start || time > end);
    const first = atSource(start);
    let i = segment(gates, first);
    if (reverse && gates[i][0] === first && i > 0) i--;
    points.push([start, gates[i][1]]);
    gates.forEach(([time, value], index) => {
      if (time > source && time < sourceEnd) {
        points.push([atDest(time), reverse ? gates[index-1][1] : value]);
      }
    });
    points.push([end, gates[segment(gates, end)][1]]);
    points.sort((a,b) => a[0] - b[0]);
    next.gate = points.filter((p,i) => !i || p[1] !== points[i-1][1]);
  }
  return next;
}

export function gateDifferences(before, after) {
  const cuts = [...new Set([...Array.from({length:9},(_,i)=>i),
    ...before.map(p=>p[0]), ...after.map(p=>p[0])])].sort((a,b)=>a-b);
  const changes = [];
  for (let i=0; i<cuts.length-1; i++) {
    const start = cuts[i], end = cuts[i+1];
    const old = before[segment(before,start)][1], value = after[segment(after,start)][1];
    if (old === value) continue;
    const last = changes.at(-1), beat = Math.floor(start);
    if (last && last.beat === beat && last.end === start && last.value === value) last.end = end;
    else changes.push({beat,start,end,value});
  }
  return changes;
}
