// Boundary components are cyclic walks. A singleton denotes an isolated vertex.
// A corner is the occurrence (boundary index, walk index) inside a given face.
(function (root) {
  "use strict";
  function start(n) {
    if (!Number.isInteger(n) || n < 1 || n > 6) throw Error("起始芽数需为 1 至 6");
    return {n, degree:Array(n).fill(0), faces:[Array.from({length:n},(_,i)=>[i])], ply:0};
  }
  function corners(s, face) {
    return s.faces[face].flatMap((ring,c)=>ring.flatMap((v,i)=>s.degree[v]<3 ? [{v,c,i}] : []));
  }
  function viable(s, f) {
    const ids = new Set(corners(s,f).map(x=>x.v));
    return Array.from(ids).reduce((a,v)=>a+3-s.degree[v],0)>=2;
  }
  function moves(s,face) {
    const out=[];
    for(let f=0;f<s.faces.length;f++) {
      if(face!==undefined && f!==face) continue;
      const pts=corners(s,f);
      pts.forEach((a,i)=>pts.slice(i).forEach(b=>{
        if(a.v===b.v && s.degree[a.v]>1) return;
        const count=a.c===b.c ? 2**(s.faces[f].length-1) : 1;
        for(let mask=0;mask<count;mask++) out.push({f,a:[a.c,a.i],b:[b.c,b.i],mask});
      }));
    }
    return out;
  }
  function tour(r,i) {
    if(r.length===1) return r.slice();
    return r.slice(i).concat(r.slice(0,i+1));
  }
  function arc(r,x,y) { return x<=y ? r.slice(x,y+1) : r.slice(x).concat(r.slice(0,y+1)); }
  function advance(s,m) {
    if(!m || !Number.isInteger(m.f) || !s.faces[m.f]) throw Error("未知面");
    const rings=s.faces[m.f];
    function point(p){
      if(!Array.isArray(p)||p.length!==2||!p.every(Number.isInteger)||rings[p[0]]?.[p[1]]===undefined) throw Error("未知端点位置");
      return rings[p[0]][p[1]];
    }
    const av=point(m.a),bv=point(m.b),[ac,ai]=m.a,[bc,bi]=m.b;
    if(ac>bc || (ac===bc && ai>bi)) throw Error("端点顺序错误");
    if(s.degree[av]>=3 || s.degree[bv]>=3 || (av===bv && s.degree[av]>1)) throw Error("余命不足");
    const other=rings.filter((_,i)=>i!==ac&&i!==bc);
    if(!Number.isInteger(m.mask)||m.mask<0||m.mask>=(ac===bc ? 2**other.length : 1)) throw Error("分面集合越界");
    const degree=s.degree.slice(),v=degree.length,faces=s.faces.slice();
    degree[av]++;degree[bv]++;degree.push(2);
    if(ac!==bc) {
      faces[m.f]=[tour(rings[ac],ai).concat(v,tour(rings[bc],bi),v),...other];
    } else {
      const l=arc(rings[ac],ai,bi).concat(v);
      const r=(ai===bi ? tour(rings[ac],ai) : arc(rings[ac],bi,ai)).concat(v);
      const near=[l],far=[r];
      other.forEach((ring,i)=>(m.mask & (1<<i) ? near : far).push(ring));
      faces[m.f]=far; faces.push(near);
    }
    return {n:s.n,degree,faces,ply:s.ply+1};
  }
  function replay(book) {
    if(book?.format!=="bud-1" || !Array.isArray(book.moves) || book.moves.length>3*book.n-1) throw Error("棋谱格式或手数错误");
    const list=[start(book.n)];
    book.moves.forEach((m,i)=>{ try {list.push(advance(list.at(-1),m));}catch(e){throw Error("第 "+(i+1)+" 手："+e.message);} });
    return list;
  }
  function name(v){return String.fromCharCode(65+v);}
  const api={start,corners,viable,moves,advance,replay,name};
  if(typeof module!=="undefined")module.exports=api;
  root.Bud=api;
})(globalThis);
