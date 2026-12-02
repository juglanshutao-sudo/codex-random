"use strict";
const assert=require("node:assert/strict");
const E=require("../engine.js");
// Independent verifier: enumerate point sets, never call the production cut,
// allocation or minimax implementation for the reference terminal payoffs.
function reference(o) {
  const cells=o.rows.flatMap((row,y)=>Array.from(row,(c,x)=>({x,y,p:o.prices.map(t=>t[c])})));
  const sum=(items,owner)=>items.reduce((n,tree)=>n+tree.p[owner],0);
  const priceCache=new Map(), result=new Map();
  function lines(trees) {
    const list=[];
    for(const [axis,coord] of [["v","x"],["h","y"]]) {
      const coordinates=[...new Set(trees.map(t=>t[coord]))].sort((x,y)=>x-y);
      for(const line of coordinates.slice(1))list.push({axis,line,
        groups:[trees.filter(t=>t[coord]<line),trees.filter(t=>t[coord]>=line)]});
    }
    return list;
  }
  function payout(parts,pick,role,depth,owner) {
    const taken=parts[pick],left=parts[1-pick];
    const instant=role!==owner?sum(taken,owner):0;
    return instant+(depth===1||left.length===1?(role===owner?sum(left,owner):0):millValue(left,1-role,depth-1));
  }
  function millValue(trees,role,depth){
    const k=trees.map(t=>t.y+"/"+t.x).join(",")+"@"+role+"@"+depth;
    if(priceCache.has(k))return priceCache.get(k);
    const candidates=lines(trees).map(c=>{
      const each=[0,1].map(p=>payout(c.groups,p,role,depth,1));
      return (role===0?Math.max:Math.min)(...each);
    });
    const v=(role===1?Math.max:Math.min)(...candidates);
    priceCache.set(k,v);return v;
  }
  function walk(trees,role,depth,bank,trail) {
    const candidates=lines(trees).map(c=>{
      const responses=[0,1].map(p=>payout(c.groups,p,role,depth,1));
      return {...c,responses,security:Math.min(...responses)};
    });
    const cutSet=role===0?candidates:[candidates.find(c=>c.security===Math.max(...candidates.map(d=>d.security)))];
    let high=-Infinity;
    for(const c of cutSet){
      const picks=role===1?[0,1]:[c.responses.indexOf(Math.max(...c.responses))];
      for(const pick of picks){
        const next=bank+(role===1?sum(c.groups[pick],0):0),remain=c.groups[1-pick];
        const path=trail.concat(c.axis+c.line+":"+pick);
        const terminal=depth===1||remain.length===1;
        const cap=terminal?next+(role===0?sum(remain,0):0):walk(remain,1-role,depth-1,next,path);
        high=Math.max(high,cap);result.set(path.join("|"),cap);
      }
    }
    return high;
  }
  walk(cells,o.first,o.depth,0,[]);return result;
}
for(const o of E.orchards) {
  const ref=reference(o);let checked=0,nodes=0;
  function compare(s,trail) {
    if(!s.rect)return;
    nodes++;
    for(const choice of E.study(o,s)){
      const e=choice.event,path=trail.concat(e.axis+e.line+":"+e.pick);
      assert.equal(choice.ceiling,ref.get(path.join("|")),path.join("|"));
      checked++;compare(E.apply(o,s,e),path);
    }
  }
  compare(E.initial(o),[]);
  assert.equal(checked,ref.size);
  console.log(JSON.stringify({orchard:o.name,decisionPositions:nodes,independentMoveCeilings:checked}));
}
