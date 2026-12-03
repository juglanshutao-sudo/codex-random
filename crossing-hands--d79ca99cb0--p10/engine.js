/* Twelve-stop postal dial. Exposed to a plain script tag and Node. */
(function (root) {
  "use strict";
  const size = 12;
  const mod = n => ((n % size) + size) % size;

  // At t=0 a prior card already handled the encounter; at t=1 this card owns it.
  function crossings(a, b, clockwise, counter) {
    const speed = clockwise + counter;
    const first = mod(b - a) || size;
    const events = [];
    for (let distance = first; distance <= speed; distance += size) {
      const time = distance / speed;
      events.push({time, distance, speed, angle: mod(a + clockwise * time)});
    }
    return events;
  }

  function start(level) {
    return {pos:[...level.start], load:[0,1], progress:[0,0]};
  }
  function step(level, previous, card) {
    const [a,b] = previous.pos;
    const [cw,ccw] = card.move;
    const exchanges = crossings(a,b,cw,ccw);
    const load = [...previous.load];
    if (exchanges.length % 2) load.reverse();
    const pos = [mod(a+cw),mod(b-ccw)];
    const progress = [...previous.progress];
    const stops = [];
    load.forEach((cargo, courier) => {
      if (cargo === null || level.routes[cargo][progress[cargo]] !== pos[courier]) return;
      progress[cargo]++;
      const delivered = progress[cargo] === level.routes[cargo].length;
      stops.push({cargo,courier,at:pos[courier],delivered});
      if (delivered) load[courier] = null;
    });
    return {pos,load,progress,exchanges,stops};
  }
  const solved = s => s.load.every(x => x === null);
  function validPlan(level, ids) {
    return Array.isArray(ids) && ids.length <= level.deck.length &&
      new Set(ids).size === ids.length && ids.every(id => Number.isInteger(id) && id >= 0 && id < level.deck.length);
  }
  function trace(level, ids) {
    if (!validPlan(level, ids)) throw new Error("Program contains a repeated or unavailable card");
    const states = [start(level)];
    ids.forEach(id => states.push(step(level,states.at(-1),level.deck[id])));
    return states;
  }
  function enumerate(level) {
    const wins = [];
    let examined = 0;
    function visit(state, used, path) {
      examined++;
      if (solved(state)) { wins.push(path); return; }
      level.deck.forEach((card, id) => {
        if (used & (1<<id)) return;
        visit(step(level,state,card),used | (1<<id),[...path,id]);
      });
    }
    visit(start(level),0,[]);
    wins.sort((a,b) => a.length-b.length);
    return {wins,examined};
  }
  const api = {size,mod,crossings,start,step,solved,validPlan,trace,enumerate};
  root.Hands = api;
  if (typeof module !== "undefined") module.exports = api;
})(globalThis);
