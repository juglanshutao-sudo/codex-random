/* Ripple Lantern, forward refraction onto a planar receiver. */
"use strict";
const Optics = (() => {
  const W = 3, H = 2, ETA = 1 / 1.333, TAU = 2 * Math.PI;
  const initial = () => ({
    format: "ripple-lantern/2", seed: 4817, time: 2.4, angle: 18, strength: 0.76,
    palette: "Estuary", sources: [{x:0.28,y:0.42},{x:0.74,y:0.28},{x:0.62,y:0.78}]
  });
  const palettes = {
    Estuary: [[12,43,48],[20,65,68],[39,97,94],[86,136,124],[161,177,137],[245,215,153],[255,244,207]],
    Cyanotype: [[10,20,50],[15,42,85],[26,65,113],[58,106,154],[105,156,189],[179,208,214],[245,244,226]],
    Ember: [[41,22,34],[74,31,40],[117,52,47],[163,85,57],[212,132,77],[252,185,112],[255,234,190]]
  };
  const levels = [0,0.34,0.69,1.0,1.5,2.65,5.8];
  function check(input) {
    const num = (n,lo,hi) => Number.isFinite(n) && n >= lo && n <= hi;
    if (!input || !["ripple-lantern/1","ripple-lantern/2"].includes(input.format) ||
      !Number.isInteger(input.seed) || !num(input.seed,0,999999) ||
      !num(input.time,0,120) || !num(input.angle,-50,50) || !num(input.strength,0,1) ||
      typeof input.palette !== "string" || !Object.hasOwn(palettes,input.palette) || !Array.isArray(input.sources) || input.sources.length > 8 ||
      !input.sources.every(p => p && num(p.x,0,1) && num(p.y,0,1))) {
      throw Error("Choose a valid Ripple Lantern recipe (up to eight wave sources).");
    }
    const {format,seed,time,angle,strength,palette,sources} = input;
    return {format,seed,time,angle,strength,palette,sources:sources.map(({x,y})=>({x,y}))};
  }
  function waves(state) {
    let seed = state.seed + 0x9e3779b9;
    function rand() {
      seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    }
    return state.sources.map(p => ({
      cx:p.x*W, cy:p.y*H, k:23+10*rand(), phase:TAU*rand()-state.time*(0.75+0.5*rand()),
      amp:state.strength*(0.016+0.011*rand()), shape:0.70+0.72*rand()
    }));
  }
  // Smooth periodic chord distance instead of a discontinuous nearest-image radius.
  function sample(x,y,terms) {
    let height=0, dx=0, dy=0;
    for (const w of terms) {
      const u=Math.PI*(x-w.cx)/W, v=Math.PI*(y-w.cy)/H;
      const a=W/Math.PI*Math.sin(u), b=H/Math.PI*Math.sin(v);
      const r=Math.sqrt(0.014+a*a+w.shape*b*b);
      const phase=w.k*r+w.phase;
      const k=w.amp*w.k*Math.cos(phase)/r;
      height+=w.amp*Math.sin(phase);
      dx+=k*a*Math.cos(u);
      dy+=k*w.shape*b*Math.cos(v);
    }
    return [height,dx,dy];
  }
  function project(x,y,surface,light) {
    const [height,dx,dy]=surface;
    const inv=1/Math.sqrt(1+dx*dx+dy*dy), nx=-dx*inv, ny=-dy*inv, nz=inv;
    const dot=light[0]*nx+light[1]*nz;
    const factor=ETA*dot+Math.sqrt(1-ETA*ETA*(1-dot*dot));
    const tx=ETA*light[0]-factor*nx, ty=-factor*ny, tz=ETA*light[1]-factor*nz;
    const travel=(-0.72-height)/tz;
    return [x+tx*travel,y+ty*travel];
  }
  function field(state,width,height,quality=1) {
    const terms=waves(state), rad=state.angle*Math.PI/180, light=[Math.sin(rad),-Math.cos(rad)];
    const cols=Math.min(150,Math.max(24,Math.ceil(width/4))), rows=Math.round(cols*H/W);
    const pitch=cols+1, px=new Float64Array(pitch*(rows+1)), py=new Float64Array(px.length);
    for(let j=0;j<=rows;j++) for(let i=0;i<=cols;i++) {
      const x=W*i/cols,y=H*j/rows;
      const hit=project(x,y,sample(x,y,terms),light), k=j*pitch+i;
      px[k]=hit[0]*width/W; py[k]=hit[1]*height/H;
    }
    const fixedX=Math.ceil(quality*width/cols),fixedY=Math.ceil(quality*height/rows);
    const cellFlux=width*height/(cols*rows);
    const adaptive=state.format==="ripple-lantern/2";
    const edgeLength=(a,b)=>Math.hypot(px[a]-px[b],py[a]-py[b]);
    // Bound work for extreme stacked waves. The legacy format uses fixed strata.
    function strata(base,longest) {
      return Math.min(3*base,Math.max(base,Math.ceil(quality*longest-1e-8)));
    }
    const irradiance=new Float32Array(width*height);
    for(let j=0;j<rows;j++) for(let i=0;i<cols;i++) {
      const k=j*pitch+i, below=k+pitch, right=k+1, diagonal=below+1;
      let sx=fixedX,sy=fixedY;
      if(adaptive) {
        sx=strata(fixedX,Math.max(edgeLength(k,right),edgeLength(below,diagonal)));
        sy=strata(fixedY,Math.max(edgeLength(k,below),edgeLength(right,diagonal)));
      }
      const weight=cellFlux/(sx*sy);
      for(let v=0;v<sy;v++) {
        const t=(v+0.5)/sy;
        const leftX=px[k]+t*(px[below]-px[k]), leftY=py[k]+t*(py[below]-py[k]);
        const rightX=px[k+1]+t*(px[below+1]-px[k+1]),rightY=py[k+1]+t*(py[below+1]-py[k+1]);
        const stepX=(rightX-leftX)/sx,stepY=(rightY-leftY)/sx;
        for(let u=0;u<sx;u++) {
          let x=leftX+(u+0.5)*stepX-0.5,y=leftY+(u+0.5)*stepY-0.5;
          x-=width*Math.floor(x/width); y-=height*Math.floor(y/height);
          const ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy;
          const nextX=(ix+1)%width,iy0=iy*width,iy1=((iy+1)%height)*width;
          irradiance[iy0+ix]+=weight*(1-fx)*(1-fy); irradiance[iy0+nextX]+=weight*fx*(1-fy);
          irradiance[iy1+ix]+=weight*(1-fx)*fy; irradiance[iy1+nextX]+=weight*fx*fy;
        }
      }
    }
    return irradiance;
  }
  function tint(flux,palette) {
    const colors=palettes[palette], table=new Uint8ClampedArray(1024*4);
    for(let i=0;i<1024;i++) {
      const f=i/1023*levels.at(-1);
      let j=0;
      while(j<levels.length-2 && f>levels[j+1]) j++;
      const t=(f-levels[j])/(levels[j+1]-levels[j]);
      for(let c=0;c<3;c++) table[i*4+c]=colors[j][c]*(1-t)+colors[j+1][c]*t;
      table[i*4+3]=255;
    }
    const image=new Uint8ClampedArray(flux.length*4);
    const src=new Uint32Array(table.buffer), dst=new Uint32Array(image.buffer);
    for(let i=0;i<flux.length;i++) dst[i]=src[Math.min(1023,Math.round(flux[i]*1023/levels.at(-1)))];
    return image;
  }
  return {initial,check,palettes,waves,sample,project,field,tint};
})();
if(typeof module!=="undefined") module.exports=Optics;
