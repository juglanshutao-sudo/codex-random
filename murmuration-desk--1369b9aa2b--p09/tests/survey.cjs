const {levels,begin,flight,choices,count}=require('../flock.js');
const result=levels.map(l=>{
  const histogram=Array(l.birds.length+1).fill(0);
  let best=-1, witness=[], wins=0;
  function visit(state,path) {
    if(state.turn===l.winds.length){
      const n=count(state);
      histogram[n]++;
      if(n>=l.goal) wins++;
      const better= n>best || (n===best && path.filter(Boolean).length<witness.filter(Boolean).length);
      if(better){best=n;witness=path;}
      return;
    }
    for(const a of choices(state)) visit(flight(l,state,a),[...path,a]);
  }
  visit(begin(l),[]);
  return {name:l.name,start:l.birds,winds:l.winds,flags:l.flags,goal:l.goal,histogram,wins,best,witness};
});
console.log(JSON.stringify(result,null,2));
