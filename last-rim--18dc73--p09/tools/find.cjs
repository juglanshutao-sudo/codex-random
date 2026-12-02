const E = require('../engine.js');
const n = Number(process.argv[2] || 6);
const start = Number(process.argv[3] || 1);
for(let seed=start;seed<start+40;seed++) {
  let b=E.opening, s='B', rng=seed, path=[];
  while (E.count(b,'.')>n) {
    const legal=E.moves(b,s);
    if(!legal.length && !E.moves(b,E.other(s)).length) break;
    if(legal.length) {
      rng=(Math.imul(rng,1664525)+1013904223)>>>0;
      const at=legal[Math.floor(rng/4294967296*legal.length)];
      path.push(E.coord(at)); b=E.place(b,s,at);
    } else path.push('--');
    s=E.other(s);
  }
  E.clear();
  const rs=E.rank(b,s);
  if(rs.length<2 || rs[0].score===rs[1].score)continue;
  const detail=rs.map(({at,score})=>({a:E.coord(at),v:score,f:E.captures(b,s,at).flatMap(x=>x.flips).length,m:E.moves(E.place(b,s,at),E.other(s)).length,d:E.captures(b,s,at).length}));
  console.log(JSON.stringify({seed,n,s,detail,b,path:path.join(' ')}));
}
