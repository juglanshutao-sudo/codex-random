const F=require(process.argv[2]+'/engine.js');
const assert=require('node:assert/strict');
const schadd=F.position(['b2','f4','h4'],['d2','e2','g2','g4','i4','c4']);
function line(board,src,dst,mode,chain=null) {
  return F.moves(board,1,chain).find(m=>F.name(m.from)===src&&F.name(m.to)===dst&&m.mode===mode);
}
assert.deepEqual(line(schadd,'b2','c2','A').taken.map(F.name),['d2','e2']);
assert.deepEqual(line(schadd,'f4','e4','W').taken.map(F.name),['g4']);
const trapped=F.position(['a5'],['a4','b4','b5']);
assert.deepEqual(F.moves(trapped,1),[]);
const corner=F.position(['b4'],['c3','d2','e1']);
assert.deepEqual(line(corner,'b4','a5','W').taken.map(F.name),['c3','d2','e1']);
const weak=F.position(['b5'],['c4','d3']);
assert.equal(F.moves(weak,1).filter(m=>F.name(m.from)==='b5').every(m=>['a5','c5','b4'].includes(F.name(m.to))),true);
const geometry=new Set(F.links.flatMap((edges,i)=>edges.map(x=>[i,x.to].sort((l,r)=>l-r).join(','))));
assert.equal(geometry.size,108);
console.log('Schadd Fig 3 partial diagram: approach takes d2/e2, gap preserves g2; withdrawal takes g4, own h4 preserves i4.');
console.log('Boundary checks passed: 108 undirected links; northwestern corner immobilization; b4 to a5 diagonal withdrawal through the e1 board edge; b5 has no diagonal.');
