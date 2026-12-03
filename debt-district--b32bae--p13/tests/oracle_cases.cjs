const G=require("../game.js"), M=require("../engine.js");
for(const [l,def] of G.levels.entries()) {
  const cases=[];
  for(const grant of def.grant??[null]) {
    const initial=def.base.map((v,i)=>v+Number(i===grant));
    for(let k=0;k<=def.goal+1;k++)
      for(const row of M.coverage(def.graph,initial,k)) cases.push({grant,k,...row});
  }
  console.log(JSON.stringify({l,edges:def.edges,graph:def.graph,cases}));
}
