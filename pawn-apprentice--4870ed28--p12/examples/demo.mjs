import {memoryAt,lossBalance,policyForOpening} from '../policy.mjs';
import {START,HUMAN,BOT,advance,beads,boxID,newGame,notation,oracle} from '../engine.mjs';
const memory = {};
const game = newGame(1962);
advance(game,memory,[7,4]);
advance(game,memory,[4,0]);
const decision = game.log.find(m=>m.side===BOT);
const solution = oracle(decision.before,BOT);
const replay = newGame(1962);
advance(replay,memory,[7,4]);
console.log(JSON.stringify({
  seed:game.seed,
  initial:{forcedWinForFirst:oracle(START,HUMAN).win,optimalPlies:oracle(START,HUMAN).plies},
  game:game.log.map(m=>notation(m.move)),result:game.result,
  box:boxID(decision.before),
  removed:notation(game.penalty.move),
  comparison:solution.options.map(o=>({move:notation(o.move),apprenticeCanForceWin:o.win,plies:o.plies,stillInBox:beads(decision.before,memory).find(b=>b.move.join()===o.move.join()).present})),
  lossBalance:lossBalance(game),
  trainingContrast:[0,1].map(round=>({round,modelWinChance:policyForOpening(memoryAt([game],round),[7,4]).probability})),
  nextGameSameSeed:replay.log.map(m=>notation(m.move))
},null,2));
