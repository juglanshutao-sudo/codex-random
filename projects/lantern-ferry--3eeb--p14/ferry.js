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

  function step(level, state, load) {
    const all = (1 << level.people.length) - 1;
    if (!Number.isInteger(load) || load < 0 || load > all ||
        state.bell >= level.deadline || state.across === all) return null;
    let dest = state.boat, across = state.across;
    if (load) {
      const onBank = state.boat ? state.across : all ^ state.across;
      if ((onBank & load) !== load) return null;
      let weight = 0;
      level.people.forEach((p, i) => { if (load & (1 << i)) weight += p.weight; });
      if (weight > level.tides[state.bell % level.tides.length]) return null;
      dest = 1 - dest;
      across ^= load;
    }
    const next = {across, boat: dest, bell: state.bell + 1};
    for (let bank = 0; bank < 2; ++bank) {
      const {available, needed} = light(level, next, bank);
      if (available < needed) return null;
    }
    return next;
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
  const api = {light, step, solve};
  if (typeof module !== 'undefined') module.exports = api;
  else root.Ferry = api;
})(globalThis);
