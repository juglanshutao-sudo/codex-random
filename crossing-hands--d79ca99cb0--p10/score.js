/* An ordered score, derived from the same crossing and service decisions as play. */
(function (root) {
  "use strict";
  const cargoNames = ["letter", "parcel"];
  const mark = n => String(n).padStart(2, "0");

  function fraction(n, d) {
    let a=n, b=d;
    while (b) [a,b]=[b,a%b];
    return d===a ? String(n/a) : (n/a)+"/"+(d/a);
  }
  // Use the integral distance/speed pair to preserve exact seam and endpoint labels.
  function address(numerator, denominator) {
    const full = 12 * denominator;
    const n = ((numerator % full) + full) % full;
    const lower = Math.floor(n / denominator);
    const rem = n % denominator;
    if (rem === 0) return "stop "+mark(lower);
    return mark(lower)+" → "+mark((lower+1)%12)+" ("+fraction(rem,denominator)+" of the way)";
  }
  function owners(load) {
    const held = c => c===null ? "empty" : cargoNames[c];
    return "Blue · "+held(load[0])+" / Red · "+held(load[1]);
  }
  function cardEvents(previous, after, card) {
    const events=[];
    let load=[...previous.load];
    for(const e of after.exchanges) {
      const before=[...load];
      load=[load[1],load[0]];
      const location=address(previous.pos[0]*e.speed+card.move[0]*e.distance,e.speed);
      events.push({
        kind:"exchange", time:fraction(e.distance,e.speed), location,
        pos:[e.angle,e.angle], before, load:[...load], progress:[...previous.progress],
        title:"Exchange at "+location, detail:owners(before)+" → "+owners(load)
      });
    }
    const outcomes=after.stops.map(stop=>{
      const item=stop.cargo===0 ? "Letter" : "Parcel";
      return item+(stop.delivered?" delivered":" stamped")+" at "+mark(stop.at)+" by "+(stop.courier===0?"blue":"red");
    });
    events.push({
      kind:"arrival", time:"1", pos:[...after.pos], before:[...load], load:[...after.load],
      progress:[...after.progress], title:"Arrive at "+mark(after.pos[0])+" / "+mark(after.pos[1]),
      detail:outcomes.join(" · ")||"No matching stop"
    });
    return events;
  }
  function beats(level, plan, states) {
    const start=states[0];
    const result=[{
      kind:"departure", card:null, leg:0, time:"0", title:"Departure",
      detail:"Both couriers are at their starting stops.", ...start
    }];
    for(let i=0; i<plan.length; i++){
      const card=plan[i];
      for(const e of cardEvents(states[i],states[i+1],level.deck[card])) {
        result.push({...e,card,leg:i+1});
      }
      if(states[i+1].load.every(c=>c===null)) break;
    }
    return result;
  }
  const api={fraction,address,owners,cardEvents,beats};
  root.PostScore=api;
  if(typeof module!=="undefined") module.exports=api;
})(globalThis);
