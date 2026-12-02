// Postgame only. Payoffs are human points minus Marlow points from this round on.
// At a round boundary the relevant history is fully summarized by remaining
// seals and priority. The contract pair and the fixed manifest belong to the solve.
import {ROUNDS, splits, value, labels} from './engine.mjs';

const lots = [0, 1, 2];
const choices = (player, numbers) => player === 0 ? Math.max(...numbers) : Math.min(...numbers);
const formatLot = i => 'Claim ' + labels[i];
function price(cargo, goals, groups) {
  return goals.map(goal => groups.map(g => value(cargo, g, goal)));
}
function margin(prices, first, firstLot, secondLot) {
  return first === 0 ? prices[0][firstLot] - prices[1][secondLot] : prices[0][secondLot] - prices[1][firstLot];
}
function pickValues(prices, first, future) {
  return lots.map(i => future + choices(1-first, lots.filter(j => j !== i).map(j => margin(prices, first, i, j))));
}
function roundMargin(prices, first) {
  return choices(first, pickValues(prices, first, 0));
}
export function afterword(s) {
  if (s.phase !== 'end' || s.history.length !== ROUNDS) throw Error('Finish the season to reveal the strategy analysis.');
  const prices = s.deals.map(cargo => splits.map(groups => price(cargo, s.goals, groups)));
  const matrices = prices.map(round => round.map(p => [roundMargin(p,0), roundMargin(p,1)]));
  const memo = new Map();
  function tails(round, priority, seals) {
    const divider = (round+1) % 2;
    const first = priority ?? (1 - divider);
    const normal = solve(round+1, null, seals);
    let deferred = null;
    if (priority === null && seals[first] > 0 && round < ROUNDS-1) {
      const reduced = [...seals];
      reduced[first]--;
      deferred = solve(round+1, first, reduced);
    }
    return {first, normal, deferred};
  }
  function offerValue(firstMargins, tail) {
    const now = firstMargins[tail.first] + tail.normal;
    if (tail.deferred === null) return now;
    return choices(tail.first, [now, firstMargins[1-tail.first] + tail.deferred]);
  }
  function solve(round, priority, seals) {
    if (round === ROUNDS) return 0;
    const key = [round, priority ?? 'ordinary', ...seals].join('/');
    if (memo.has(key)) return memo.get(key);
    const tail = tails(round, priority, seals);
    const result = choices((round+1) % 2, matrices[round].map(m => offerValue(m, tail)));
    memo.set(key, result);
    return result;
  }
  function decision(kind, played, options) {
    const best = Math.max(...options.map(x => x.margin));
    return {kind, played:played.label, margin:played.margin, best, cost:best-played.margin,
      example:options.find(x => x.margin === best).label};
  }
  const summary = s.history.map((r, index) => {
    const seals = index ? s.history[index-1].seals : [2,2];
    const tail = tails(index, r.priority, seals);
    const p = price(s.deals[index], s.goals, r.groups);
    const fullValue = solve(index, r.priority, seals);
    const decisions = [];
    if (r.divider === 0) {
      const describe = gs => gs.map(g => g.map(i => '#' + (i+1)).join('+')).join(' / ');
      const options = matrices[index].map((m,i) => ({label:describe(splits[i]), margin:offerValue(m,tail)}));
      const played = {label:describe(r.groups), margin:offerValue([roundMargin(p,0),roundMargin(p,1)],tail)};
      decisions.push(decision('Packing', played, options));
    }
    const first = r.taken[0];
    const second = r.taken[1];
    if (tail.first === 0 && tail.deferred !== null) {
      const options = pickValues(p,0,tail.normal).map((m,i) => ({label:formatLot(i),margin:m}));
      const defer = {label:'Defer', margin:roundMargin(p,1) + tail.deferred};
      options.push(defer);
      decisions.push(decision('Opening choice', r.deferred === 0 ? defer : options[first.lot], options));
    } else if (first.player === 0) {
      const future = r.deferred === null ? tail.normal : tail.deferred;
      const options = pickValues(p,0,future).map((m,i) => ({label:formatLot(i),margin:m}));
      decisions.push(decision('First pick',options[first.lot],options));
    }
    if (second.player === 0) {
      const future = r.deferred === null ? tail.normal : tail.deferred;
      const options = lots.filter(i => i !== first.lot).map(i => ({
        label:formatLot(i), margin:margin(p,1,first.lot,i) + future
      }));
      decisions.push(decision('Second pick',options.find(x => x.label === formatLot(second.lot)),options));
    }
    return {round:index+1, openingMargin:fullValue, decisions};
  });
  return summary;
}
