import {writeFileSync} from 'node:fs';
import {tables} from '../tables.mjs';
import {solve,moves,apply,other,notation} from '../engine.mjs';

const records={};
for (const [id, table] of Object.entries(tables).filter(([,s])=>s.study)) {
  const memo=new Map(), initial=solve(table.board,'W',memo), nodes={};
  // A winning node has a witness; a losing node must cover every possible reply.
  function prove(board,side) {
    const key=side+board;
    if (nodes[key]) return;
    const s=memo.get(key);
    const choices=s.win ? [s.move] : moves(board,side);
    nodes[key]={win:s.win,choices};
    for(const m of choices) prove(apply(board,m),other(side));
  }
  prove(table.board,'W');
  let board=table.board, side='W', line=[];
  while (memo.get(side+board).move) {
    const m=memo.get(side+board).move;
    line.push(m); board=apply(board,m); side=other(side);
  }
  const alternatives=moves(table.board,'W').map(move=>{
    const child=memo.get('B'+apply(table.board,move));
    return {move,win:!child.win,plies:child.distance+1};
  });
  records[id]={board:table.board,side:'W',win:initial.win,plies:initial.distance,
    line,alternatives,nodes,examined:memo.size};
  console.log(id,'win',initial.win,'plies',initial.distance,'states',memo.size,'proof nodes',Object.keys(nodes).length,'line',line.map(m=>notation(m,4)).join(' '));
}
writeFileSync(new URL('../examples/certificates.json',import.meta.url),JSON.stringify(records,null,2)+'\n');
