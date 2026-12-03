const assert=require('node:assert/strict'),P=require('./paper.js'),sum=a=>a.reduce((s,v)=>s+v,0);
const w=600,h=400,spots=[[.26,.33],[.33,.69]],rows=[];
for(const angle of [-12,0,12]){
 const wet=new Uint16Array(w*h);
 for(const [x,y] of spots)wet[Math.floor(y*h)*w+Math.floor(x*w)]=4095;
 for(const pressure of [0,.7,1]){
  const {field,received}=P.press(wet,w,h,angle,pressure,453);assert.equal(sum(field),sum(wet));
  const targets=spots.map(([u,v])=>{
   const x=Math.floor(u*w),y=Math.floor(v*h),degrees=angle*Math.PI/180;
   // Reflect independently through the vertical unit tangent (-sin(a),cos(a)).
   const dx=x+.5-w/2,dy=y+.5-h/2,t=-dx*Math.sin(degrees)+dy*Math.cos(degrees);
   const xx=Math.floor(w/2-2*t*Math.sin(degrees)-dx),yy=Math.floor(h/2+2*t*Math.cos(degrees)-dy);
   let total=0,cx=0,cy=0;
   for(let j=yy-1;j<=yy+1;j++)for(let i=xx-1;i<=xx+1;i++){const z=received[j*w+i];total+=z;cx+=z*(i+.5);cy+=z*(j+.5);}
   assert.equal(field[y*w+x]+total,4095);
   if(pressure){assert(total>0);assert(Math.hypot(cx/total-(w/2-2*t*Math.sin(degrees)-dx),cy/total-(h/2+2*t*Math.cos(degrees)-dy))<.01);}
   return {expected:[xx,yy],received:total,centroid:total?[cx/total,cy/total]:null};
  });rows.push({angle,pressure,targets,total:sum(field)});
 }
}
const wet=new Uint16Array(w*h);wet[0]=4095;
const border=P.press(wet,w,h,12,1,453);assert.equal(sum(border.field),4095);assert.equal(sum(border.received),0);
console.log(JSON.stringify({spots,size:[w,h],rows,unmatched_corner_remaining:border.field[0]},null,2));
