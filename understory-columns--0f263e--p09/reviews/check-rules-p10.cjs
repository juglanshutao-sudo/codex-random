// Independent coordinate-string implementation with orthogonal integer indices avoided.
const assert=require('node:assert/strict');
const R=require('../engine.js');
const letters='ABCDE', sides=['F','A'], dark=[];
for(let x=0;x<5;x++)for(let y=1;y<6;y++)if((x+y)%2)dark.push(letters[x]+y);
function shift(square,dx,dy){const x=letters.indexOf(square[0])+dx,y=Number(square[1])+dy;return x>=0&&x<5&&y>=1&&y<=5?letters[x]+y:null;}
function oracle(board,turn){
  const open=[],captures=[];
  for(const s of dark.filter(k=>board[k]?.[0]===turn)){
    const pending=[[board,[s],new Set()]];
    while(pending.length){
      const [position,path,visited]=pending.pop(),src=path.at(-1);let extended=false;
      for(const dx of [-1,1])for(const dy of [-1,1]){
        const near=shift(src,dx,dy),far=shift(src,dx*2,dy*2);
        if(!near)continue;
        if(!visited.size&&!position[near])open.push([src,near]);
        if(!far||position[far]||!position[near]||position[near][0]===turn||visited.has(near))continue;
        const next={...position,[src]:'',[far]:position[src]+position[near][0],[near]:position[near].slice(1)};
        pending.push([next,[...path,far],new Set([...visited,near])]);extended=true;
      }
      if(!extended&&visited.size)captures.push(path);
    }
  }
  return (captures.length?captures:open).map(m=>m.join('-')).sort();
}
let seed=308771;
function rand(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/2**32*n);}
let chains=0,moves=0;
for(let k=0;k<512;k++){
  const board={};
  for(const square of dark){if(rand(100)<44){board[square]='';for(let n=rand(4)+1;n;n--)board[square]+=sides[rand(2)];}}
  for(const side of sides){
    const b=R.arrangement(board),before=b.join('').length,legal=R.legal(b,side);
    assert.deepEqual(legal.map(m=>m.map(R.coord).join('-')).sort(),oracle(board,side));
    for(const m of legal){
      moves++;if(m.length>2)chains++;
      assert.equal(R.apply(b,m).join('').length,before);
    }
  }
}
console.log('512 boards, both sides, complete path sets match;',moves,'legal moves;',chains,'multi-jump paths. Seed 308771.');
