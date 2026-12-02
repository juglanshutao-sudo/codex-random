/** Fixed-point clocks in milliseconds. All costs are game units. */
export const riders = [
  { name: 'Mori', stock: 108, form: 0 },
  { name: 'Cruz', stock: 98, form: -170 },
  { name: 'Lin', stock: 102, form: 60 },
  { name: 'Vale', stock: 94, form: -100 },
];
export const paces = {
  float: { name: '保守', time: 17000, load: 8 },
  tempo: { name: '巡航', time: 15120, load: 13 },
  drive: { name: '强攻', time: 13720, load: 22 },
};
export const laps = 16;
export const draft = [100, 57, 50, 47];
export const rivals = { club: '俱乐部队', final: '决赛队' };
export function start(course = 'club') {
  if (typeof course !== 'string' || !Object.hasOwn(rivals, course)) throw Error('unknown rival');
  return {
    course,
    lap: 0,
    order: [0, 1, 2, 3],
    energy: riders.map((r) => r.stock),
    head: 0,
    third: 0,
    rival: 0,
    gap: 0,
    actions: [],
    splits: [],
    drops: [],
    ending: null,
  };
}
export function rivalLap(course, lap) {
  // Late negative split. Each value describes the opponent’s third-wheel checkpoint.
  return (
    (course === 'club' ? 15580 : 15230) +
    (lap === 1 ? 5300 : 0) +
    (lap <= 4 ? 220 : lap >= 13 ? -420 : 0)
  );
}
export function step(prev, action) {
  if (prev.ending) throw Error('race finished');
  if (
    !action ||
    typeof action.pace !== 'string' ||
    !Object.hasOwn(paces, action.pace) ||
    typeof action.rotate !== 'boolean'
  )
    throw Error('invalid lap command');
  if (!prev.lap && action.rotate) throw Error('launch order fixed');
  if (Object.hasOwn(action, 'release') && typeof action.release !== 'boolean')
    throw Error('invalid release');
  if (action.release && (!prev.lap || prev.order.length !== 4 || action.rotate))
    throw Error('cannot release leader');
  const lap = prev.lap + 1,
    pace = paces[action.pace],
    order = [...prev.order],
    energy = [...prev.energy];
  const dropped = [];
  if (action.release) dropped.push({ id: order.shift(), lap, reason: 'tactical' });
  if (action.rotate) order.push(order.shift());
  const leader = order[0];
  const fatigue = Math.max(0, 22 - energy[leader]) * 56;
  const head =
    prev.head +
    pace.time +
    riders[leader].form +
    fatigue +
    (lap === 1 ? 5300 : 0) +
    (action.rotate ? 230 : 0);
  const finishers = [];
  let offset = 0;
  for (const [position, id] of order.entries()) {
    const cost =
      Math.ceil((pace.load * draft[position]) / 100) -
      3 +
      (action.rotate && position === order.length - 1 ? 1 : 0);
    const reserve = energy[id] - cost;
    energy[id] = Math.max(0, reserve);
    if (reserve < 0) {
      dropped.push({ id, lap });
      continue;
    }
    if (position > 0) offset += 120 + Math.max(0, 20 - reserve) * 24;
    finishers.push({ id, time: head + offset });
  }
  const third = finishers[2]?.time ?? null,
    rival = prev.rival + rivalLap(prev.course, lap);
  const gap = third === null ? null : third - rival;
  const ending =
    third === null ? 'dnf' : lap < laps ? null : gap < 0 ? 'win' : gap > 0 ? 'loss' : 'tie';
  const command = { pace: action.pace, rotate: action.rotate };
  if (action.release) command.release = true;
  const split = { lap, leader, ...command, finishers, dropped, third, rival, gap };
  return {
    course: prev.course,
    lap,
    order: finishers.map((f) => f.id),
    energy,
    head,
    third,
    rival,
    gap,
    ending,
    drops: [...prev.drops, ...dropped],
    actions: [...prev.actions, command],
    splits: [...prev.splits, split],
  };
}
export function encode(state) {
  return {
    version: state.actions.some((a) => a.release) ? 2 : 1,
    course: state.course,
    actions: state.actions.map((a) => ({ ...a })),
  };
}
export function replay(record, through) {
  if (
    ![1, 2].includes(record?.version) ||
    typeof record.course !== 'string' ||
    !Array.isArray(record.actions) ||
    record.actions.length > laps
  )
    throw Error('invalid replay');
  const count = through ?? record.actions.length;
  if (!Number.isInteger(count) || count < 0 || count > record.actions.length)
    throw Error('invalid replay lap');
  let state = start(record.course),
    checkpoint = state;
  for (const action of record.actions) {
    if (record.version === 1 && action && Object.hasOwn(action, 'release'))
      throw Error('release needs replay v2');
    state = step(state, action);
    if (state.lap === count) checkpoint = state;
  }
  return checkpoint;
}
export function clock(ms) {
  if (ms === null) return '—';
  return Math.floor(ms / 60000) + ':' + ((ms % 60000) / 1000).toFixed(3).padStart(6, '0');
}
