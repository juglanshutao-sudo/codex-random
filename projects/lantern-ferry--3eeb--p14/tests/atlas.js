// Cross-check the saved deck using a reference search over passenger arrays.
// This implementation does not call ferry.js or the builder's search.
const assert=require('node:assert/strict');
const deck=require('../atlas'),{challengeLevels}=require('../levels');
const levels=challengeLevels(deck);
const signature=l=>JSON.stringify([l.tides,l.people.map(p=>[p.weight,p.need,p.light,Math.min(p.until,l.deadline+1)])]);
assert.equal(new Set(levels.map(signature)).size,36);
function check(l){
  const all=l.people.map((_,i)=>i),goal=2**all.length-1;
  const groups=Array.from({length:goal+1},(_,mask)=>all.filter(i=>mask&2**i));
  const west=mask=>groups[goal-mask],mass=g=>g.reduce((a,i)=>a+l.people[i].weight,0);
  const weights=groups.map(mass),lit=[];
  for(let b=0;b<=l.deadline;b++)lit.push(groups.map(g=>g.reduce((v,i)=>v+(l.people[i].until>b?l.people[i].light:0)-l.people[i].need,0)));
  const answer=(allowWait)=>{
    let frontier=new Map([['0/0',{pos:0,side:0,fore:new Set()}]]),minimum=Infinity,open=null;
    const good=new Set();
    for(let bell=1;bell<=l.deadline;bell++){
      const next=new Map();
      for(const {pos,side,fore} of frontier.values()){
        const present=side?groups[pos]:west(pos);
        for(const [mask,members] of groups.entries()){
          if(!mask&&!allowWait)continue;
          if(weights[mask]>l.tides[(bell-1)%l.tides.length] || members.some(i=>!present.includes(i)))continue;
          const moored=mask?1-side:side;
          const arrived=side?pos-mask:pos+mask;
          if(lit[bell][arrived]+(moored?l.boatLamp:0)<0 || lit[bell][goal-arrived]+(moored?0:l.boatLamp)<0)continue;
          const starts=bell===1?[mask]:fore;
          if(arrived===goal){minimum=Math.min(minimum,bell);for(const first of starts)good.add(first);continue;}
          const key=arrived+'/'+moored;
          if(!next.has(key))next.set(key,{pos:arrived,side:moored,fore:new Set()});
          const seen=next.get(key).fore;for(const first of starts)seen.add(first);
        }
      }
      if(bell===1)open=new Set([...next.values()].flatMap(s=>[...s.fore]).concat([...good])).size;
      frontier=next;
    }
    return {minimum,open,good:good.size};
  };
  const r=answer(true);
  assert.equal(r.minimum,l.shortest);assert.equal(r.open,l.first);assert.equal(r.good,l.viable);
  if(l.tier>=1){assert.equal(answer(false).minimum,Infinity);assert.ok(l.first>l.viable);}
  if(l.tier===2)assert.ok(l.viable<=2);
  return {id:l.id,minimum:r.minimum,legalFirst:r.open,viableFirst:r.good,requiresWait:l.tier>=1?true:null};
}
console.log(JSON.stringify(levels.map(check),null,2));
