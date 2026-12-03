'use strict';
const readline=require('node:readline'),E=require('./engine'),levels=require('./levels');
const p=levels.find(x=>x.id===(process.argv[2]||levels[0].id));
if(!p){console.error('Available:',levels.map(x=>x.id).join(' '));process.exit(2);}
let board=E.base(p),history=[];
function show(){console.log('    '+Array.from({length:p.w},(_,i)=>E.letter(i)).join(' '));for(let y=0;y<p.h;y++) console.log(String(y+1).padStart(2)+'  '+board.slice(y*p.w,(y+1)*p.w).map(k=>k<0?'·':E.letter(k)).join(' '));}
console.log(p.name,'| claim A B2 · erase B2 · hint · undo · reset · submit · show · quit');show();
const lines=readline.createInterface({input:process.stdin,output:process.stdout,terminal:false});
lines.on('line',line=>{
 const [cmd,...args]=line.trim().toLowerCase().split(/\s+/);
 if(cmd==='quit'){lines.close();return;}
 if(cmd==='show'){show();return;}
 if(cmd==='hint'){const h=E.hint(p,board);console.log([h.text,...(h.reasons||[])].join('\n'));
   for(const proof of h.proofs||[])for(const leaf of E.proofLeaves(p,board,proof))
     console.log([...leaf.steps,leaf.conclusion].join('\n'));
   return;}
 if(cmd==='undo'){if(history.length)board=history.pop();show();return;}
 if(cmd==='reset'){history.push(board.slice());board=E.base(p);show();return;}
 if(cmd==='submit'){console.log(E.check(p,board)||'核验通过');return;}
 if(!['claim','erase'].includes(cmd)){console.log('未知命令');return;}
 const isClaim=cmd==='claim',k=isClaim?(args[0]||' ').charCodeAt(0)-97:-1;
 const match=/^([a-z])([1-9]\d*)$/.exec(args[isClaim?1:0]||'');
 if(!match||(isClaim&&(!/^[a-z]$/.test(args[0])||k>=p.cores.length))){console.log('星核或坐标无效');return;}
 const x=match[1].charCodeAt(0)-97,y=Number(match[2])-1;
 if(x>=p.w||y>=p.h){console.log('坐标越界');return;}
 const r=E.move(p,board,y*p.w+x,k);
 if(r.error){console.log(r.error);return;}
 history.push(board.slice());board=r.board;show();
});
