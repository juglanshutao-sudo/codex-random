// Offline exact normal-play analysis for the three finite, published positions.
// Winning lines finish as early as possible, losing lines resist as long as possible.
const fs=require('node:fs'),E=require('./engine.js'),puzzles=require('./demos/puzzles.json');
const cache=new Map();
function solve(s){
 const key=JSON.stringify(s.faces);
 if(cache.has(key))return cache.get(key);
 let best={win:false,steps:0,choice:null};
 for(const m of E.moves(s)){
   const child=solve(E.advance(s,m)),win=!child.win,steps=child.steps+1;
   if(!best.choice || win&&!best.win || win===best.win&&(win?steps<best.steps:steps>best.steps)){
     best={win,steps,choice:m};
   }
 }
 cache.set(key,best);return best;
}
function branch(s,m){
 const moves=[m];let t=E.advance(s,m);
 while(solve(t).choice){const reply=solve(t).choice;moves.push(reply);t=E.advance(t,reply);}
 return {moves,winner:(t.ply-1)%2,finish:t.ply};
}
const data={},raw={};
for(const p of Object.values(puzzles)){
 cache.clear();
 const book={format:'bud-1',n:p.n,moves:p.moves},s=E.replay(book).at(-1);
 data[p.id]=E.moves(s).map(m=>branch(s,m));
 raw[p.id]={rootPly:s.ply,firstMoves:data[p.id].length,solvedSuccessors:cache.size,
   playerWins:data[p.id].filter(o=>o.winner===s.ply%2).length};
 if(p.id==='divide')for(const mask of [0,1]){
   const line=data.divide.find(o=>{const {f,a,b,mask:m}=o.moves[0];return f===0&&a.join()==='0,1'&&b.join()==='0,2'&&m===mask;});
   fs.writeFileSync('demos/divide-'+(mask?'inside':'outside')+'.json',JSON.stringify({...book,moves:[...book.moves,...line.moves]},null,2)+'\n');
 }
}
fs.writeFileSync('study-data.js','globalThis.STUDIES='+JSON.stringify(data)+';\n');
console.log(JSON.stringify(raw,null,2));
