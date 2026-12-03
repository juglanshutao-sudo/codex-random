/* Shared by the offline board and the verification suite. */
(() => {
  "use strict";
  const pairs = [[0,1],[0,2],[1,2]];
  const colors = [0,1,2];
  const validColor = c => Number.isInteger(c) && c >= 0 && c < 3;
  const id = (row,col) => row*(row+1)/2+col;
  function geometry(n) {
    if (!Number.isInteger(n) || n < 4 || n > 7) throw Error("边长须在 4 至 7 之间");
    const points=[], faces=[], inner=[];
    for (let r=0; r<=n; r++) for (let c=0; c<=r; c++) {
      const k=id(r,c);
      let color=-1;
      if (r===n) color=c*2<=n ? 1:2;
      else if (!c) color=r*2<=n ? 0:1;
      else if (c===r) color=r*2<=n ? 0:2;
      else inner.push(k);
      points.push({r,c,color,label:String.fromCharCode(65+r)+(c+1)});
      if (r<n) {
        faces.push([k,id(r+1,c),id(r+1,c+1)]);
        if(c<r) faces.push([k,k+1,id(r+1,c+1)]);
      }
    }
    const adjacent=points.map(()=>[]);
    faces.forEach((face,fi)=>face.forEach(k=>adjacent[k].push(fi)));
    return {n,points,faces,inner,adjacent};
  }
  function setup(n) {
    const g=geometry(n);
    return {g,board:g.points.map(p=>p.color),moves:[],scores:[0,0],seals:[true,true],owner:g.faces.map(()=>-1)};
  }
  function gainFaces(g,board,k,color) {
    return g.adjacent[k].filter(fi=>{
      const [a,b]=g.faces[fi].filter(v=>v!==k).map(v=>board[v]);
      return a>=0 && b>=0 && a!==b && a!==color && b!==color;
    });
  }
  function apply(s,move) {
    if(!move || typeof move!=="object") throw Error("缺少落子数据");
    const {k,offer,color,seal}=move, player=s.moves.length%2;
    if(!Number.isInteger(k)||s.board[k]!==-1 || !validColor(color)) throw Error("落点或颜色无效");
    if(typeof seal!=="boolean" || !Array.isArray(offer) || !offer.every(validColor) || !offer.includes(color)) throw Error("提案颜色无效");
    if(seal ? offer.length!==1 || !s.seals[player] : offer.length!==2 || offer[0]===offer[1]) throw Error("封印或双色提案无效");
    const faces=gainFaces(s.g,s.board,k,color);
    faces.forEach(fi=>{s.owner[fi]=player;});
    s.scores[player]+=faces.length;
    if(seal) s.seals[player]=false;
    s.board[k]=color;
    s.moves.push({k,offer:[...offer],color,seal,faces});
    return s;
  }
  function record(s,mode) {
    return {format:"triangle-toll/1",size:s.g.n,mode,moves:s.moves.map(({k,offer,color,seal})=>({k,offer,color,seal}))};
  }
  function load(data,upto) {
    if(!data || data.format!=="triangle-toll/1" || !["local","cpu"].includes(data.mode) || !Array.isArray(data.moves)) throw Error("棋谱格式无法识别");
    const s=setup(data.size);
    if(data.moves.length>s.g.inner.length) throw Error("手数超出棋盘");
    data.moves.slice(0,upto??data.moves.length).forEach(m=>apply(s,m));
    return s;
  }
  // Returned values are future score differential from the proposer's perspective.
  // Swapping the role swaps the perspectives of both seal resources.
  function analyze(s,depth) {
    const {g}=s, board=s.board.slice(), p=s.moves.length%2, cache=new Map();
    const empties=g.inner.filter(k=>board[k]===-1);
    const horizon=Math.min(empties.length, depth??(empties.length<=6 ? empties.length:2));
    function value(own,other,remaining) {
      if(remaining===0) return 0;
      const key=g.inner.map(k=>board[k]+1).join("")+":"+Number(own)+Number(other)+":"+remaining;
      if(cache.has(key)) return cache.get(key);
      const result=options(own,other,remaining,false);
      cache.set(key,result);
      return result;
    }
    function options(own,other,remaining,details) {
      let best=-Infinity;
      const actions=[];
      for(const k of empties) {
        if(board[k]!==-1) continue;
        const outcomes=[], sealed=[];
        for(const c of colors) {
          const gain=gainFaces(g,board,k,c).length;
          board[k]=c;
          outcomes.push(gain-value(other,own,remaining-1));
          if(own) sealed.push(gain-value(other,false,remaining-1));
          board[k]=-1;
        }
        for(const offer of pairs) {
          const score=Math.min(...offer.map(c=>outcomes[c]));
          best=Math.max(best,score);
          if(details) actions.push({k,offer:[...offer],seal:false,score,replies:offer.map(c=>outcomes[c])});
        }
        if(own) for(const c of colors) {
          best=Math.max(best,sealed[c]);
          if(details) actions.push({k,offer:[c],seal:true,score:sealed[c],replies:[sealed[c]]});
        }
      }
      return details?actions:best;
    }
    const actions=horizon?options(s.seals[p],s.seals[1-p],horizon,true):[];
    actions.sort((a,b)=>b.score-a.score || Number(a.seal)-Number(b.seal) || a.k-b.k);
    return {actions,horizon,exact:horizon===empties.length,states:cache.size};
  }
  // Play out the evaluated branch for the same number of turns as the root
  // search. In a truncated search, extending the horizon mid-line would
  // produce a different score from the one shown for the branch.
  function variation(s,first,color,depth){
    const x=load(record(s,"local"));
    const originalPlayer=x.moves.length%2;
    const line=[];
    let action=first, chosen=color;
    for(let left=depth;left>0;left--){
      apply(x,{k:action.k,offer:action.offer,seal:action.seal,color:chosen});
      const m=x.moves.at(-1);
      line.push({k:m.k,seal:m.seal,offer:m.offer,color:m.color,gain:m.faces.length});
      if(left>1){
        action=analyze(x,left-1).actions[0];
        if(!action) break;
        chosen=action.offer[action.replies.indexOf(Math.min(...action.replies))];
      }
    }
    return {line,scores:x.scores,margin:x.scores[originalPlayer]-x.scores[1-originalPlayer]};
  }
  const api={geometry,setup,gainFaces,apply,record,load,analyze,variation,pairs,colors};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  else globalThis.Toll=api;
})();
