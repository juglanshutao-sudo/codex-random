/* Millimetres, SVG display coordinates. Positive offset grows a simple polygon. */
(function (out) {
  const cross = (a,b) => a[0]*b[1]-a[1]*b[0];
  const sub = (a,b) => [a[0]-b[0],a[1]-b[1]];
  const area = p => p.reduce((sum,a,i)=>sum+cross(a,p[(i+1)%p.length]),0)/2;
  const rad = a=>a*Math.PI/180;
  function fit(c) {
    const top = c.stack==='base' ? c.baseT : c.inlayT;
    const bottom = c.stack==='base' ? c.inlayT : c.baseT;
    const depth = (c.flush==='back'?bottom:top) + c.spacer;
    const tilt = rad(c.angle);
    const k = c.plane==='normal' ? c.kerf/Math.cos(tilt) : c.kerf;
    const sign = (c.stack==='base'?1:-1)*(c.slope==='out'?1:-1);
    const delta = sign*depth*Math.tan(tilt);
    const neutral = c.plane==='normal' ? Math.asin(c.kerf/depth) : Math.atan(c.kerf/depth);
    return {k,depth,delta,gap:k-delta,neutral:neutral*180/Math.PI,sign};
  }
  function orientation(a,b,c){return cross(sub(b,a),sub(c,a));}
  function touches(a,b,c,d){
    const side=(a,b,p)=>Math.sign(Math.abs(orientation(a,b,p))<1e-8?0:orientation(a,b,p));
    const within=(a,b,p)=>p.every((v,i)=>v>=Math.min(a[i],b[i])-1e-8 && v<=Math.max(a[i],b[i])+1e-8);
    const abC=side(a,b,c),abD=side(a,b,d),cdA=side(c,d,a),cdB=side(c,d,b);
    return (abC*abD<0 && cdA*cdB<0)||(!abC && within(a,b,c))||(!abD && within(a,b,d))||(!cdA && within(c,d,a))||(!cdB && within(c,d,b));
  }
  function crossing(p){
    for(let i=0;i<p.length;i++) for(let j=i+2;j<p.length;j++) {
      if(i===0 && j===p.length-1) continue;
      if(touches(p[i],p[(i+1)%p.length],p[j],p[(j+1)%p.length])) return [i,j];
    }
    return null;
  }
  function inside(a,p){
    let yes=false;
    for(let i=0,j=p.length-1;i<p.length;j=i++){
      const u=p[i],v=p[j];
      if((u[1]>a[1])!==(v[1]>a[1]) && a[0]<(v[0]-u[0])*(a[1]-u[1])/(v[1]-u[1])+u[0]) yes=!yes;
    }
    return yes;
  }
  function overlap(p,q){
    return inside(p[0],q)||inside(q[0],p)||p.some((a,i)=>q.some((b,j)=>touches(a,p[(i+1)%p.length],b,q[(j+1)%q.length])));
  }
  function offset(p,d){
    const winding=Math.sign(area(p));
    const edges=p.map((a,i)=>{
      const e=sub(p[(i+1)%p.length],a),l=Math.hypot(...e);
      return {e,n:[winding*e[1]/l,-winding*e[0]/l]};
    });
    return p.map((a,i)=>{
      const n=edges[(i+p.length-1)%p.length].n,m=edges[i].n;
      const scale=d/(1+n[0]*m[0]+n[1]*m[1]);
      return [a[0]+scale*(n[0]+m[0]),a[1]+scale*(n[1]+m[1])];
    });
  }
  function offsetIssue(p,d) {
    const q=offset(p,d);
    for(let i=0;i<p.length;i++){
      const j=(i+1)%p.length,a=sub(p[j],p[i]),b=sub(q[j],q[i]);
      if(!q[i].every(Number.isFinite)||a[0]*b[0]+a[1]*b[1]<=0) return i;
    }
    const hit=crossing(q);
    return hit?hit[0]:null;
  }
  function seenAngle(a,back){return ((back?180-a:a)%180+180)%180;}
  function side(c,back){return (c.slope==='out')!==back?'左':'右';}
  Object.assign(out,{fit,area,offset,offsetIssue,crossing,inside,overlap,seenAngle,side});
})(typeof module==='undefined'?window.VeneerGeometry:module.exports);
