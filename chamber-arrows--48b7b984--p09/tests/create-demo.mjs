import {writeFileSync} from 'node:fs';
import {fresh} from '../storage.mjs';
import {tables} from '../tables.mjs';
import {choose} from '../search.mjs';
import {apply,other,mobile,notation} from '../engine.mjs';
const s=fresh();
let board=tables.compact.board, side='W';
while(mobile(board,side)){
  const m=choose(board,side);s.history.push(m);board=apply(board,m);side=other(side);
}
s.cursor=s.history.length;
writeFileSync(new URL('../examples/compact-game.json',import.meta.url),JSON.stringify(s,null,2)+'\n');
console.log(s.cursor+' half-moves, '+other(side)+' wins');
console.log(s.history.map(m=>notation(m,6)).join(' '));
