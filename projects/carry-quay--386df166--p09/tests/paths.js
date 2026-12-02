/* Reproducible endgame demonstrations. Both sides search after the scripted
   first move, so the final difference is the minimax value of that choice. */
const assert = require('node:assert/strict');
const q = require('../engine');
const ids = ['A','B','C'];
function demonstrate(opening, firstWheel, firstSeal, expectedDifference) {
  let state=q.create(opening);
  state=q.play(state,firstWheel,firstSeal);
  while (!state.done) {
    assert.ok(state.moves.length<=18);
    const move=q.ranked(state)[0];
    state=q.play(state,move.wheel,move.seal);
  }
  assert.equal(state.scores[0]-state.scores[1],expectedDifference);
  console.log(q.openings[opening].name,'starting',q.openings[opening].digits.join('/'),
    'score',state.scores.join(':'),'difference',expectedDifference);
  console.log(state.moves.map((m,i)=>(i+1)+'.'+ids[m.wheel]+(m.seal>=0?'[seal '+ids[m.seal]+']':'')+'+'+m.gain).join('  '));
}
demonstrate(1,1,-1,0);
demonstrate(1,2,-1,0);
demonstrate(2,2,2,2);
demonstrate(2,2,-1,-3);
demonstrate(3,0,1,0);
demonstrate(3,0,-1,-1);
