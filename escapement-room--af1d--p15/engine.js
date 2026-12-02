/* Integer-pulse movement. Used unchanged by the browser and the frozen score checks. */
(() => {
  "use strict";
  function wheel(ratios, mask = "1", phases = [0]) {
    return { ratios, mask, phases };
  }
  function notes(score) {
    return score.split(" ").map(token => {
      const [early, late] = token.slice(1).split("-").map(Number);
      return { bell: token[0], early, due: late || early };
    });
  }
  const levels = [
    { title: "The first stroke", topic: "Ratio wheels", ticks: 12,
      brief: "Ring the brass bell on every fourth beat. Choose how many pulses its wheel takes to make a turn.",
      hint: "One complete turn releases one pulse. Compare the distance between consecutive target beats.",
      wheels: [wheel([2, 3, 4])], routes: ["master"], goals: notes("A4 A8 A12") },
    { title: "The missing beat", topic: "Gated release", ticks: 12,
      brief: "A four-slot pawl admits one pulse per cycle. Rotate its opening to land inside each marked window.",
      hint: "The pawl reads from left to right, starting at beat 1. Moving the opening moves the entire pattern.",
      wheels: [wheel([1], "1000", [0, 1, 2, 3])], routes: ["master"], goals: notes("A2-4 A6-8 A10-12") },
    { title: "A pair of bells", topic: "Parallel trains", ticks: 12,
      brief: "Tune two independent wheels to play the score. Both bells must sound together on the final beat.",
      hint: "Separate the score by bell. Count the beats between brass strikes, then between silver strikes.",
      wheels: [wheel([2, 3, 4]), wheel([2, 3, 4])], routes: ["master"], goals: notes("B3 A4 B6 A8 B9 A12 B12") },
    { title: "The borrowed pulse", topic: "Cascaded drive", ticks: 16,
      brief: "The brass pawl holds every fourth beat. Choose the silver wheel’s source and ratio to catch alternate brass strikes.",
      hint: "A released wheel can still be blocked by its pawl. Feeding B from A counts only the brass pulses that actually ring.",
      wheels: [wheel([2, 3], "1110"), wheel([2, 3, 4])], routes: ["master", "brass"], goals: notes("A2 A6 B6 A10 A14 B14") },
    { title: "The night watch", topic: "Compound movement", ticks: 24,
      brief: "Restore the night-watch sequence. Both pawls have five slots. Follow the silent releases as well as the seven strokes before the last joint chime.",
      hint: "Start with the brass score. Test one complete five-slot circuit before tuning the silver wheel. Several settings may sound alike.",
      wheels: [wheel([2, 3, 4], "11101", [0, 1, 2, 3, 4]), wheel([2, 3], "11011", [0, 1, 2, 3, 4])],
      routes: ["master", "brass"], goals: notes("A6 A9 B9 A12 A15 B15 A21 A24 B24") }
  ];
  function defaults(level) {
    return { route: level.routes[0], ratios: level.wheels.map(w => w.ratios[0]), phases: level.wheels.map(w => w.phases[0]) };
  }
  function normalize(level, raw) {
    const cfg = defaults(level);
    if (level.routes.includes(raw?.route)) cfg.route = raw.route;
    level.wheels.forEach((w, i) => {
      if (w.ratios.includes(raw?.ratios?.[i])) cfg.ratios[i] = raw.ratios[i];
      if (w.phases.includes(raw?.phases?.[i])) cfg.phases[i] = raw.phases[i];
    });
    return cfg;
  }
  function simulate(level, raw) {
    const cfg = normalize(level, raw);
    const counts = level.wheels.map(() => 0);
    const events = [], frames = [];
    for (let tick = 1; tick <= level.ticks; tick++) {
      const stages = [];
      level.wheels.forEach((w, i) => {
        const input = i === 0 || cfg.route === "master" || stages[0].strike;
        if (input) counts[i]++;
        const release = input && counts[i] % cfg.ratios[i] === 0;
        const slot = (tick - 1 + cfg.phases[i]) % w.mask.length;
        const open = w.mask[slot] === "1";
        const strike = release && open;
        if (strike) events.push({ bell: i === 0 ? "A" : "B", tick });
        stages.push({ input, count: counts[i], release, slot, open, strike });
      });
      frames.push({ tick, stages });
    }
    return { events, frames };
  }
  function judge(goals, events) {
    let maxEarly = 0;
    for (let i = 0; i < Math.max(goals.length, events.length); i++) {
      const goal = goals[i], event = events[i];
      if (!event) return { stars: 0, at: i, reason: "missing" };
      if (!goal) return { stars: 0, at: i, reason: "extra" };
      if (event.bell !== goal.bell) return { stars: 0, at: i, reason: "bell" };
      if (event.tick < goal.early) return { stars: 0, at: i, reason: "early" };
      if (event.tick > goal.due) return { stars: 0, at: i, reason: "late" };
      maxEarly = Math.max(maxEarly, goal.due - event.tick);
    }
    return { stars: maxEarly === 0 ? 3 : maxEarly === 1 ? 2 : 1, at: goals.length, reason: "matched" };
  }
  // Locate a real pulse state at the first score divergence. Counterfactuals
  // only test whether a single stage could suppress that particular strike.
  function locateMismatch(level, raw, run) {
    const result = judge(level.goals, run.events);
    if (result.stars) return null;
    const cfg = normalize(level,raw);
    const goal = level.goals[result.at], event = run.events[result.at];
    const absent = goal && !run.events.some(e=>e.bell===goal.bell && e.tick===goal.due);
    const missingAtDeadline = absent && (!event || event.tick >= goal.due);
    const tick = missingAtDeadline || !event ? goal.due : event.tick;
    const bell = missingAtDeadline || !event ? goal.bell : event.bell;
    const voice = bell === "A" ? 0 : 1, state = run.frames[tick-1].stages[voice];
    let stage;
    if (!state.input) stage = "drive";
    else if (!state.release) stage = "wheel";
    else if (!state.open) stage = "pawl";
    else {
      stage = "bell";
      const w = level.wheels[voice];
      const alternatives = [];
      if (voice===1) for (const route of level.routes) {
        if (route!==cfg.route) alternatives.push(["drive",{...cfg,route}]);
      }
      for (const [key,part,choices] of [["ratios","wheel",w.ratios],["phases","pawl",w.phases]]) {
        for (const value of choices) {
          if (value===cfg[key][voice]) continue;
          const values = [...cfg[key]]; values[voice]=value;
          alternatives.push([part,{...cfg,[key]:values}]);
        }
      }
      for(const [part,variant] of alternatives) {
        if(!simulate(level,variant).frames[tick-1].stages[voice].strike) {stage=part;break;}
      }
    }
    return {tick, voice, stage, stroke:result.at+1, missingAtDeadline:!!missingAtDeadline};
  }
  const api = { levels, defaults, normalize, simulate, judge, locateMismatch };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else window.Escapement = api;
})();
