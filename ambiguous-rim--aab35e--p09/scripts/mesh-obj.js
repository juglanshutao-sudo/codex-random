'use strict';
module.exports=function meshObj(Rim,s){
 const g=Rim.mesh(s),n=g.ring.length,vals=['# Tidal Rim / '+s.latin,'# millimetres, +Z up. printed U decreases along the clockwise registration sequence; V is height / 40 mm.','o '+s.id+'_wall'];
 const f=x=>Number(x.toFixed(9));
 for(const p of g.ring)vals.push('v '+f(p.x)+' '+f(p.y)+' 0','v '+f(p.x)+' '+f(p.y)+' '+f(p.z));
 for(let i=0;i<=n;i++)vals.push('vt '+f(1-g.stops[i]/g.length)+' 0','vt '+f(1-g.stops[i]/g.length)+' '+f(g.ring[i%n].z/40));
 for(let i=0;i<n;i++){
 const k=2*i+1,j=2*((i+1)%n)+1,t=2*i+1;
 vals.push('f '+k+'/'+t+' '+(k+1)+'/'+(t+1)+' '+(j+1)+'/'+(t+3)+' '+j+'/'+(t+2));
 }
 return vals.join('\n')+'\n';
};
