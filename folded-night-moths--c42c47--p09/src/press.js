/* The grid is expressed in fold coordinates. Each pair owns an integer ink budget. */
(function(root) {
  function hash(x,y,seed) {
    let n=Math.imul(x+97,0x45d9f3b)^Math.imul(y+149,0x27d4eb2d)^Math.imul(seed,0x165667b1);
    n=Math.imul(n^(n>>>16),0x85ebca6b); return ((n^(n>>>13))>>>0)/4294967296;
  }
  function noise(x,y,seed) {
    const i=Math.floor(x),j=Math.floor(y);
    let a=x-i,b=y-j; a=a*a*(3-2*a);b=b*b*(3-2*b);
    return ((1-a)*hash(i,j,seed)+a*hash(i+1,j,seed))*(1-b)+((1-a)*hash(i,j+1,seed)+a*hash(i+1,j+1,seed))*b;
  }
  function pair(amount,pressure,tooth) {
    const p=Math.max(0,Math.min(1,pressure));
    const contact=Math.max(0,Math.min(1,(tooth+p*.63-.57)*3));
    const taken=Math.round(amount*p*(.32+.30*tooth)*contact);
    return [amount-taken,taken];
  }
  function render(dots,pressure,seed,w=360,h=240) {
    const field=new Uint16Array(w*h),mid=w/2;
    for(let j=0;j<h;j++) for(let i=0;i<mid;i++) {
      const u=(mid-i-.5)/mid,v=(j+.5)/h; let mass=0;
      for(const [k,d] of dots.entries()){
        const s=seed+k*71,dx=(u-d[0])/.23,dy=(v-d[1])/.137;
        const r=Math.hypot(dx,dy),a=Math.atan2(dy,dx);
        const warp=.86+.21*Math.cos(3*a+s)+.18*Math.sin(5*a+s*.47)+.42*(noise(u*12,v*18,s)-.5)+.17*(noise(u*48,v*44,s+8)-.5);
        const inside=Math.min(1,Math.max(0,(warp-r)*7));
        mass+=inside*(.29+.48*noise(u*13,v*13,s+5)+.22*Math.exp(-Math.abs(r-warp+.12)*14));
      }
      const amount=Math.round(4095*Math.min(1,mass));
      const tooth=.44*noise(u*13,v*16,seed+2)+.30*noise(u*44,v*70,seed+4)+.26*hash(i,j,seed);
      const [left,right]=pair(amount,pressure,tooth);
      field[j*w+i]=left;field[j*w+w-1-i]=right;
    }
    return field;
  }
  function toSheet(u,v,angle,w,h) {
    const a=angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
    return [w/2+c*u-s*v,h/2+s*u+c*v];
  }
  function fromSheet(x,y,angle,w,h) {
    return toSheet(x-w/2,y-h/2,-angle,0,0);
  }
  const api={hash,noise,pair,render,toSheet,fromSheet};
  if(typeof module==='object'&&module.exports)module.exports=api; else root.Press=api;
})(globalThis);
