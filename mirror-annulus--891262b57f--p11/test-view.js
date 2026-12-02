'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const O=require('./optics.js'), fs=require('node:fs'),path=require('node:path');
const doc=JSON.parse(fs.readFileSync(path.join(__dirname,'evidence/v1/coast-mail.json')));
const g=doc.geometry;
test('laterally displaced return rays meet actual signed SVG cells independently of the paper-to-eye solver',()=>{
  const svg=fs.readFileSync(path.join(__dirname,'evidence/v1/coast-mail.svg'),'utf8');
  const group=svg.split('<g id="paper-ink">')[1].split('</g>')[0];
  const coords=[...group.matchAll(/M([^Z]+)Z/g)].map(match=>match[1].split('L').map(pair=>{
    const [x,y]=pair.split(' ').map(Number);
    return [x-O.cx,O.cy-y];
  }));
  assert.equal(coords.length,566);
  for(const shift of [-30,-10,0,10,30]){
    let compared=0;
    for(const quad of coords){
      const p=quad.reduce((v,q)=>[v[0]+q[0]/4,v[1]+q[1]/4],[0,0]);
      const uv=O.forward(p,g,shift);
      assert.ok(uv);
      const hit=O.trace(...uv,g,shift);
      assert.equal(hit.status,'ok');
      assert.ok(Math.hypot(p[0]-hit.p[0],p[1]-hit.p[1])<1e-7);
      compared++;
    }
    assert.equal(compared,566);
  }
});
