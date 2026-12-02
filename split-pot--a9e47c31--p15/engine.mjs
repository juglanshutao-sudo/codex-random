// Split Pot, rules version 1. All irreversible choices enter through apply().
export const species = ['Mackerel', 'Crab', 'Scallop'];
export const names = ['You', 'Marlow'];
export const labels = ['A', 'B', 'C'];
export const ROUNDS = 6;
export const VERSION = 1;

function randomSource(seed) {
  let hash = 2166136261;
  for (const ch of seed) hash = Math.imul(hash ^ ch.charCodeAt(0), 16777619);
  return () => {
    hash += 0x6D2B79F5;
    let n = Math.imul(hash ^ (hash >>> 15), hash | 1);
    n ^= n + Math.imul(n ^ (n >>> 7), n | 61);
    return ((n ^ (n >>> 14)) >>> 0) / 4294967296;
  };
}
export function checkSeed(seed) {
  if (typeof seed !== 'string' || !/^[a-z0-9-]{1,32}$/i.test(seed)) throw Error('Use 1–32 letters, numbers or hyphens for the seed.');
  return seed;
}
export function manifest(seed) {
  const rng = randomSource('catch/' + checkSeed(seed));
  return Array.from({length: ROUNDS}, () => {
    const categories = [0, 1, 2, 0, 1, 2];
    for (let i = 5; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [categories[i], categories[j]] = [categories[j], categories[i]];
    }
    return categories.map(kind => ({kind, base: 1 + Math.floor(rng() * 4)}));
  });
}
export function value(catchList, group, goal = -1) {
  return group.reduce((total, id) => total + catchList[id].base + (catchList[id].kind === goal ? 2 : 0), 0);
}
export function validSplit(groups) {
  if (!Array.isArray(groups) || groups.length !== 3 || !groups.every(g => Array.isArray(g) && g.length)) return false;
  const flat = groups.flat();
  return flat.length === 6 && new Set(flat).size === 6 && flat.every(n => Number.isInteger(n) && n >= 0 && n < 6);
}
function partitions() {
  const partitions = [];
  function fill(id, groups) {
    if (id === 6) {
      if (groups.length === 3) partitions.push(groups.map(g => g.slice()));
      return;
    }
    for (const group of groups) {
      group.push(id);
      fill(id + 1, groups);
      group.pop();
    }
    if (groups.length < 3) fill(id + 1, [...groups, [id]]);
  }
  fill(0, []);
  return partitions;
}
export const splits = partitions();
function argmax(options, score) {
  return options.reduce((best, candidate) => score(candidate) > score(best) ? candidate : best);
}
function otherLots(lot) { return [0, 1, 2].filter(id => id !== lot); }

// The divider models three possible opposing contracts equally. It receives no
// opponent contract, future private draw or match seed.
export function planSplit(cargo, ownGoal, dividerFirst) {
  function margin(groups) {
    const own = groups.map(g => value(cargo, g, ownGoal));
    const opponents = species.map((_, kind) => groups.map(g => value(cargo, g, kind)));
    if (dividerFirst) {
      return Math.max(...own.map((points, i) => points - opponents.reduce((sum, opp) =>
        sum + Math.max(...otherLots(i).map(j => opp[j])), 0) / opponents.length));
    }
    return opponents.reduce((sum, opp) => {
      const first = argmax([0, 1, 2], i => opp[i]);
      return sum + Math.max(...otherLots(first).map(i => own[i])) - opp[first];
    }, 0) / opponents.length;
  }
  return argmax(splits, margin).map(g => g.slice());
}
export function pickLot(cargo, groups, ownGoal, available) {
  const expected = i => value(cargo, groups[i]) + (2 / 3) * groups[i].length;
  return argmax(available, i => {
    const own = value(cargo, groups[i], ownGoal);
    const remaining = available.filter(id => id !== i);
    return available.length === 3 ? own - Math.max(...remaining.map(expected)) : own;
  });
}
function preferDefer(state) {
  const {groups, round, deals} = state;
  const cargo = deals[round];
  const ownGoal = state.goals[1];
  const own = i => value(cargo, groups[i], ownGoal);
  const expected = i => value(cargo, groups[i]) + (2 / 3) * groups[i].length;
  const take = pickLot(cargo, groups, ownGoal, [0, 1, 2]);
  const now = own(take) - Math.max(...otherLots(take).map(expected));
  const opponentFirst = argmax([0, 1, 2], expected);
  const yieldNow = Math.max(...otherLots(opponentFirst).map(own)) - expected(opponentFirst);
  const next = deals[round + 1];
  const priority = planSplit(next, ownGoal, true);
  const ordinary = planSplit(next, ownGoal, false);
  const swing = layout => {
    const ownVals = layout.map(g => value(next, g, ownGoal));
    const opponentVals = layout.map(g => value(next, g) + g.length * 2 / 3);
    if (layout === priority) {
      return Math.max(...ownVals.map((v, i) => v - Math.max(...otherLots(i).map(j => opponentVals[j]))));
    }
    const first = argmax([0, 1, 2], i => opponentVals[i]);
    return Math.max(...otherLots(first).map(i => ownVals[i])) - opponentVals[first];
  };
  // Reserve the last seal while there are still later opportunities.
  const reserve = state.seals[1] === 1 && round < ROUNDS - 3 ? 3 : 0;
  return yieldNow + swing(priority) - swing(ordinary) - reserve > now;
}
export function canDefer(s) {
  return s.phase === 'pick' && s.taken.length === 0 && s.priority === null && s.deferred === null
    && s.seals[s.actor] > 0 && s.round < ROUNDS - 1;
}
function startRound(s) {
  s.divider = s.round % 2 === 0 ? 1 : 0;
  s.deferred = null;
  s.taken = [];
  s.groups = [];
  s.actor = s.divider;
  s.phase = 'split';
}
function sealSplit(s, groups) {
  if (!validSplit(groups)) throw Error('Each catch must appear once, with at least one catch in each crate.');
  s.groups = groups.map(g => g.slice());
  s.phase = 'pick';
  s.actor = s.priority ?? (1 - s.divider);
}
function defer(s) {
  if (!canDefer(s)) throw Error('Deferring is unavailable for this pick.');
  s.seals[s.actor]--;
  s.deferred = s.actor;
  s.actor = 1 - s.actor;
}
function take(s, lot) {
  if (!Number.isInteger(lot) || lot < 0 || lot > 2 || s.taken.some(t => t.lot === lot)) throw Error('Select an available crate.');
  s.taken.push({player:s.actor, lot});
  if (s.taken.length === 1) {
    s.actor = 1 - s.actor;
    return;
  }
  const cargo = s.deals[s.round];
  const payouts = [0, 1].map(p => {
    const group = s.groups[s.taken.find(t => t.player === p).lot];
    return {base:value(cargo, group), total:value(cargo, group, s.goals[p])};
  });
  s.history.push({round:s.round, divider:s.divider, priority:s.priority, deferred:s.deferred,
    groups:s.groups.map(g => g.slice()), taken:s.taken.map(t => ({...t})), payouts, seals:[...s.seals]});
  s.phase = s.round === ROUNDS - 1 ? 'end' : 'settled';
}
function automate(s) {
  while (s.actor === 1 && (s.phase === 'split' || s.phase === 'pick')) {
    if (s.phase === 'split') {
      sealSplit(s, planSplit(s.deals[s.round], s.goals[1], s.priority === 1));
    } else if (canDefer(s) && preferDefer(s)) {
      defer(s);
    } else {
      const ids = [0, 1, 2].filter(i => !s.taken.some(t => t.lot === i));
      take(s, pickLot(s.deals[s.round], s.groups, s.goals[1], ids));
    }
  }
}
export function newGame(seed) {
  const goalRng = randomSource('contracts/' + checkSeed(seed));
  const s = {seed, deals:manifest(seed), goals:[0, 1].map(() => Math.floor(goalRng() * 3)),
    seals:[2, 2], priority:null, round:0, history:[], actions:[]};
  startRound(s);
  automate(s);
  return s;
}
export function apply(s, a) {
  if (!a || typeof a !== 'object') throw Error('Invalid move.');
  let recorded;
  if (a.type === 'split' && s.phase === 'split') {
    sealSplit(s, a.groups);
    recorded = {type:'split', groups:s.groups.map(g => g.slice())};
  } else if (a.type === 'take' && s.phase === 'pick') {
    take(s, a.lot);
    recorded = {type:'take', lot:a.lot};
  } else if (a.type === 'defer' && canDefer(s)) {
    defer(s);
    recorded = {type:'defer'};
  } else if (a.type === 'next' && s.phase === 'settled') {
    s.priority = s.deferred;
    s.round++;
    startRound(s);
    recorded = {type:'next'};
  } else throw Error('That action is unavailable at this stage.');
  s.actions.push(recorded);
  automate(s);
  return s;
}
export function archive(s) { return {version:VERSION, seed:s.seed, actions:s.actions}; }
export function restore(data) {
  if (!data || data.version !== VERSION || !Array.isArray(data.actions) || data.actions.length > ROUNDS * 5) throw Error('Invalid Split Pot replay.');
  const s = newGame(data.seed);
  for (const a of data.actions) apply(s, a);
  return s;
}
export function totals(s, player, type = 'total') {
  return s.history.reduce((n, r) => n + r.payouts[player][type], 0);
}
