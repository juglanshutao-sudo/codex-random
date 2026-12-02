"use strict";
const E=require("../engine.js");
const campaign=E.orchards.map(o=>{
  const routes=[],mill=E.solver(o,1);
  function visit(s,events) {
    if(!s.rect){routes.push({events,scores:s.scores});return;}
    const lines=s.cutter===0?E.cuts(s.rect):[mill.cut(s)];
    for(const cut of lines) for(const pick of s.cutter===0?[mill.pick(s,cut)]:[0,1]){
      const e={...cut,pick};visit(E.apply(o,s,e),[...events,e]);
    }
  }
  visit(E.initial(o),[]);routes.sort((a,b)=>a.scores[0]-b.scores[0]);
  return {name:o.name,goal:o.goal,loss:routes[0],win:routes.at(-1)};
});
console.log(JSON.stringify(campaign));
