const E=require('../engine.js'), chapters=require('../chapters.js');
let visited=new Map();
const output=[];
function walk(b,s){
  const key=s+b;
  if(visited.has(key))return;
  const ranks=E.rank(b,s);visited.set(key,ranks.map(r=>[E.coord(r.at),r.score,E.captures(b,s,r.at).flatMap(g=>g.flips).length]));
  for(const r of ranks)walk(E.place(b,s,r.at),E.other(s));
  if(!ranks.length && E.moves(b,E.other(s)).length)walk(b,E.other(s));
}
for(const c of chapters){
  const start=performance.now();
  walk(c.board,c.side);
  const roots=E.rank(c.board,c.side).map(r=>{
    let b=E.place(c.board,c.side,r.at), s=E.other(c.side);
    const line=[E.coord(r.at)];
    while(E.moves(b,'B').length||E.moves(b,'W').length){
      const next=E.rank(b,s)[0];
      if(next){line.push(E.coord(next.at));b=E.place(b,s,next.at);}else line.push('--');
      s=E.other(s);
    }
    return {move:E.coord(r.at),value:r.score,flips:E.captures(c.board,c.side,r.at).flatMap(g=>g.flips).length,dirs:E.captures(c.board,c.side,r.at).map(g=>g.dir),replies:E.moves(E.place(c.board,c.side,r.at),E.other(c.side)).length,line,terminal:b};
  });
  output.push({title:c.title,side:c.side,seed:c.seed,openingPath:c.path,board:c.board,roots,milliseconds:Math.round(performance.now()-start)});
}
if(process.argv.includes('--states')) console.log(JSON.stringify(Object.fromEntries(visited)));
else console.log(JSON.stringify({standardOpening:E.moves(E.opening,'B').map(E.coord),reachableStates:visited.size,chapters:output},null,2));
