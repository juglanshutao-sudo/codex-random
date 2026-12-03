/* Pure spherical geometry. All public angles use degrees, longitude positive east. */
const Sphere = (() => {
  const rad = Math.PI / 180;
  const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
  const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
  const norm = a => Math.hypot(...a);
  const scale = (a, k) => a.map(v => v*k);
  const add = (a, b) => a.map((v, i) => v + b[i]);
  const unit = a => scale(a, 1/norm(a));
  const wrap = longitude => {
    const v=longitude%360;
    return v>=180 ? v-360 : v < -180 ? v+360 : v;
  };
  function vector(lat, lon) {
    if (Math.abs(lat) === 90) return [0, 0, Math.sign(lat)];
    const p = lat*rad, t = lon*rad;
    return [Math.cos(p)*Math.cos(t), Math.cos(p)*Math.sin(t), Math.sin(p)];
  }
  const coord = p => ({lat: Math.atan2(p[2], Math.hypot(p[0],p[1]))/rad, lon: wrap(Math.atan2(p[1],p[0])/rad)});
  const height = (p, g) => Math.atan2(dot(p,g), norm(cross(p,g)))/rad;
  function valid(n, lo, hi) {
    return typeof n === 'number' && Number.isFinite(n) && n >= lo && n <= hi;
  }
  function checkSight(s) {
    if (!s || !valid(s.lat,-90,90) || !valid(s.lon,-180,180) || !valid(s.h,-90,90)) throw Error('星卡数值超出范围');
  }
  function solve(a, b) {
    checkSight(a);
    checkSight(b);
    const u = vector(a.lat,a.lon), v = vector(b.lat,b.lon);
    // Decimal degree inputs on an equator/meridian admit exact angular tests.
    // Comparing decimal integers avoids rounding a tiny impossible gap to tangency.
    const decimals=[a.lat,a.lon,b.lat,b.lon,a.h,b.h,180].map(value=>{
      const [mantissa,exp='0']=String(value).split('e');
      const [whole,fraction='']=mantissa.split('.');
      return [BigInt(whole+fraction),Number(exp)-fraction.length];
    });
    const exponent=Math.min(...decimals.map(x=>x[1]));
    const [al,ao,bl,bo,ah,bh,half]=decimals.map(([m,e])=>m*(10n**BigInt(e-exponent)));
    const abs=x=>x<0n?-x:x;
    const dLon=abs(ao-bo);
    const delta=dLon>half?2n*half-dLon:dLon;
    let exact;
    if (al===0n && bl===0n) exact=delta;
    else if (2n*abs(al)===half) exact=half/2n-(al>0n?bl:-bl);
    else if (2n*abs(bl)===half) exact=half/2n-(bl>0n?al:-al);
    else if (delta===0n) exact=abs(al-bl);
    else if (delta===half) exact=half-abs(al+bl);
    // Convert the scaled integer via decimal notation, even for subnormal inputs.
    const exactSep=exact===undefined?undefined:Number(String(exact)+'e'+exponent);
    const axis = cross(u,v), sinSep = norm(axis);
    const sep = exactSep ?? Math.atan2(sinSep,dot(u,v))/rad;
    const result = (kind, points=[], margin=null) => ({kind, points, margin, sep});
    const lower = Math.abs(a.h-b.h), upper = 180-Math.abs(a.h+b.h);
    if (exact === 0n || exact === half) {
      const compatible = a.h === (exact === 0n ? b.h : -b.h);
      if (!compatible) return result('parallel');
      if (Math.abs(a.h) === 90) return result('one',[scale(u,Math.sign(a.h))]);
      return result('coincident');
    }
    if (exact !== undefined) {
      const lo = abs(ah-bh), hi = half-abs(ah+bh);
      const asDegree = value => Number(String(value)+'e'+exponent);
      // Reducing before conversion preserves distances from both 0° and 180°.
      const halfSine = angle => {
        let reduced = angle > half ? 2n*half-angle : angle;
        if (reduced < -half) reduced = -2n*half-reduced;
        return Math.sin(asDegree(reduced)*rad/2);
      };
      const sd = halfSine(2n*exact);
      const outside = exact < lo || exact > hi;
      const tangent = exact === lo || exact === hi;
      if (sd < 1e-7 && !tangent) return result(outside?'none':'uncertain');
      let n;
      if (al===0n && bl===0n) {
        let eastward=bo-ao;
        if(eastward>half) eastward-=2n*half;
        if(eastward< -half) eastward+=2n*half;
        n=[0,0,eastward>0n?1:-1];
      } else {
        const aPole=2n*abs(al)===half;
        const lon=(aPole?b.lon:a.lon)*rad;
        const east=[-Math.sin(lon),Math.cos(lon),0];
        let sign;
        if (aPole) sign=al>0n?1:-1;
        else if (2n*abs(bl)===half) sign=bl>0n?-1:1;
        else if (delta===0n) sign=bl>al?-1:1;
        else sign=al+bl>0n?-1:1;
        n=scale(east,sign);
      }
      const w=unit(cross(n,u));
      const s1=Math.sin(a.h*rad);
      // Orient tangent directly along the A circle's latitude plane. The
      // relevant side follows from whether B lies toward the positive w arc.
      if (tangent) {
        let direction;
        if (exact === lo) direction=bh>=ah?1:-1;
        else direction=ah+bh>=0n?1:-1;
        const p=add(scale(u,s1),scale(w,direction*Math.cos(a.h*rad)));
        return result('one',[unit(p)],0);
      }
      // Spherical Gram determinant in factored half-angle form. Tiny positive
      // and negative boundary gaps are converted only after decimal subtraction.
      const margin=4*halfSine(exact+lo)*halfSine(exact-lo)*
        halfSine(hi+exact)*halfSine(hi-exact)/(sd*sd);
      if (outside) return result('none',[],margin);
      if (!(margin>0)) return result('uncertain',[],margin);
      const flip=2n*exact>half;
      const nearD=flip?half-exact:exact;
      const nearH=flip?-bh:bh;
      const diff=2*halfSine(nearH-ah)*Math.cos(asDegree(nearH+ah)*rad/2);
      const y=(flip?-1:1)*(diff+2*halfSine(nearD)**2*s1)/sd;
      const mid=add(scale(u,s1),scale(w,y));
      const shift=scale(n,Math.sqrt(margin));
      return result('two',[unit(add(mid,shift)),unit(add(mid,scale(shift,-1)))],margin);
    }
    const gap=Math.min(sep-lower,upper-sep);
    const epsDeg=180*Number.EPSILON*16;
    if (gap < -epsDeg) return result('none');
    if (Math.abs(gap)<=epsDeg || sinSep<1e-7) return result('uncertain');
    const n=unit(axis),w=unit(cross(n,u));
    const s1=Math.sin(a.h*rad),s2=Math.sin(b.h*rad);
    const mid=add(scale(u,s1),scale(w,(s2-dot(u,v)*s1)/sinSep));
    const margin=1-dot(mid,mid);
    if (margin<=64*Number.EPSILON/sinSep) return result('uncertain',[],margin);
    const shift=scale(n,Math.sqrt(margin));
    return result('two',[unit(add(mid,shift)),unit(add(mid,scale(shift,-1)))],margin);
  }
  function projection(lat,lon) {
    const front = vector(lat,lon), east = [-Math.sin(lon*rad),Math.cos(lon*rad),0];
    const north = cross(front,east);
    return p => [dot(p,east),-dot(p,north),dot(p,front)];
  }
  function smallCircle(s,n=240) {
    const g=vector(s.lat,s.lon), u=unit(cross(g, Math.abs(g[2])<0.9 ? [0,0,1] : [1,0,0])), v=cross(g,u);
    const center=scale(g,Math.sin(s.h*rad)), radius=Math.cos(s.h*rad);
    return Array.from({length:n+1},(_,i)=>{
      const t=i*2*Math.PI/n;
      return add(center,add(scale(u,radius*Math.cos(t)),scale(v,radius*Math.sin(t))));
    });
  }
  const keep = (residual, tolerance) => Math.abs(residual) <= tolerance + 1e-10;
  return {rad, dot, cross, norm, unit, vector, coord, height, wrap, valid, checkSight, solve, projection, smallCircle, keep};
})();
if (typeof module !== 'undefined') module.exports=Sphere;
