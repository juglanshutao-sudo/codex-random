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
