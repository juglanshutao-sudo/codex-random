/* The observer, mirror polygon and image strip share an XY plane, normalized to R=1. */
(function (root) {
  const tau = 2 * Math.PI;
  function wrap(value, period) { return ((value % period) + period) % period; }
  function validate(n, diameter) {
    if (![8,12,16].includes(n) || !Number.isFinite(diameter) || diameter < 100 || diameter > 160)
      throw new RangeError('Use 8, 12 or 16 facets and a diameter of 100–160 mm.');
  }
  function dimensions(n, diameter) {
    validate(n,diameter);
    const strip = Math.PI * diameter, pitch = strip / n, apothem = diameter / 4;
    return {strip, pitch, apothem, facet: 2 * apothem * Math.tan(Math.PI/n), height: pitch * 2/3};
  }
  function solve(n, phase, observer = 0, offset = 0, bandOffset = 0) {
    const step = tau/n, apothem = .5, half = apothem*Math.tan(step/2);
    const sn=Math.sin(observer), cs=Math.cos(observer);
    const ex=3*sn, ey=3*cs;
    const dx=sn*(apothem-3)+offset*cs, dy=cs*(apothem-3)-offset*sn;
    let best = null;
    for (let i=0; i<n; i++) {
      const a=phase-i*step, nx=Math.sin(a), ny=Math.cos(a);
      const incoming = dx*nx+dy*ny;
      if (incoming>=-1e-12) continue;
      const t = (apothem-ex*nx-ey*ny)/incoming;
      const x=ex+t*dx, y=ey+t*dy;
      if(t<=0 || Math.abs(x*ny-y*nx)>half+1e-9) continue;
      if(best && best.t<=t+1e-12) continue; // A shared vertex belongs to the lowest indexed eligible facet.
      best={t,i,x,y,nx,ny,incoming};
    }
    if (!best) return null;
    const {i,x,y,nx,ny,incoming}=best;
    const rx=dx-2*incoming*nx, ry=dy-2*incoming*ny;
    const mag=rx*rx+ry*ry, dot=x*rx+y*ry;
    const ray=(-dot+Math.sqrt(dot*dot+mag*(1-x*x-y*y)))/mag;
    const sx=x+ray*rx, sy=y+ray*ry, theta=Math.atan2(sx,sy);
    const bandPhase = phase + bandOffset;
    const k=Math.floor((bandPhase-theta)/step+.5+1e-12);
    const local=(theta-bandPhase+k*step)/step;
    return {facet:i, cell:wrap(k,n), u:Math.min(1,Math.max(0,.5+local)), eye:[ex,ey], mirror:[x,y], strip:[sx,sy], normal:[nx,ny], incoming:[dx,dy], reflected:[rx,ry]};
  }
  const api={tau,wrap,dimensions,solve};
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  root.MirrorOptics=api;
})(globalThis);
