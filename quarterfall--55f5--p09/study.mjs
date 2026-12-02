import {advance,legal,side} from './engine.mjs';

export const lessons={
  turn:{title:'Win on the turn',code:'QF1-6163514152',question:'Ember to move. Which lane completes a line only after the turn?'},
  trap:{title:'An opponent’s line',code:'QF1-34162625261',question:'Ochre to move. Which lane gives Ember four during your own turn?'},
  cross:{title:'Two lines at once',code:'QF1-42535262515243',question:'Ember to move. Find the immediate win, then find the lane that draws.'}
};

export function analyze(state,lane){
  const next=advance(state,lane);
  const replyPlayer=side(next.count+1);
  const replyWins=legal(next)
    .filter(reply=>advance(next,reply).outcome?.winner===replyPlayer)
    .sort((a,b)=>a-b);
  const shifted=next.dropped.filter((token,i)=>token && next.board[i]!==token).length;
  return {
    next,replyWins,shifted,
    dropIndex:next.dropped.indexOf(next.count),
    finalIndex:next.board.indexOf(next.count),
  };
}
