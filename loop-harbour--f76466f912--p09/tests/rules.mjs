import assert from 'node:assert/strict';
import {opening,movesFrom,signature,counts,allMoves,apply} from '../rules.mjs';
import {fresh,readSave,frames,studies,initial,solved,outcome,computer} from '../game.mjs';
// Independent geometry: advance a compass ray and turn around its nearest corner at the boundary.
function rays(board,from) {
  const got=[];
  for(const [sx,sy] of [[0,-1],[0,1],[-1,0],[1,0]]) {
    let x=from%6,y=Math.floor(from/6),dx=sx,dy=sy,arcs=0,rail=0;
    const seen=new Set(),path=[from];
    while(!seen.has([x,y,dx,dy].join())) {
      seen.add([x,y,dx,dy].join());
      let nx=x+dx,ny=y+dy;
      if(nx<0||ny<0||nx>5||ny>5){
        const along=dx?y:x;
        if(along===0||along===5)break;
        rail=Math.min(along,5-along);const near=along<3?0:5;
        if(dx){nx=x+(x===0?1:-1)*rail;ny=near;dy=near===0?1:-1;dx=0;}
        else {nx=near;ny=y+(y===0?1:-1)*rail;dx=near===0?1:-1;dy=0;}
        arcs++;
      }
      x=nx;y=ny;const to=x+y*6;path.push(to);
      if(to!==from&&board[to]){
        if(arcs&&board[to]===-board[from])got.push(signature({from,to,rail,path}));
        break;
      }
    }
  }
  return got.sort();
}
let seed=7755;
const next=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
let comparisons=0;
for(let i=0;i<150;i++){
 const board=Array.from({length:36},()=>{const u=next();return u<.17?1:u<.35?-1:0;});
 for(let n=0;n<36;n++)if(board[n]){
   assert.deepEqual(movesFrom(board,n).filter(m=>m.arcs).map(signature).sort(),rays(board,n));comparisons++;
 }
}
console.log('Independent geometric ray oracle:',comparisons,'occupied-point comparisons, 150 seeded boards');
for(let i=0;i<studies.length;i++) {
 const moves=allMoves(initial('study',i),1).filter(m=>solved(i,m));assert(moves.length);
 console.log('Study',i+1,':',moves.length,'accepted route(s)');
}
assert.deepEqual(counts(opening()),[12,12]);assert.equal(allMoves(opening(),1).filter(m=>m.arcs).length,0);
const game=fresh('local');let f=frames(game)[0];
for(let ply=0;ply<1500&&!outcome(game,f);ply++){
 const legal=allMoves(f.board,f.side), caps=legal.filter(m=>m.arcs), avail=caps.length?caps:legal;
 const m=avail[Math.floor(next()*avail.length)];game.history.push(signature(m));f={board:apply(f.board,m),side:-f.side,last:m};
}
assert(!!outcome(game,f)&&counts(f.board).includes(0));assert.deepEqual(frames(readSave(JSON.stringify(game))).at(-1),f);
assert.throws(()=>readSave(JSON.stringify({...game,history:['invalid']})));
assert(allMoves(opening(),-1).map(signature).includes(signature(computer(opening(),-1))));
console.log('Complete seeded match:',game.history.length,'plies;',outcome(game,f),counts(f.board),'; replay, save validation, computer legality passed');
