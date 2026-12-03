// Run with Node.js
const spike=function spike(){
 const a=Math.PI/6, samples=[];
 for(let i=0;i<=24;i++){
 const x=i/12-1, envelope=Math.sqrt(Math.max(0,1-x*x));
 const A=20+envelope*(8+2*Math.sin(4*x)), B=20-envelope*(6+Math.sin(3*x));
 const y=(A-B)/(2*Math.sin(a)), z=(A+B)/(2*Math.cos(a));
 samples.push({x,y,z,error:Math.max(Math.abs(z*Math.cos(a)+y*Math.sin(a)-A),Math.abs(z*Math.cos(a)-y*Math.sin(a)-B))});
 }
 return {branch:'V0 / opposite-branch 25-node asymmetric trial',nodes:samples.length,maxErrorMm:Math.max(...samples.map(p=>p.error)),endDepths:[samples[0].y,samples.at(-1).y]};
};
console.log(JSON.stringify(spike(), null, 2));
