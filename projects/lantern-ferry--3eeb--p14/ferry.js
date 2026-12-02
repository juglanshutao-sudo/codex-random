/* Portable state machine for a ferry on a tidal channel.
 * Traveller lamps burn on a fixed timetable. A safe bank needs enough light
 * for its passengers; the ferryman's lamp illuminates the bank where he lands.
 * A crossing takes one bell. Conditions at departure and arrival are discrete.
 */
(function (root) {
  function light(level, state, bank) {
    let available = bank === state.boat ? level.boatLamp : 0;
    let needed = 0;
    for (let i = 0; i < level.people.length; ++i) {
      if (((state.across >> i) & 1) !== bank) continue;
      const p = level.people[i];
      needed += p.need;
      if (state.bell < p.until) available += p.light;
    }
    return {available, needed};
  }

  function inspect(level, state, load) {
    const all = (1 << level.people.length) - 1;
    if (!Number.isInteger(load) || load < 0 || load > all ||
        state.bell >= level.deadline || state.across === all) return {error:'这班航程已经结束。'};
    let dest = state.boat, across = state.across;
    if (load) {
      const onBank = state.boat ? state.across : all ^ state.across;
      if ((onBank & load) !== load) return {error:'只能接载船所在岸的旅客。'};
      let weight = 0;
      level.people.forEach((p, i) => { if (load & (1 << i)) weight += p.weight; });
      const limit = level.tides[state.bell % level.tides.length];
      if (weight > limit) return {error:'所选共重 '+weight+'，超过本响载重 '+limit+'。'};
      dest = 1 - dest;
      across ^= load;
    }
    const next = {across, boat: dest, bell: state.bell + 1};
    for (let bank = 0; bank < 2; ++bank) {
      const {available, needed} = light(level, next, bank);
      if (available < needed) return {error:(bank ? '东岸' : '西岸')+'到岸时仅有 '+available+' 光，需要 '+needed+' 光。',next};
    }
    return {next};
  }

  function step(level, state, load) {
    const result = inspect(level, state, load);
    return result.error ? null : result.next;
  }

  function replay(level, moves) {
    if (!Array.isArray(moves) || moves.length > level.deadline) return null;
    const states = [{across:0,boat:0,bell:0}];
    for (const load of moves) {
      const next = step(level, states[states.length-1], load);
      if (!next) return null;
      states.push(next);
    }
    return states;
  }

  function solve(level, start = {across: 0, boat: 0, bell: 0}) {
    const all = (1 << level.people.length) - 1;
    const queue = [{state: start, prev: -1, load: 0}];
    const seen = new Set([start.bell + '/' + start.boat + '/' + start.across]);
    for (let k = 0; k < queue.length; ++k) {
      const {state} = queue[k];
      if (state.across === all) {
        const path = [];
        for (let i = k; queue[i].prev >= 0; i = queue[i].prev) path.push(queue[i].load);
        return path.reverse();
      }
      for (let load = 0; load <= all; ++load) {
        const next = step(level, state, load);
        if (!next) continue;
        const key = next.bell + '/' + next.boat + '/' + next.across;
        if (seen.has(key)) continue;
        seen.add(key);
        queue.push({state: next, prev: k, load});
      }
    }
    return null;
  }
  const api = {light, inspect, step, solve, replay};
  if (typeof module !== 'undefined') module.exports = api;
  else root.Ferry = api;
})(globalThis);
