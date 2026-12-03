const A = [39,30], B = [61,30];
function witness(a,b,c) {
  const dx=b[0]-a[0], dy=b[1]-a[1];
  const span=Math.hypot(dx,dy);
  if(span < 0.2) return {axis:'coincident'};
  const signed=((c[1]-a[1])*dx-(c[0]-a[0])*dy)/span;
  const dir=[(a[0]+b[0])/2-c[0],(a[1]+b[1])/2-c[1]];
  const xs=[a,b].map(p=>{
    const u=p[0]-c[0],v=p[1]-c[1];
    return (-u*dir[1]+v*dir[0])/(u*dir[0]+v*dir[1]);
  });
  return {axis:Math.abs(signed)<=1.2?'neutral':Math.sign(signed), projected:xs};
}
for (const [name,a,b,c] of [
  ['master',A,B,[50,57]],['same',A,B,[41,52]],['cross',A,B,[50,4]],
  ['neutral',A,B,[22,30]],['actor exchange',B,A,[50,57]],['overlap',A,A,[50,57]],
  ['aim undefined',A,B,[50,30]]
]) console.log(name, JSON.stringify(witness(a,b,c)));
