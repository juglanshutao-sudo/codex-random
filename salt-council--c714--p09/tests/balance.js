const {replay,works}=require("../engine");
const seeds=["KESTREL","LOW MARSH","BRINE","DUNES","GULL","SALT-7"];
function enumerate(seed,orders,count,examples){
  const game=replay(seed,orders);
  if(game.ending){
    const key=game.ending.title; count[key]=(count[key]||0)+1;
    if(!examples[key]) examples[key]=orders;
    return;
  }
  for(const action of Object.keys(works))
    if(action==="draw" || game.state.coin>0) enumerate(seed,[...orders,action],count,examples);
}
for(const seed of seeds){
  const counts={}, examples={};
  enumerate(seed,[],counts,examples);
  console.log(JSON.stringify({seed,counts,examples}));
  if(!Object.keys(counts).some(n=>["A green inheritance","Keepers of the shore","The salt accord"].includes(n)) || !Object.keys(counts).some(n=>["A broken charter","The empty granary"].includes(n))) process.exitCode=1;
}
