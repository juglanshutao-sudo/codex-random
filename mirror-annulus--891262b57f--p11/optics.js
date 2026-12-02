'use strict';
const Optics = (() => {
  const cx = 105, cy = 109;
  const width = 60, rows = 40;
  const clamp = (v,a,b) => Math.min(b,Math.max(a,v));
  function onPaper(p) {
    const x=cx+p[0], y=cy-p[1];
    return x>=7 && x<=203 && y>=37 && y<=241;
  }
  // Cast an eye ray through the front tangent plane, reflect at the closest wall.
  function trace(x,z,g,eyeX=0) {
    const {radius:r,height:h,distance:d,eye:e}=g;
    const dx=x-eyeX, dy=d-r, dz=z-e;
    const a=dx*dx+dy*dy, b=eyeX*dx-d*dy, c=eyeX*eyeX+d*d-r*r;
    const disc=b*b-a*c;
    if(disc < -1e-10*a*r*r) return {status:'miss'};
    if(disc <= 1e-10*a*r*r) return {status:'grazing'};
    const t=(-b-Math.sqrt(disc))/a;
    if(t<=0) return {status:'miss'};
    const mx=eyeX+t*dx, my=-d+t*dy, mz=e+t*dz;
    if(mz<=0 || mz>h) return {status:'height'};
    if(dz>=-1e-9) return {status:'horizon'};
    const nx=mx/r, ny=my/r, dot=dx*nx+dy*ny;
    if(dot>=0) return {status:'grazing'};
    const travel=-mz/dz;
    const p=[mx+travel*(dx-2*dot*nx),my+travel*(dy-2*dot*ny)];
    return {status:onPaper(p)?'ok':'paper',p,wall:[mx,my,mz]};
  }
  // Independent forward solver. The side normal has no vertical component.
  // Minimize the sum of horizontal path lengths over BOTH visible wall arcs;
  // the common elevation slope then locates the reflection height.
  function forward(p,g,eyeX=0) {
    const r=g.radius, d=g.distance, e=g.eye;
    const dp=Math.hypot(...p), de=Math.hypot(eyeX,d);
    if(dp<=r || de<=r) return null;
    const oe=Math.atan2(eyeX,d);
    const op=oe+Math.atan2(Math.sin(Math.atan2(p[0],-p[1])-oe),Math.cos(Math.atan2(p[0],-p[1])-oe));
    let lo=Math.max(oe-Math.acos(r/de),op-Math.acos(r/dp));
    let hi=Math.min(oe+Math.acos(r/de),op+Math.acos(r/dp));
    if(hi<=lo) return null;
    function derivative(angle) {
      const nx=Math.sin(angle), ny=-Math.cos(angle);
      const x=r*nx,y=r*ny, a=Math.hypot(x-p[0],y-p[1]), b=Math.hypot(x-eyeX,y+d);
      return ((x-p[0])/a+(x-eyeX)/b)*(-ny)+((y-p[1])/a+(y+d)/b)*nx;
    }
    if(derivative(lo)>1e-10 || derivative(hi)<-1e-10) return null;
    for(let i=0;i<45;i++) {
      const mid=(lo+hi)/2;
      if(derivative(mid)<0) lo=mid; else hi=mid;
    }
    const phi=(lo+hi)/2, x=r*Math.sin(phi), y=-r*Math.cos(phi);
    const a=Math.hypot(x-p[0],y-p[1]), b=Math.hypot(x-eyeX,y+d);
    const wallZ=e*a/(a+b);
    if(wallZ<=0 || wallZ>g.height) return null;
    const t=(d-r)/(d+y);
    return [eyeX+(x-eyeX)*t,e+(wallZ-e)*t];
  }
  function plane(col,row,g) {
    const unit=g.radius*1.6/width;
    return [(col-width/2)*unit, g.radius*0.22+(rows-row)*unit];
  }
  function pixel(x,z,g) {
    const unit=g.radius*1.6/width;
    return [x/unit+width/2, rows-(z-g.radius*0.22)/unit];
  }
  function mesh(g) {
    const hits=Array.from({length:rows+1},(_,j)=>Array.from({length:width+1},(_,i)=>trace(...plane(i,j,g),g)));
    return Array.from({length:rows*width},(_,k)=>{
      const j=Math.floor(k/width), i=k%width;
      const quad=[hits[j][i],hits[j][i+1],hits[j+1][i+1],hits[j+1][i]];
      const invalid=quad.find(hit=>hit.status!=='ok');
      if(invalid) return {status:invalid.status};
      return {status:'ok',corners:quad.map(hit=>hit.p)};
    });
  }
  return {cx,cy,width,rows,clamp,trace,forward,plane,pixel,mesh};
})();
if(typeof module==='object') module.exports=Optics;
