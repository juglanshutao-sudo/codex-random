import assert from 'node:assert/strict';
import fs from 'node:fs';
import {readRecord, analysis, legal, play} from '../engine.mjs';

const start=readRecord(JSON.parse(fs.readFileSync(new URL('../fixtures/four-gifts.json',import.meta.url)))).state;
const states=new Set();
let comparisons=0;
const paths=[];
for(let r=0;r<4;r++){paths.push([0,1,2,3].map(c=>r*4+c));paths.push([0,1,2,3].map(x=>x*4+r));}
paths.push([0,5,10,15],[3,6,9,12]);
function terminal(board){
  return paths.some(line=>line.every(i=>board[i]>=0) &&
    [1,2,4,8].some(bit=>line.every(i=>Boolean(board[i]&bit)===Boolean(board[line[0]]&bit))));
}
// Alternative coordinates, feature predicate and full tree without pruning.
// The value always follows the player about to decide.
function oracle(board, pending){
  if(terminal(board))return 1;
  const free=board.map((p,i)=>p<0?i:-1).filter(i=>i>=0);
  if(!free.length)return 0;
  const used=new Set(board);
  if(pending===-1){
    const pieces=Array.from({length:16},(_,i)=>i).filter(i=>!used.has(i));
    return Math.max(...pieces.map(p=>-oracle(board,p)));
  }
  return Math.max(...free.map(i=>{const next=board.slice();next[i]=pending;return oracle(next,-1);}));
}
function check(s){
  const key=s.board.join(',')+'|'+s.hand;
  if(states.has(key)||s.phase==='end')return;
  states.add(key);
  const strategy=analysis(s);
  assert(strategy.exact);
  for(const {action,score} of strategy.choices){
    const next=play(s,action);
    let expected=oracle(next.board,next.hand);
    if(s.phase==='give')expected=-expected;
    assert.equal(Math.sign(score)||0,expected||0);
    comparisons++;
    check(next);
  }
}
check(start);
console.log('PASS independent minimax agrees on every legal action in',states.size,'reachable nonterminal late positions and',comparisons,'action comparisons.');
console.log('Four-gift fixture exact outcomes for the giver:',JSON.stringify(analysis(start).choices.map(({action,score})=>[action,Math.sign(score)])));
