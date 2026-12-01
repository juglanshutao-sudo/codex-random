const assert = require('node:assert/strict');
const {path, position, play} = require('../engine.js');

// Independent oracle: union every same-color pair whose differences obey the
// axial unit-distance equation, and project connected components onto edges.
function reference(board, n, color) {
  const n2 = n*n, parent = Array.from({length:n2+2}, (_,i)=>i);
  function root(i) { while (parent[i] !== i) i=parent[i]; return i; }
  function join(a,b) { parent[root(a)] = root(b); }
  for (let a=0; a<n2; a++) {
    if (board[a] !== color) continue;
    const x=a%n, y=Math.floor(a/n), axis=color===1?y:x;
    if (axis===0) join(a,n2);
    if (axis===n-1) join(a,n2+1);
    for (let b=0; b<a; b++) {
      const dx=x-b%n, dy=y-Math.floor(b/n);
      if (board[b]===color && dx*dx+dx*dy+dy*dy===1) join(a,b);
    }
  }
  return root(n2) === root(n2+1);
}
const tally={boards:0, comparisons:0, fullExclusive:0, copper:0, mint:0};
for (let k=0; k<3**9; k++) {
  const board=Array.from({length:9},(_,i)=>Math.floor(k/3**i)%3);
  let winners=0;
  for (const color of [1,2]) {
    const chain=path(board,3,color), won=reference(board,3,color);
    assert.equal(chain.length>0,won);
    if (won) {
      winners++;
      tally[color===1?'copper':'mint']++;
      const axis=i=>color===1?Math.floor(i/3):i%3;
      assert.equal(axis(chain[0]),0);
      assert.equal(axis(chain.at(-1)),2);
      assert.equal(new Set(chain).size,chain.length);
      chain.forEach((i,j)=>{
        assert.equal(board[i],color);
        if (j) {
          const dx=i%3-chain[j-1]%3,dy=Math.floor(i/3)-Math.floor(chain[j-1]/3);
          assert.equal(dx*dx+dx*dy+dy*dy,1);
        }
      });
    }
    tally.comparisons++;
  }
  assert.ok(winners<=1);
  if (!board.includes(0)) { assert.equal(winners,1); tally.fullExclusive++; }
  tally.boards++;
}
let s=position(3);
s=play(s,4); s=play(s,'swap');
assert.deepEqual([s.board[4],s.owners,s.turn],[1,[1,0],2]);
s=play(s,0);
assert.deepEqual([s.board[0],s.owners[s.turn-1]],[2,1]);
assert.throws(()=>play(s,'swap'));
console.log(JSON.stringify({...tally, swapTrace:[4,'swap',0], status:'passed'},null,2));
