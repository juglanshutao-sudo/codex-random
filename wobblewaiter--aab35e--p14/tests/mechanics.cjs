"use strict";
const game=require("../engine.js");
const routes=require("../routes.js");
function check(value,msg){if(!value)throw Error(msg);checks++;}
let checks=0;
const {acts,start,step,play,score,curtain}=game;
function equal(a,b,msg){check(JSON.stringify(a)===JSON.stringify(b),msg);}
function invariant(s){
  const hands=s.plates.filter(p=>p.where==="hand");
  check(hands.length===(s.held?1:0)&&(!s.held||hands[0].id===s.held),"one hand, exclusive plate location");
  check(s.log.length===s.beat&&s.beat<=acts[s.act].limit,"one tick per accepted action");
  check(s.plates.every(p=>p.speed>=0&&p.lean<=p.grace),"bounded speed and lean");
}
const expected={safe:[65,70,70,100],high:[81,86,102,132]};
for(const kind of ["safe","high"]){
  for(const [i,seq] of routes[kind].entries()){
    let s=start(i);
    for(const a of seq){
      const before=JSON.stringify(s),result=step(s,a);
      check(result.ok,kind+" "+i+" "+s.beat+" "+a+" "+result.message);
      check(before===JSON.stringify(s),"input immutability");
      s=result.state;invariant(s);
    }
    check(s.ended&&curtain(s).served===acts[i].orders.length,kind+" complete service");
    equal(score(s),expected[kind][i],kind+" score");
    equal(curtain(s).broken,0,kind+" stage intact");
    equal(s,play(i,seq),"repeatable frame history");
    for(const a of game.actions)check(!step(s,a).ok&&step(s,a).state===s,"curtain locks score and steps");
  }
}
const first=start();
const moved=play(0,"RR");
equal(moved.plates.map(p=>p.speed),[1,24,19],"two ticks at all stations during two movement beats");
check(moved.plates[0].lean===3,"star can hang at the brink");
const caught=play(0,"WWFF");check(caught.plates[0].caught&&caught.plates[0].lean===0,"last beat rescue before decay");
check(play(0,"WWFW").plates[0].where==="broken","broken sequence loses plate");
const repeated=start();repeated.plates[0]={...caught.plates[0],speed:1,lean:3,braced:true};
check(score(step(repeated,"F").state)===score(repeated),"same plate cannot pay the audience bonus twice");
const held=play(0,"FFRRT");check(held.held==="moon","correct plate in hand");
for(const a of ["T","F","S","R"]){const r=step(held,a);check(!r.ok&&r.state===held,"illegal action preserves beat "+a);}
check(!step(first,"L").ok&&!step(first,"T").ok&&!step(first,"?").ok,"edge, unrequested plate and unknown action");
check(step(play(0,"FFRRTW"),"S").ok,"first rest beat opens");
check(step(play(0,"FFRRTWW"),"S").ok,"last rest beat open");
check(!step(play(0,"FFRRTWWW"),"S").ok,"first beat after rest closes");
const miss=play(0,routes.miss[0]);equal([miss.beat,curtain(miss).title,curtain(miss).served],[24,"散场的空椅",0],"missed window recording");
check(curtain(miss).reactions[0][2]==="仍在手中","undelivered plate changes epilogue");
const broken=play(0,"W".repeat(24));check(curtain(broken).reactions.some(row=>row[2]==="盘已碎"),"broken dessert leaves a different epilogue");
const brokenButFed=play(0,"WWRRTWSLTLWWS");check(curtain(brokenButFed).title==="碎瓷上的尾音","delivery with smashed scenery ending");
const firstDivergence=routes.safe[0].split("").findIndex((a,k)=>a!==routes.high[0][k])+1;
equal(firstDivergence,1,"recording divergence");
const missDivergence=routes.safe[0].split("").findIndex((a,k)=>a!==routes.miss[0][k])+1;
equal(missDivergence,7,"miss divergence at first open beat");
const recover=play(0,"FFRRTWWW");
check(game.heldLost(recover)&&!game.reason(recover,"T"),"late held plate can be retired");
const retired=step(recover,"T").state;
check(retired.held===null&&retired.beat===9&&retired.plates[2].where==="returned","return costs a beat and retires the dish");
check(!game.orderState(retired,acts[0].orders[0]).available,"retired order closes");
check(game.orderState(retired,acts[0].orders[1]).earliest===13,"remaining order reachable");
const recovered=play(0,"FFRRTWWWTLTLSC");
equal([recovered.beat,curtain(recovered).served,score(recovered)],[14,1,35],"recover second service and bow early");
check(curtain(recovered).reactions[0][2]==="失单已退盘","return is distinct from broken and held");
const brokenCue=play(1,"WWWWW");
check(!game.orderState(brokenCue,acts[1].orders[0]).available&&game.orderState(brokenCue,acts[1].orders[0]).reason==="盘已碎","broken dessert no longer recommended");
equal(game.orderState(brokenCue,acts[1].orders[1]).earliest,16,"reachable wave service");
check(!step(start(),"C").ok,"early bow unavailable while orders feasible");
const pair=game.compareTakes(0,"FFRRTWWWTLTLSC",routes.safe[0]);
equal([pair.divergence,pair.moves,pair.original.missed,pair.changed.missed],[7,["候拍","端送"],1,0],"first actual fork and lost order");
equal([pair.original.score,pair.changed.score],[35,65],"fork snapshots recomputed from full sequences");
const riskyPair=game.compareTakes(3,routes.safe[3],routes.high[3]);
equal(riskyPair.changed.saves,["梅花","折扇"],"replayed saves name the props");
check(game.compareTakes(1,routes.safe[1],routes.safe[1]).divergence===null,"identical walks have no divergence");
let samples=0;
for(let i=0;i<4;i++){
  // Cover branches and invalid inputs at every reachable state up to depth 5.
  function explore(s,depth){
    invariant(s);samples++;if(!depth)return;
    for(const a of game.actions){const r=step(s,a);if(r.ok)explore(r.state,depth-1);else check(r.state===s,"invalid branch consumed state");}
  }
  explore(start(i),5);
}
console.log(JSON.stringify({checks,sampledPrefixes:samples,acts:acts.length,newcomer:expected.safe,encore:expected.high,openingMiss:curtain(miss).title},null,2));
