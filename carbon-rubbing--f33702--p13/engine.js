/* Fixed sheet-space, seeded relief and granular graphite. No DOM dependency. */
'use strict';
const Rubbing = (() => {
  const W = 800, H = 520;
  const plates = [
    {id:'valve', name:'Scallop valve', kind:'Marine', number:'01', seed:1847},
    {id:'frond', name:'Lanceolate leaf', kind:'Botanical', number:'02', seed:3081},
    {id:'whorl', name:'Chambered coil', kind:'Fossil', number:'03', seed:7362}
  ];
  const clamp = (v,min=0,max=1) => Math.max(min, Math.min(max,v));
  const TAU = 2 * Math.PI;
  function hash(x,y,seed) {
    let n = Math.imul(x+13,0x1a89b) ^ Math.imul(y+71,0x312d7) ^ Math.imul(seed+9,0x6a37);
    n = Math.imul(n ^ n >>> 16, 0x45d9f3b);
    n = Math.imul(n ^ n >>> 16, 0x45d9f3b);
    return ((n ^ n >>> 16) >>> 0) / 4294967296;
  }
  function hill(value) {return Math.pow(0.5 + 0.5 * Math.cos(value),3);}
  function relief(id,x,y,seed) {
    const shift = .018 * Math.sin(seed);
    const xx = (x-.5)*1.54, yy = y-.50;
    const twist = .16 + .07*Math.cos(seed);
    const X=xx*Math.cos(twist)-yy*Math.sin(twist), Y=xx*Math.sin(twist)+yy*Math.cos(twist);
    if (id==='valve') {
      const sy=.34-Y, sx=X+shift, a=Math.atan2(sx,sy), r=Math.hypot(sx,sy);
      const phase=(31+seed%5)*a+0.32*Math.sin(5*a)+0.38*r*Math.sin(9*a);
      const edge=.70-.20*a*a+.012*Math.cos(phase)+shift*Math.sin(3*a);
      let h=0;
      if(Math.abs(a)<1.26 && r<edge) {
        const lip=clamp((edge-r)*140)*clamp((1.26-Math.abs(a))*85);
        const growth=0.5+0.5*Math.cos(108*r+2.8*Math.sin(2*a)+.4*Math.sin(phase));
        const ribs=hill(phase);
        h=lip*(.14+.48*ribs+.10*hill(phase*2+.5)+.115*Math.pow(growth,5)+.09*clamp((r/edge-.92)*13));
      }
      const ear=1-Math.max(Math.abs(sx)/.18,Math.abs(Y-.315)/(.047+sy*.16));
      if(ear>0 && Y>.265 && Y<.36) h=Math.max(h,clamp(ear*20)*(.24+.17*hill(350*Y+5*sx)));
      return h;
    }
    if(id==='frond') {
      // A tapered, toothed blade with a curved central vein and pinnate venation.
      const u=(X+.53)/1.06, axis=.18-.40*u+.06*Math.sin(4*u);
      const d=Y-axis;
      if(u<0 || u>1) return 0;
      const stem=Math.exp(-Math.pow(d/.008,2))*.83;
      if(u<.115) return stem;
      const v=(u-.115)/.885, width=.205*Math.pow(Math.sin(Math.PI*v),.81)*(1+.035*Math.sin(96*v));
      const rel=Math.abs(d)/Math.max(.00001,width);
      if(rel>1) return stem;
      const veins=9*v-1.35*rel-.31*rel*rel+shift*6;
      return Math.max(stem,clamp((1-rel)*40)*(.16+.49*hill(TAU*veins)+.18*hill(TAU*(veins*3+rel*2))+.26*Math.exp(-Math.pow((rel-.96)/.028,2))));
    }
    // A spiralling chamber wall, widening apertures and interrupted growth ribs.
    const cx=X+.025, cy=Y-.015, r=Math.hypot(cx,cy);
    const angle=(Math.atan2(cy,cx)+TAU)%TAU;
    const edge=.36*Math.exp(.052*(angle-Math.PI))*(1+.012*Math.cos(27*angle));
    if(r>edge || r<.006) return 0;
    const lap=Math.log(edge/r)/.455, frac=lap-Math.floor(lap);
    const wall=Math.pow(1-frac,6)+Math.pow(frac,7);
    const chamber=hill((29+seed%6)*angle+6.2*frac+2*Math.sin(5*frac));
    return clamp((edge-r)*110)*(.13+.41*wall+.32*chamber+.12*hill(94*angle+7*frac)+.11*Math.sin(Math.PI*frac));
  }
  function createSheet(id,seed,w=W,h=H,heightFn=null) {
    const size=w*h;
    const height=new Float32Array(size), tooth=new Uint8Array(size), ink=new Uint16Array(size);
    const gx=new Float32Array(size), gy=new Float32Array(size);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const i=y*w+x;
      height[i]=heightFn?heightFn(x,y):relief(id,x/w,y/h,seed);
      tooth[i]=Math.floor(255*(.82*hash(x,y,seed)+.18*hash(x>>2,y>>1,seed+5)));
    }
    for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){
      const i=y*w+x; gx[i]=(height[i+1]-height[i-1])*w*.019; gy[i]=(height[i+w]-height[i-w])*h*.029;
    }
    return {w,h,id,seed,height,tooth,gx,gy,ink};
  }
  function stamp(sheet,x,y,dx,dy,radius,pressure,strength) {
    const {w,h,height,tooth,gx,gy,ink}=sheet;
    const r=radius*(.75+.35*pressure), r2=r*r;
    const y0=Math.max(0,Math.floor(y-r)),y1=Math.min(h-1,Math.ceil(y+r));
    for(let j=y0;j<=y1;j++){
      const v=j-y,half=Math.sqrt(Math.max(0,r2-v*v));
      const left=Math.max(0,Math.ceil(x-half)),right=Math.min(w-1,Math.floor(x+half));
      for(let k=left;k<=right;k++){
        const u=k-x, norm=(u*u+v*v)/r2, i=j*w+k;
        const uphill=clamp(.50+.40*(gx[i]*dx+gy[i]*dy),.06,1.5);
        const contact=.014+.025*pressure+height[i]*(.42+1.15*uphill);
        const grain=clamp((tooth[i]/255-.36+pressure*.25)*2.4,.018,1.6);
        const add=strength*(1-norm)*contact*grain*pressure;
        ink[i]=Math.min(65535,ink[i]+Math.round((65535-ink[i])*Math.min(add,.80)));
      }
    }
  }
  function segment(sheet,a,b,width) {
    const {w,h}=sheet, x=a[0]*(w-1)/1000, y=a[1]*(h-1)/1000;
    const vx=(b[0]-a[0])*(w-1)/1000,vy=(b[1]-a[1])*(h-1)/1000,d=Math.hypot(vx,vy);
    if(d<.001) return;
    const radius=width*w/1000,n=Math.max(1,Math.ceil(d/Math.max(2,radius*.35)));
    for(let j=0;j<n;j++){
      const t=(j+.5)/n, p=(a[2]+(b[2]-a[2])*t)/1000;
      stamp(sheet,x+t*vx,y+t*vy,vx/d,vy/d,radius,p,d/n/radius*.61);
    }
  }
  function dab(sheet,point,width) {
    stamp(sheet,point[0]*(sheet.w-1)/1000,point[1]*(sheet.h-1)/1000,0,0,width*sheet.w/1000,point[2]/1000,.24);
  }
  function applyStroke(sheet,stroke) {
    const pts=stroke.points;
    dab(sheet,pts[0],stroke.width);
    for(let i=1;i<pts.length;i++) segment(sheet,pts[i-1],pts[i],stroke.width);
  }
  function pixels(sheet,target) {
    const output=target||new Uint8ClampedArray(sheet.w*sheet.h*4);
    for(let i=0;i<sheet.ink.length;i++){
      const noise=(sheet.tooth[i]-128)*.044, pigment=sheet.ink[i]/65535;
      output[4*i]=244+noise-pigment*204;
      output[4*i+1]=240+noise-pigment*201;
      output[4*i+2]=220+noise-pigment*184;
      output[4*i+3]=255;
    }
    return output;
  }
  function blank(plate='valve',seed=1847){return {format:'carbon-rubbing/1',plate,seed,strokes:[]};}
  function demo() {
    const recipe=blank();
    for(let pass=0;pass<2;pass++)for(let row=0;row<17;row++){
      const y=118+row*43+pass*16, margin=115+Math.round(80*hash(row,pass,17));
      const points=[];
      for(let j=0;j<=8;j++){
        const q=j/8,x=margin+(1000-2*margin)*q;
        const jy=(hash(row,j,pass+9)-.5)*18;
        points.push([Math.round(x), Math.round(y+(q-.5)*(pass? -111:132)+jy),Math.round(640+160*Math.sin(q*Math.PI)+72*hash(row,j,741))]);
      }
      if((row+pass)%2) points.reverse();
      recipe.strokes.push({width:30,points});
    }
    return recipe;
  }
  function validate(o) {
    const int=(n,lo,hi)=>Number.isInteger(n)&&n>=lo&&n<=hi;
    if(!o||o.format!=='carbon-rubbing/1'||!plates.some(p=>p.id===o.plate)||!int(o.seed,0,999999)||!Array.isArray(o.strokes)||o.strokes.length>300) throw Error('Unknown recipe or invalid sheet.');
    let points=0, travel=0;
    for(const s of o.strokes){
      if(!s||!int(s.width,8,48)||!Array.isArray(s.points)||s.points.length<1||s.points.length>4096)throw Error('Invalid stroke.');
      points+=s.points.length;
      if(points>30000)throw Error('Recipe exceeds the point limit.');
      for(let j=0;j<s.points.length;j++) {
        const p=s.points[j];
        if(!Array.isArray(p)||p.length!==3||!p.every(v=>int(v,0,1000)))throw Error('Invalid stroke coordinate or pressure.');
        if(j)travel+=Math.hypot(p[0]-s.points[j-1][0],p[1]-s.points[j-1][1])*s.width;
      }
      if(travel>8500000) throw Error('Recipe exceeds the drawing limit.');
    }
    return {format:o.format,plate:o.plate,seed:o.seed,strokes:o.strokes.map(s=>({width:s.width,points:s.points.map(p=>[...p])}))};
  }
  function render(recipe,w=W,h=H) {
    const sheet=createSheet(recipe.plate,recipe.seed,w,h);
    for(const s of recipe.strokes)applyStroke(sheet,s);
    return sheet;
  }
  return {W,H,plates,createSheet,render,applyStroke,segment,dab,pixels,blank,demo,validate,hash};
})();
if(typeof module!=='undefined') module.exports=Rubbing;
