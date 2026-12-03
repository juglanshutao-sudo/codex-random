/* Browser classic script and Node share the same portable game rules. */
const Konane = (() => {
  const SIZES = [4, 6, 8];
  const STUDY = [[35,35],[34,34],[23,35],[27,29],[11,23],[15,17],[4,16],[25,27],[2,4],[27,15],[19,21],[5,3],[14,2],[22,10],[7,19],[32,34],[2,4],[18,20],[21,19],[30,32],[9,11],[6,30]];
  const directions = [[0,1],[1,0],[0,-1],[-1,0]];
  const other = side => 3-side;
  function start(n) {
    if (!SIZES.includes(n)) throw Error('棋盘尺寸须为 4、6 或 8。');
    return {n, cells:Array.from({length:n*n},(_,i)=>1+(Math.floor(i/n)+i%n)%2),side:1,ply:0,first:null};
  }
  function legal(state, side=state.side) {
    const {n,cells,ply,first} = state, results=[];
    const inside = (r,c) => r>=0 && r<n && c>=0 && c<n;
    cells.forEach((v,i) => {
      if (v!==side) return;
      const r=Math.floor(i/n), c=i%n;
      if (ply===0) {
        const corner=(r===0||r===n-1)&&(c===0||c===n-1);
        const center=Math.abs(r-(n-1)/2)<1 && Math.abs(c-(n-1)/2)<1;
        if (corner||center) results.push([i,i]);
      } else if (ply===1) {
        if (Math.abs(r-Math.floor(first/n))+Math.abs(c-first%n)===1) results.push([i,i]);
      } else {
        for (const [dr,dc] of directions) {
          let y=r, x=c;
          while (inside(y+2*dr,x+2*dc) && cells[(y+dr)*n+x+dc]===other(side) && cells[(y+2*dr)*n+x+2*dc]===0) {
            y+=2*dr; x+=2*dc;
            results.push([i,y*n+x]);
          }
        }
      }
    });
    return results;
  }
  function advance(state,[a,z]) {
    const cells=state.cells.slice(),{n,side,ply}=state;
    cells[a]=0;
    if(a!==z) {
      const step=Math.sign(z-a)*(Math.floor(a/n)===Math.floor(z/n)?1:n);
      for(let i=a+step;i!==z+step;i+=2*step) cells[i]=0;
      cells[z]=side;
    }
    return {n,cells,side:other(side),ply:ply+1,first:ply===0?a:state.first};
  }
  function play(state,move) {
    if(!Array.isArray(move)||move.length!==2||!legal(state).some(([a,z])=>a===move[0]&&z===move[1])) throw Error('走法不合法。');
    return advance(state,move);
  }
  function base(n,id) {
    if(id==='opening') return start(n);
    if(id==='short-stop' && n===6) return STUDY.reduce(play,start(6));
    throw Error('无法识别此起始棋局。');
  }
  function read(record) {
    if(!record || record.format!=='konane/1' || !Array.isArray(record.moves) || record.moves.length>64 || !['ai','local'].includes(record.mode)) throw Error('请选择有效的 Kōnane 棋谱。');
    const frames=[base(record.size,record.base)];
    for (const [index,m] of record.moves.entries()) {
      try { frames.push(play(frames.at(-1),m)); }
      catch { throw Error('棋谱第 '+(index+1)+' 手不合法。'); }
    }
    return frames;
  }
  function cellName(i,n) {return String.fromCharCode(65+i%n)+(n-Math.floor(i/n));}
  function notation([a,z],n) {return a===z?'抽 '+cellName(a,n):cellName(a,n)+' → '+cellName(z,n);}
  function captures([a,z],n) {
    return (Math.abs(Math.floor(a/n)-Math.floor(z/n))+Math.abs(a%n-z%n))/2;
  }
  function choose(state) {
    const moves=legal(state);
    if (!moves.length) return null;
    const stones=state.cells.filter(Boolean).length;
    const depth=stones<=12?stones:state.n===8?3:4;
    // Terminal scores prefer an earlier win and a later loss. Search bounds
    // are never cached as exact values.
    const cache=new Map();
    function score(s,d,alpha,beta) {
      const key=s.cells.join('')+'/'+s.side+'/'+d;
      const saved=cache.get(key);
      if(saved!==undefined) return saved;
      const options=legal(s);
      if(!options.length) return -10000+d*-1;
      if(!d) return 4*(options.length-legal(s,other(s.side)).length);
      const initialAlpha=alpha, initialBeta=beta;
      let best=-Infinity;
      for(const move of options) {
        const v=-score(advance(s,move),d-1,-beta,-alpha);
        best=Math.max(best,v); alpha=Math.max(alpha,best);
        if(alpha>=beta) break;
      }
      if(best>initialAlpha && best<initialBeta) cache.set(key,best);
      return best;
    }
    let choice=moves[0],best=-Infinity;
    for(const m of moves) {
      const v=-score(advance(state,m),depth-1,-Infinity,-best);
      if(v>best) {best=v;choice=m;}
    }
    return choice;
  }
  // A study is small enough to compare *every* reply, including early stops.
  function solveStudy(state,cache=new Map()) {
    if(state.ply<2 || state.cells.filter(Boolean).length>13) throw Error('完整推演限于至多 13 枚棋子的残局。');
    const key=state.n+'/'+state.side+'/'+state.cells.join('');
    if(cache.has(key)) return cache.get(key);
    const moves=legal(state), lines=[];
    for(const move of moves) {
      const reply=solveStudy(advance(state,move),cache);
      lines.push({move,winner:reply.winner,plies:reply.plies+1});
    }
    const winning=lines.filter(line=>line.winner===state.side);
    const best=winning.length
      ?winning.reduce((a,b)=>a.plies<=b.plies?a:b)
      :lines.reduce((a,b)=>!a||a.plies<b.plies?b:a,null);
    const answer={winner:best?best.winner:other(state.side),plies:best?best.plies:0,lines};
    cache.set(key,answer);
    return answer;
  }
  return {SIZES,start,legal,play,base,read,choose,cellName,notation,captures,solveStudy};
})();
if(typeof module!=='undefined') module.exports=Konane;
