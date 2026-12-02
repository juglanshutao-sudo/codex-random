const R=require('../engine'),AI=require('../pilot');
let result={seeds:96,games:0,wins:0,ties:0,losses:0,delta:0};
for(let i=0;i<result.seeds;i++)for(const smart of [0,1]){
 const s=R.create('match-'+i),rng=R.random(i+722);
 while(s.phase!=='end'){
   if(s.phase!=='play'){R.act(s,'next');continue;}
   const o=R.observe(s,s.turn),leg=R.legal(o.hand,o.lead[0]);R.act(s,s.turn===smart?AI.choose(o):leg[Math.floor(rng()*leg.length)]);
 }
 const delta=[0,1].reduce((d,t)=>d+R.detail(s,t,smart).points-R.detail(s,t,1-smart).points,0);
 result.games++;result[delta<0?'losses':delta===0?'ties':'wins']++;result.delta+=delta;
}
console.log(JSON.stringify(result,null,2));
