const test = require('node:test');
const assert = require('node:assert/strict');
const G = require('../geometry.js');
const P = require('../print.js');

function distanceToLine(p, a, b) {
  const dx=b[0]-a[0], dy=b[1]-a[1], square=dx*dx+dy*dy;
  const t=square ? Math.max(0, Math.min(1, ((p.x-a[0])*dx+(p.y-a[1])*dy)/square)) : 0;
  return Math.hypot(p.x-a[0]-t*dx,p.y-a[1]-t*dy);
}
function readCenterline(svg) {
  // Read the base cable actually serialized to SVG, separate its subpaths.
  const path=svg.match(/<g fill="none" stroke-linejoin="round" stroke-linecap="butt"><path d="([^"]*)"/)[1];
  return path.split('M').slice(1).map(run => run.split('L').map(pt => pt.split(' ').map(Number)));
}
function positionOnCurve(arc, analysis) {
  const {segments,total}=analysis;
  const s=((arc%total)+total)%total;
  const seg=segments.find(part=>s<=part.end);
  const t=(s-seg.start)/seg.length;
  return {x:seg.a.x+t*seg.dx,y:seg.a.y+t*seg.dy};
}
function checkOverstrands(state) {
  const {artwork,analysis}=P.render(state);
  const paths=readCenterline(artwork), samples=[];
  for(const h of analysis.hits) {
    // Probe both sides of the upper branch. A stray line touching the exact
    // intersection cannot stand in for its continuous upper strand.
    const halfWindow=Math.min(1,h.depth/4);
    for(const shift of [-halfWindow,0,halfWindow]) {
      const expected=positionOnCurve(h.over+shift,analysis);
      let closest=Infinity;
      for(const path of paths) for(let i=1;i<path.length;i++) closest=Math.min(closest,distanceToLine(expected,path[i-1],path[i]));
      samples.push(closest);
    }
  }
  return Math.max(...samples);
}
test('Former 64°/68° Trefoil view preserves upper branches while blocking unreadably thin export',()=>{
  const error=checkOverstrands({...P.defaults,azimuth:64,tilt:68});
  assert.ok(error<.012,'missing over-strand, distance '+error);
  assert.ok(P.render({...P.defaults,azimuth:64,tilt:68}).analysis.issues.includes('insufficient print clearance'));
});
test('all 144 specimen/preset/layout/reflection/gap combinations preserve every serialized upper branch',()=>{
  for(const [view,[azimuth,tilt]] of Object.entries(P.presets)) for(const spec of G.specs)
    for(const mirror of [false,true]) for(const layout of ['captioned','open']) for(const gap of [1,5,12]) {
      const state={...P.defaults,specimen:spec.id,azimuth,tilt,layout,gap,mirror};
      const result=P.render(state);
      assert.deepEqual(result.analysis.issues,[],spec.id+' '+view+' must produce a usable print');
      assert.ok(checkOverstrands(state)<.012,JSON.stringify(state));
      const metadata=JSON.parse(result.artwork.match(/<metadata>(.*?)<\/metadata>/)[1]);
      assert.ok(metadata.printedGapMm<=gap*.3+.001);
      // A genuine underpass must have no ink along its own tangent at the intersection.
      const paths=readCenterline(result.artwork);
      for(const h of result.analysis.hits) {
        const a=positionOnCurve(h.under-.02,result.analysis);
        const b=positionOnCurve(h.under+.02,result.analysis);
        for(const path of paths) for(let i=1;i<path.length;i++) {
          const p=path[i-1],q=path[i];
          if(distanceToLine(h,p,q)>.012) continue;
          const dx=q[0]-p[0],dy=q[1]-p[1];
          if(Math.hypot(dx,dy)<.03) continue;
          const sine=Math.abs(dx*(b.y-a.y)-dy*(b.x-a.x))/(Math.hypot(dx,dy)*Math.hypot(b.x-a.x,b.y-a.y));
          assert.ok(sine>h.sin*.85,'lower strand survived its own gap in '+spec.id+' '+view);
        }
      }
    }
});
