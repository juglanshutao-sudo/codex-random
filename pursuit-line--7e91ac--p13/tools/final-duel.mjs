import { start, step, encode, replay, riders, clock } from '../engine.mjs';
let team = start('final');
while (team.lap < 15)
  team = step(team, { pace: 'tempo', rotate: team.lap > 0 && team.lap % 4 === 0 });
for (const [choice, action] of [
  ['轮换', { pace: 'tempo', rotate: true }],
  ['退赛', { pace: 'tempo', rotate: false, release: true }],
]) {
  const finish = step(team, action);
  const verified = replay(encode(finish));
  console.log(
    JSON.stringify({
      choice,
      lap: verified.lap,
      third: clock(verified.third),
      rival: clock(verified.rival),
      gap_ms: verified.gap,
      ending: verified.ending,
      finishers: verified.order.map((i) => riders[i].name),
      drops: verified.drops,
      version: encode(finish).version,
    }),
  );
}
