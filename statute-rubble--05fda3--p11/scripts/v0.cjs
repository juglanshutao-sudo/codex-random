const a=require("node:assert/strict"), e=require("../engine.js");
const spec={map:["..@...", "......","..a...", ".....>"],laws:[{at:[1,1]}]};
for (const protectedCell of [false,true]) {
 const b=e.compile({...spec,map:protectedCell?["..@...", "..+...", "..a...", ".....>"]:spec.map});
 const s=e.initial(b), before=JSON.stringify(s), r=e.turn(b,s,"S0");
 a.equal(JSON.stringify(s),before);
 if(protectedCell){a.strictEqual(r.state,s);a.ok(r.reason);a.ok(e.gateClosed(b,s,14));}
 else {a.deepEqual([7,8,9].map(p=>e.rubble(b,r.state,p)),[true,true,true]);a.equal(e.gateClosed(b,r.state,14),false);a.equal(r.state.bars[0],7);}
 console.log(JSON.stringify({before:s,action:"S0",result:r,closed:e.gateClosed(b,r.state,14)}));
}
const b=e.compile({...spec,map:["..@...", "......","......","..a..>"]}),s=e.initial(b);
const pushed=e.turn(b,s,"D"),r=e.turn(b,pushed.state,"S0");
a.equal(r.reason,"");a.deepEqual(e.cells(b,r.state,0),[13,14,15]);console.log("pushed stamp",e.cells(b,r.state,0).map(p=>e.coord(b,p)).join(","));
