(function (scope) {
  "use strict";
  function assess(route, history, choice) {
    const index = history.length;
    const stop = route.stops[index];
    if (!stop || !Number.isInteger(choice) || !stop.options[choice]) return null;
    const from = index ? route.stops[index - 1].options[history[index - 1]] : route.start;
    const notes = stop.options[choice];
    const delta = notes.map((note, voice) => note - from[voice]);
    const held = delta.filter(step => step === 0).length;
    const cost = delta.reduce((sum, step) => sum + Math.abs(step), 0);
    return { notes, delta, cost, held, reach: Math.max(...delta.map(Math.abs)) };
  }
  function state(route, history = []) {
    const path = [], trace = [route.start];
    let used = 0;
    for (const choice of history) {
      const step = assess(route, path, choice);
      if (!step || step.held < route.stops[path.length].hold || step.reach > route.cap || used + step.cost > route.budget) break;
      path.push(choice);
      trace.push(step.notes);
      used += step.cost;
    }
    const index = path.length, stop = route.stops[index], left = route.budget - used;
    const options = stop ? stop.options.map((_, i) => {
      const move = assess(route, path, i);
      const reasons = [];
      if (move.held < stop.hold) reasons.push('Hold ' + stop.hold + ' in place');
      if (move.reach > route.cap) reasons.push('Leap exceeds ' + route.cap);
      if (move.cost > left) reasons.push('Needs ' + (move.cost - left) + ' more travel');
      return { ...move, reasons };
    }) : [];
    return { path, trace, used, left, index, options, done: !stop, stuck: !!stop && options.every(o => o.reasons.length) };
  }
  function validSave(routes, input) {
    const clean = { version: 1, current: 0, paths: {}, records: {} };
    if (!input || input.version !== 1) return clean;
    for (const [id, route] of routes.entries()) {
      for (const key of ['paths','records']) {
        const path = input[key]?.[id];
        if (!Array.isArray(path) || path.length > route.stops.length) continue;
        const checked = state(route, path);
        if (checked.path.length === path.length && (key === 'paths' || checked.done)) clean[key][id] = checked.path;
      }
    }
    // A valid completed checkpoint is itself a witnessed personal record.
    for (const [id, route] of routes.entries()) {
      const path = clean.paths[id];
      if (path?.length !== route.stops.length) continue;
      const previous = clean.records[id];
      if (!previous || state(route, path).used < state(route, previous).used) clean.records[id] = path.slice();
    }
    if (Number.isInteger(input.current) && routes[input.current]) clean.current = input.current;
    return clean;
  }
  scope.Ferry = { assess, state, validSave };
})(globalThis);
