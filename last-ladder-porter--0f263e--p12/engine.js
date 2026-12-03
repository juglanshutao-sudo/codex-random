/* One event is one traveller examining one rung. Replay never mutates a plan. */
function traceRoute(board, plan) {
  const directions = [...plan];
  const arrivals = [];
  const events = [];
  board.entries.forEach((entry, traveller) => {
    let lane = entry;
    board.rungs.forEach((left, rung) => {
      const from = lane;
      const before = directions[rung];
      const crossed = from === left + before;
      if (crossed) {
        directions[rung] = 1 - before;
        lane = left + directions[rung];
      }
      events.push({traveller, rung, from, to: lane, before, after: directions[rung], crossed});
    });
    arrivals.push(lane);
  });
  return {events, arrivals, success: arrivals.every((v, i) => v === board.goals[i])};
}
function nearestPlan(board, plan) {
  let best = null;
  let distance = Infinity;
  for (let n = 0; n < 2 ** plan.length; n++) {
    const bits = plan.map((_, i) => (n >> i) & 1);
    const cost = bits.filter((v, i) => v !== plan[i]).length;
    if (cost < distance && traceRoute(board, bits).success) {
      best = bits;
      distance = cost;
    }
  }
  return best;
}

/* Counterfactual keeps traveller identities. Only the adjacent departure order changes. */
function compareNeighbours(board, plan, left) {
  const order = board.entries.map((_, i) => i);
  [order[left], order[left+1]] = [order[left+1], order[left]];
  const baseline = traceRoute(board,plan);
  const alternative = traceRoute({...board, entries:order.map(i=>board.entries[i]), goals:order.map(i=>board.goals[i])},plan);
  const identities = order.map((_,id) => {
    const position = order.indexOf(id);
    return {id, actual:baseline.arrivals[id], alternative:alternative.arrivals[position]};
  });
  let witness = null;
  for (const event of alternative.events) {
    const id = order[event.traveller];
    const original = baseline.events[id * board.rungs.length + event.rung];
    if (event.from === original.from && event.crossed !== original.crossed) {
      witness = {id, original, changed:event};
      break;
    }
  }
  return {order,identities,witness};
}
