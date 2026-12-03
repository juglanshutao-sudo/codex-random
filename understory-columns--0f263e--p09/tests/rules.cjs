const assert=require('node:assert/strict'),fs=require('node:fs'),R=require('../engine.js'),L=require('../record.js'),S=require('../studies.js'),oracle=require('../evidence/oracle.json');
const pos=R.arrangement,to=s=>s.split('-').map(R.index),co=p=>p.map(R.coord),sorted=ms=>ms.map(m=>m.join('/')).sort();
let before=pos({C3:'FA',D4:'AF'}),after=R.step(before,R.index('C3'),R.index('E5'));
assert.equal(after[R.index('D4')],'F');assert.equal(after[R.index('E5')],'FAA');assert.equal(after.join('').length,before.join('').length);
assert.deepEqual(R.legal(pos({C3:'F',D4:'AA',A5:'F'}),'F'),[to('C3-E5')]);
const loop=pos({A3:'F',B4:'A',D4:'A',D2:'A',B2:'A'});
const variants=R.legal(loop,'F');
assert.deepEqual(sorted(variants.map(co)),sorted(['A3-C5-E3-C1-A3','A3-C1-E3-C5-A3'].map(p=>p.split('-'))));
assert.deepEqual(R.apply(loop,variants[0]),R.apply(loop,variants[1]));
assert.notDeepEqual(R.step(loop,...variants[0].slice(0,2)),R.step(loop,...variants[1].slice(0,2)));
assert.notEqual(R.key(pos({C3:'FAF'}),'F'),R.key(pos({C3:'FFA'}),'F'));
assert.notEqual(R.key(loop,'A'),R.key(loop,'F'));
const repetition={format:'understory/1',first:'F',columns:{E1:'F',A5:'A'},moves:Array(2).fill(['E1-D2','A5-B4','D2-E1','B4-A5']).flat()};
const rep=L.decode(repetition);
for(let n=0;n<=8;n++){
 const q=L.state(rep.start,rep.first,rep.moves.slice(0,n));assert.equal(R.result(q.b,q.s,q.seen),n===8?'draw':'');
}
assert.throws(()=>L.decode({...repetition,moves:[...repetition.moves,'E1-D2']}));
function forced(b,s,n){
 const ms=R.legal(b,s);
 if(!ms.length)return s==='A';
 if(!n)return false;
 const f=m=>forced(R.apply(b,m),R.other(s),n-1);
 return s==='F'?ms.some(f):ms.every(f);
}
for(const [i,p] of S.entries()){
 const b=pos(p.setup),ms=R.legal(b,'F'),q=oracle[i],wins=ms.filter(m=>forced(R.apply(b,m),'A',p.plies-1));
 assert.deepEqual(sorted(ms.map(co)),sorted(q.roots));assert.deepEqual(sorted(wins.map(co)),sorted(q.winning));assert(!forced(b,'F',p.plies-1));
 const seen=new Map([[R.key(b,'F'),1]]),move=R.choice(b,'F',seen,p.plies);assert(wins.some(m=>m.join()==move.join()));assert.equal(seen.size,1);
 console.log(p.name,ms.length+' root moves, '+wins.length+' force-win, '+p.plies+' plies to mate');
}
const sample=L.decode(require('../evidence/first-match.json')),q=L.state(sample.start,sample.first,sample.moves);
assert(R.result(q.b,q.s,q.seen));assert.deepEqual(L.decode(L.encode(sample)),sample);
for(const f of q.frames)assert.equal(f.b.join('').length,10);
assert.throws(()=>L.decode({...repetition,moves:['E1-Z0']}));
console.log('PASS release, single-disc capture, mandatory chain, same endpoint/different route, repeated-column restriction, draw and illegal records; sample '+sample.moves.length+' turns → '+R.result(q.b,q.s,q.seen));
