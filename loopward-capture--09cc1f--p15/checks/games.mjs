import assert from 'node:assert/strict';
import fs from 'node:fs';
import {allMoves,apply,diagram,trace,index,opposite} from '../engine.mjs';
import {initial,game,choose,advance,compact,replay,positionKey,setups} from '../game.mjs';
const out=new URL('../evidence/',import.meta.url);
function seeded(seed){return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32)}
function drive(mode,seed,smartSide) {
  const doc=game('full',mode),frames=[initial('full')],rand=seeded(seed);
  while(!frames.at(-1).result&&frames.length<700) {
    const f=frames.at(-1),ms=allMoves(f.board,f.side), captures=ms.filter(m=>m.loops);
    const pool=captures.length?captures:ms;
    const m=f.side===smartSide?choose(f.board,f.side,frames):pool[Math.floor(rand()*pool.length)];
    doc.moves.push(compact(m));frames.push(advance(frames,m));
  }
  assert(frames.at(-1).result);
  assert.deepEqual(replay(doc),frames);
  const verdict=frames.at(-1).result;
  console.log(mode,doc.moves.length,'plies,',frames.filter(f=>f.last?.loops).length,'captures,',JSON.stringify(verdict));
  fs.writeFileSync(new URL(mode+'-match.json',out),JSON.stringify(doc,null,2)+'\n');
}
drive('local',173,'J'); drive('solo',609,'R');
function reject(doc,changes){assert.throws(()=>replay({...doc,...changes}))}
const d=game('fork'), m=trace(setups.fork.board,index('B5'),0);
d.moves=[compact(m)];assert.equal(replay(d).at(-1).result.winner,'J');
reject(d,{moves:[...d.moves,compact(m)]});reject(d,{agreement:true});
reject(d,{moves:[[index('B5'),index('E1'),-1]]}); reject(d,{moves:[[24,12,0]]});
reject(d,{setup:'constructor'});reject(d,{moves:[[7,10,1.5]]});reject(d,{version:2});
reject(d,{moves:[],mode:'solo',agreement:true});
const f=initial('full'), first=allMoves(f.board,f.side)[0];
const quiet=advance([{...f,quiet:79}],first);assert.equal(quiet.result.winner,null);assert.match(quiet.result.text,/80/);
const next=advance([f],first),rep=advance([next,next,f],first);assert.match(rep.result.text,/第三次/);
assert(choose(setups.fork.board,'J').loops);
const orig=diagram('B5','E1');const after=apply(orig,m);assert.equal(orig[index('B5')],'J');assert.equal(after[index('E1')],'J');
assert.equal(trace(diagram('B5','A1'),index('B5'),0),null);
console.log('Replay validation, illegal paths, blocked circuit, nonmutation, capture AI and both draw criteria passed.');
