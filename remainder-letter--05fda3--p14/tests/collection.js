const assert = require('node:assert/strict');
const {solve,read,fits,lineate}=require('../engine.js');
const books=require('../letters.js');
for(const d of books) {
  assert.ok(Array.from(d.source).length>=22 && Array.from(d.source).length<=36);
  const variants = new Set();
  for(const r of d.readings){
    const a=r.a.join(''), b=r.b.join('');
    assert.ok(fits(a,r.pa.join('')) && fits(b,r.pb.join('')));
    assert.deepEqual(r.a.map(x=>x.length),r.pa.map(x=>x.length));
    assert.deepEqual(r.b.map(x=>x.length),r.pb.map(x=>x.length));
    const exact=solve(d.source,a,b), visible=solve(d.source,r.pa.join(''),r.pb.join(''));
    assert.ok(exact.count>0n);
    const s=read(d.source,exact.witness);
    assert.deepEqual(s.map(xs=>xs.map(x=>x.text).join('')),[a,b]);
    assert.equal(s.flat().sort((x,y)=>x.index-y.index).map(x=>x.text).join(''),d.source);
    variants.add(a+' / '+b);
    console.log(d.name,r.name,'字位',d.source.length,'题签地址解',visible.count.toString(),'\n  '+r.a.join('／')+' | '+r.b.join('／'));
  }
  assert.equal(variants.size,2);
}
assert.equal(solve('人人人','□','□□').count,3n);
assert.equal(solve('abc','ab','d').count,0n);
const repeated = books[1], r=repeated.readings[0];
const witness=solve(repeated.source,r.a.join(''),r.b.join('')).witness;
const p=repeated.source.indexOf('夜');
const swapped=witness.slice();
[swapped[p],swapped[p+1]]=[swapped[p+1],swapped[p]];
assert.notDeepEqual(swapped,witness);
assert.deepEqual(read(repeated.source,swapped).map(xs=>xs.map(x=>x.text).join('')),[r.a.join(''),r.b.join('')]);
assert.equal(solve(repeated.source,r.pa.join(''),r.pb.join(''),swapped).cost,0);
const rows=lineate(read('你走。我留。',[true,true,true,false,false,false])[0],new Set([0]));
assert.deepEqual(rows.map(xs=>xs.map(x=>x.text).join('')),['你','走。']);
console.log('重复地址交换、通配符、无解及自由断行均通过。');
