const {levels,start,step,forecast,result,coord} = require("../engine.js");
// Try saving an available token or intercepting any immediate front.
// This is a bounded feasibility search, not a proof of optimal play.
function explore(level,state,moves) {
  const r=result(level,state);
  if(r.ended) return r.won ? {moves,...r}:null;
  const choices=[null,...forecast(level,state).filter(i=>state.stock && state.cells[i]===".")];
  let best=null;
  for(const i of choices) {
    const found=explore(level,step(level,state,i),[...moves,i===null?null:coord(i)]);
    if(found && (!best || found.score>best.score)) best=found;
  }
  return best;
}
for(const level of levels) {
  let base=start(level);
  while(!result(level,base).ended) base=step(level,base);
  const witness=explore(level,start(level),[]);
  console.log(JSON.stringify({id:level.id,noAction:result(level,base),witness}));
  if(!witness || result(level,base).won) process.exitCode=1;
}
