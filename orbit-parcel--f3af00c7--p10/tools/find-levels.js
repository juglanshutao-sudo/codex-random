// Deterministic authoring search. The catalogue fixes exact centers, so play needs no RNG.
const E=require('../engine.js');
let state=19770314;
const random=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return Math.floor(state/4294967296*n);};
for(const [w,h,k] of [[4,4,4],[5,5,6],[6,5,7],[6,6,8],[7,6,9]]){
 let best=-1;
 for(let t=0;t<22000;t++){
   const p={w,h,cores:[]}, used=new Set();
   for(let attempt=0;attempt<50&&p.cores.length<k;attempt++){
     const x=random(2*w-1),y=random(2*h-1),cells=[];
     for(let b=y>>1;b<=Math.ceil(y/2);b++)for(let a=x>>1;a<=Math.ceil(x/2);a++)cells.push(b*w+a);
     if(cells.some(c=>used.has(c)))continue;
     cells.forEach(c=>used.add(c));p.cores.push([x,y]);
   }
   if(p.cores.length<k||E.solve(p).length!==1)continue;
   const solution=E.solve(p)[0], loose=E.solve(p,E.base(p),8,false).length;
   const score=loose*5+(w*h-used.size)+Math.min(...p.cores.map((_,s)=>solution.filter(v=>v===s).length));
   if(score>best){best=score;console.log(JSON.stringify({w,h,t,score,loose,p}));}
 }
}
