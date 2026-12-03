const assert=require('node:assert/strict');
const O=require('../optics.js'),w=12,h=8,s=4;
function reference(pins,az,el) {
  const mask=[];
  for(let y=0;y<h*s;y++)for(let x=0;x<w*s;x++){
    const px=(x+.5)/s,py=(y+.5)/s; let hit=false;
    for(let i=0;i<pins.length;i++)if(pins[i]){
      const theta=(180-az)*Math.PI/180,l=pins[i]*.38/Math.tan(el*Math.PI/180);
      const dx=Math.cos(theta),dy=Math.sin(theta),ax=i%w+.5,ay=Math.floor(i/w)+.5;
      const along=Math.min(l,Math.max(0,(px-ax)*dx+(py-ay)*dy));
      if(Math.hypot(px-ax-dx*along,py-ay-dy*along)<=.35)hit=true;
    }
    mask.push(+hit);
  }
  return mask;
}
const pins=new Uint8Array(w*h);pins[54]=8;
const one=O.coverage(pins,0,45,w,h,s);
assert(Math.abs(O.projection(8,0,45)[0]+3.04)<1e-12);
const second=new Uint8Array(w*h);second[55]=8;
const two=O.coverage(second,0,45,w,h,s);
pins[55]=8;
const both=O.coverage(pins,0,45,w,h,s);
assert.deepEqual(both,one.map((v,i)=>v|two[i]));
const area=a=>a.reduce((x,y)=>x+y,0);
assert(area(both)<area(one)+area(two));
console.log('levels=8 az=0 el=45 length=3.04; coverage counts',area(one),area(two),area(both));
pins[13]=12;pins[88]=7;
for(const az of [0,32,125,180,270,311]) for(const el of [18,37,60])
  assert.deepEqual([...O.coverage(pins,az,el,w,h,s)],reference(pins,az,el));
console.log('18 clipped masks agree with independent sample-to-axis distance oracle.');
