import { start, step, encode, riders, clock } from '../engine.mjs';
export function ride(policy, course = 'club') {
  let s = start(course);
  while (!s.ending) s = step(s, policy(s));
  return s;
}
export const clubRide = (s) => ({
  pace: s.lap === 8 ? 'float' : 'tempo',
  rotate: s.lap > 0 && s.lap % 2 === 0,
});
if (process.argv[1]?.endsWith('/rides.mjs')) {
  const policies = {
    paced: clubRide,
    never: (s) => ({ pace: 'tempo', rotate: false }),
    attack: (s) => ({ pace: 'drive', rotate: false }),
    cautious: (s) => ({ pace: 'float', rotate: false }),
  };
  for (const [key, fn] of Object.entries(policies)) {
    const s = ride(fn);
    console.log(key, s.ending, s.lap, clock(s.third), s.gap, JSON.stringify(s.drops));
  }
  const s = ride(clubRide);
  if (process.argv[2]) {
    const { writeFileSync } = await import('node:fs');
    writeFileSync(process.argv[2], JSON.stringify(encode(s), null, 2) + '\n');
    writeFileSync(
      process.argv[2] + '.csv',
      [
        'lap,leader,pace,rotate,third_ms,rival_ms,gap_ms,dropped',
        ...s.splits.map((r) =>
          [
            r.lap,
            riders[r.leader].name,
            r.pace,
            r.rotate,
            r.third,
            r.rival,
            r.gap,
            r.dropped.map((d) => riders[d.id].name).join('/'),
          ].join(','),
        ),
      ].join('\n') + '\n',
    );
  }
}
