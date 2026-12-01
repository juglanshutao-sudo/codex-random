const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const K=require('../engine.js');
const checksum=s=>crypto.createHash('sha256').update(s).digest('hex');
const baseline=K.validate(K.presets[0]);
for (const [index,s] of K.presets.entries()) {
  assert.equal(K.render(s),K.render(JSON.parse(JSON.stringify(s))));
  const a=K.compile(s);
  const next=K.compile({...s,seed:(s.seed+1)%1000000});
  assert.notDeepEqual(a.tiles,next.tiles);
  const shapes=x=>x.tiles.map(({x,y,size,mark})=>[x,y,size,mark]);
  assert.deepEqual(shapes(a),shapes(next));
  const svg=K.render(s);
  assert.equal((svg.match(/inkscape:groupmode="layer"/g)||[]).length,4);
  console.log(s.title+': '+a.tiles.length+' leaves, SVG SHA256 '+checksum(svg));
}
const all={...baseline,axiom:'AAAA/AAAA',rules:{A:'AA/AA',B:'bb/bb',C:'cc/cc',D:'dd/dd'}};
for(let depth=0;depth<=4;depth++) {
  const c=K.compile({...all,depth});
  assert.equal(c.tiles.length,8*4**depth);
  const occupied=new Set(c.tiles.map(t=>t.x+','+t.y));
  assert.equal(occupied.size,c.tiles.length);
  assert(c.tiles.every(t=>t.size===1 && t.x>=0 && t.x<4*c.side && t.y>=0 && t.y<2*c.side));
  assert.equal(K.compile({...baseline,depth,axiom:'..../....'}).tiles.length,0);
}
const mixed=K.compile({...baseline,axiom:'aA../....',depth:2,rules:{...baseline.rules,A:'aA/aA'}});
assert.deepEqual([...new Set(mixed.tiles.map(t=>t.size))].sort(),[1,2,4]);
const occupied=new Set();
for(const t of mixed.tiles)for(let y=t.y;y<t.y+t.size;y++)for(let x=t.x;x<t.x+t.size;x++) {
  const key=x+','+y;assert(!occupied.has(key));occupied.add(key);
}
assert.equal(occupied.size,32);
for(const delta of [{format:'other'},{version:2},{title:' '},{title:'x\u0000y'},{rules:{...baseline.rules,A:'bb/b.'+'C'}},{axiom:'AAAA'},{depth:-1},{depth:5},{seed:NaN},{seed:1000000},{palette:'constructor'}])assert.throws(()=>K.validate({...baseline,...delta}));
assert(K.render({...baseline,title:'A < B & C'}).includes('A &lt; B &amp; C'));
console.log('Depths 0–4 tiled 8–2048 distinct integer cells. Mixed sizes 1, 2, 4 exactly covered 32. Void-only, changed seed, replay, invalid parameters and XML escaping passed.');
