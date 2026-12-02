"use strict";
const Parcel = (() => {
  const fruits = ["Apple", "Pear", "Plum", "Quince"];
  const orchards = [
    {name:"Bramble Acre", landscape:"The low orchard", rows:["0012","3013","1123","0232"], prices:[[4,2,1,3],[1,4,3,2]], first:0, depth:3, goal:15, note:"Apple trees favor your basket. The mill keeps its own prices."},
    {name:"Perry Bank", landscape:"The river terrace", rows:["11303","20321","10332","22101"], prices:[[1,5,3,2],[4,1,2,5]], first:1, depth:4, goal:40, note:"Pears command a premium. The mill draws the first boundary."},
    {name:"Quince Rise", landscape:"The high orchard", rows:["00231","31022","13201","23013","11230"], prices:[[2,1,3,5],[3,4,2,1]], first:0, depth:4, goal:21, note:"Five-point quinces grow far apart. Plan for the land left over."}
  ];
  function initial(o) { return {rect:[0,0,o.rows[0].length,o.rows.length], cutter:o.first, left:o.depth, scores:[0,0], plots:[], turns:[]}; }
  function area(r) { return (r[2]-r[0])*(r[3]-r[1]); }
  function cuts(r) {
    const out=[];
    for(let x=r[0]+1; x<r[2]; x++) out.push({axis:"v",line:x});
    for(let y=r[1]+1; y<r[3]; y++) out.push({axis:"h",line:y});
    return out;
  }
  function halves(r,c) {
    const a=r.slice(), b=r.slice(), i=c.axis==="v"?0:1;
    a[i+2]=b[i]=c.line;
    return [a,b];
  }
  function worth(o,r,who) {
    let sum=0;
    for(let y=r[1];y<r[3];y++) for(let x=r[0];x<r[2];x++) sum+=o.prices[who][Number(o.rows[y][x])];
    return sum;
  }
  function contains(r,x,y) { return x>=r[0] && x<r[2] && y>=r[1] && y<r[3]; }
  function apply(o,s,event) {
    if(!s.rect || !event || ![0,1].includes(event.pick) || !cuts(s.rect).some(c=>c.axis===event.axis && c.line===event.line)) throw Error("Invalid survey turn");
    const parts=halves(s.rect,event), chooser=1-s.cutter, rem=parts[1-event.pick], claim=parts[event.pick];
    const next={rect:rem,cutter:chooser,left:s.left-1,scores:[...s.scores],plots:[...s.plots],turns:[...s.turns]};
    function bank(who,r){ next.scores[who]+=worth(o,r,who); next.plots.push({who,r,turn:s.turns.length+1}); }
    bank(chooser,claim);
    if(next.left===0 || area(rem)===1){bank(s.cutter,rem);next.rect=null;}
    next.turns.push({axis:event.axis,line:event.line,pick:event.pick,cutter:s.cutter,parts,settled:!next.rect,scores:[...next.scores]});
    return next;
  }
  // Guaranteed points for one contract owner. Opposing moves are adversarial
  // on that one payoff, so no rival-price information enters the search.
  function solver(o,who) {
    const cache=new Map();
    function choices(r,cutter,left,c) {
      const parts=halves(r,c), chooser=1-cutter;
      return parts.map((claim,pick)=>{
        const rem=parts[1-pick];
        const bank=chooser===who?worth(o,claim,who):0;
        if(left===1 || area(rem)===1) return bank+(cutter===who?worth(o,rem,who):0);
        return bank+value(rem,chooser,left-1);
      });
    }
    function value(r,cutter,left) {
      const k=[...r,cutter,left].join(",");
      if(cache.has(k)) return cache.get(k);
      const lines=cuts(r).map(c=>aggregate(choices(r,cutter,left,c),1-cutter===who));
      const v=aggregate(lines,cutter===who);
      cache.set(k,v);
      return v;
    }
    function aggregate(a,max){return max?Math.max(...a):Math.min(...a);}
    function cut(s) {
      const options=cuts(s.rect), vals=options.map(c=>aggregate(choices(s.rect,s.cutter,s.left,c),1-s.cutter===who));
      return options[vals.indexOf(aggregate(vals,s.cutter===who))];
    }
    function pick(s,c) {
      const vals=choices(s.rect,s.cutter,s.left,c);
      return vals.indexOf(aggregate(vals,1-s.cutter===who));
    }
    return {value,cut,pick};
  }
  // Perfect hindsight against the implemented deterministic mill, after settlement.
  // "ceiling" is the highest attainable total after committing to this choice.
  function study(o, state) {
    const mill=solver(o,1);
    function options(s) {
      if(!s.rect) return [];
      if(s.cutter===0) return cuts(s.rect).map(c=>({...c,pick:mill.pick(s,c)}));
      const c=mill.cut(s);
      return [0,1].map(pick=>({...c,pick}));
    }
    function ceiling(s) {
      if(!s.rect) return s.scores[0];
      return Math.max(...options(s).map(event=>ceiling(apply(o,s,event))));
    }
    return options(state).map(event=>({event,ceiling:ceiling(apply(o,state,event))}));
  }
  function legalHistory(o,history) {
    if(!Array.isArray(history) || history.length>o.depth) throw Error("Invalid survey history");
    const mill=solver(o,1);
    return history.reduce((s,e)=>{
      if(!s.rect || !e || !cuts(s.rect).some(c=>c.axis===e.axis&&c.line===e.line)) throw Error("Invalid saved boundary");
      const expected=s.cutter===1?mill.cut(s):null;
      if(expected && (expected.axis!==e.axis || expected.line!==e.line)) throw Error("Invalid mill boundary");
      if(s.cutter===0 && mill.pick(s,e)!==e.pick) throw Error("Invalid mill selection");
      return apply(o,s,e);
    },initial(o));
  }
  return {fruits,orchards,area,initial,cuts,halves,worth,contains,apply,solver,study,legalHistory};
})();
if(typeof module!=="undefined") module.exports=Parcel;
