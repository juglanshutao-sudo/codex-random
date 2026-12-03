const assert = require('node:assert/strict');
const {holes,relation,stitch,replay,ledger,moves,solve} = require('../engine.js');
// Independent audit using the number of endpoints of Q in the open interval P.
function paper(p,q){
  const inside=(x,y)=>y.filter(n=>pmin(x)<n && n<pmax(x)).length;
  const pmin=x=>Math.min(...x), pmax=x=>Math.max(...x);
  const seen=Math.max(inside(p,q),inside(q,p));
  return ['apart','cross','nest'][seen];
}
assert.deepEqual([[1,2],[1,3],[1,4]].map((p,i)=>relation(p,[[3,4],[2,4],[2,3]][i])),['apart','cross','nest']);
const finalBoards=new Set();
let positions=0,terms=0,mixed=0;
function oracle(path,free) {
  positions++;
  if (!free.length) {
    finalBoards.add(path.map(p=>p.join('')).sort().join('-'));
    const original=ledger(path);
    const expected={cross:0,nest:0,apart:0};
    path.forEach((p,j)=>path.slice(0,j).forEach(q=>expected[paper(p,q)]++));
    assert.deepEqual(original.score,expected);
    assert.equal(original.pairs.length,6);
    assert.deepEqual(ledger(path.map(p=>p.map(x=>9-x))).score,expected);
    if (original.pairs.some(r=>r.j===3&&r.kind==='cross')&&original.pairs.some(r=>r.j===3&&r.kind==='nest')) mixed++;
    terms++;
    return expected.cross-expected.nest;
  }
  let outcomes=[];
  for(let i=0;i<free.length;i++) for(let j=i+1;j<free.length;j++) {
    const pair=[free[i],free[j]];
    outcomes.push(oracle([...path,pair],free.filter(x=>!pair.includes(x))));
  }
  const value=(path.length%2 ? Math.min : Math.max)(...outcomes);
  const prediction=solve(path);
  assert.equal(prediction.margin,value);
  assert.equal(ledger(replay([...path,...prediction.line])).margin,value);
  return value;
}
assert.equal(oracle([],holes),0);
assert.equal(finalBoards.size,105);
assert.equal(terms,2520);
assert(mixed>0);
const tactics=[[[[1,2],[3,4]],[5,6],0],[[[1,2],[3,4]],[5,7],1],[[[1,2],[3,4]],[5,8],-1],[[[1,3]],[2,8],0],[[[1,3]],[4,5],1]];
for (const [history,move,expected] of tactics) {
  const after=stitch(history,move), solution=solve(after);
  assert.equal(solution.margin,expected);
  console.log(JSON.stringify({history,move,immediate:ledger(after).score,margin:expected,reply:solution.line}));
}
const two=replay([[4,1],[2,3]]);
assert.deepEqual(two,[[1,4],[2,3]]);
for (const invalid of [[4,5],[5,5],[0,9],['5',6],[1.5,7],null]) assert.throws(()=>stitch(two,invalid));
assert.throws(()=>stitch(replay([[1,2],[3,4],[5,6],[7,8]]),[2,4]));
assert.deepEqual(two,[[1,4],[2,3]]);
assert.deepEqual(moves(two),[[5,6],[5,7],[5,8],[6,7],[6,8],[7,8]]);
console.log(JSON.stringify({positions,orderedTerminals:terms,uniqueTerminals:finalBoards.size,terminalsWithMixedLastStitch:mixed,emptyMinimax:0,allAssertions:'pass'}));
