/* Grounded two-colour graph game. Node and edge indices are stable for an entire record. */
(function (root) {
  function board(data) {
    if (!Array.isArray(data.nodes) || !Array.isArray(data.links) || data.links.length < 1 || data.links.length > 20 ||
        !Array.isArray(data.roots) || !data.roots.length || !/^[BR]+$/.test(data.colors) || data.colors.length !== data.links.length) throw Error('棋盘结构不完整');
    const validNode = n => Number.isInteger(n) && n >= 0 && n < data.nodes.length;
    if (!data.roots.every(validNode) || !data.links.every(pair => pair.length===2 && pair.every(validNode) && pair[0] !== pair[1])) throw Error('无效的连接点');
    const counts={B:0,R:0};
    const edges=data.links.map(([a,b],i)=>({a,b,i,side:data.colors[i],key:data.colors[i]+(++counts[data.colors[i]])}));
    const full=(1<<edges.length)-1;
    const moves=new Map(), scores=new Map();
    const alive=(mask,i)=>Boolean(mask & (1<<i));
    const legal=(mask,side)=>edges.filter(e=>e.side===side && alive(mask,e.i));
    function grounded(mask) {
      const seen=new Set(data.roots), frontier=[...seen];
      while(frontier.length) {
        const v=frontier.pop();
        for(const e of edges) {
          if(!alive(mask,e.i) || (e.a !== v && e.b !== v)) continue;
          const next=e.a===v?e.b:e.a;
          if(!seen.has(next)){ seen.add(next); frontier.push(next); }
        }
      }
      return edges.reduce((m,e)=>alive(mask,e.i) && seen.has(e.a)?m|(1<<e.i):m,0);
    }
    if(grounded(full)!==full) throw Error('开局存在悬空枝');
    function cut(mask,i,side) {
      if(!Number.isInteger(i) || !edges[i] || !alive(mask,i) || edges[i].side!==side) throw Error('不能剪这根枝');
      const key=mask*32+i;
      if(!moves.has(key)) {
        const rest=mask & ~(1<<i), next=grounded(rest);
        moves.set(key,{next,fallen:edges.filter(e=>alive(rest,e.i)&&!alive(next,e.i)).map(e=>e.i)});
      }
      return moves.get(key);
    }
    function solve(mask,side) {
      const key=mask*2+(side==='R'?1:0);
      if(scores.has(key)) return scores.get(key);
      let best={win:false,plies:0,i:null};
      for(const e of legal(mask,side)) {
        const reply=solve(cut(mask,e.i,side).next,other(side));
        const choice={win:!reply.win,plies:1+reply.plies,i:e.i};
        if(best.i===null || (choice.win && !best.win) || (choice.win===best.win && (choice.win?choice.plies<best.plies:choice.plies>best.plies))) best=choice;
      }
      scores.set(key,best); return best;
    }
    // The first cut is the player's hypothesis. Every subsequent move is optimal.
    function variation(mask,side,firstEdge) {
      const states=[{mask,side}];
      let i=firstEdge;
      do {
        const {next,fallen}=cut(mask,i,side);
        mask=next;side=other(side);
        states.push({mask,side,edge:i,fallen});
        i=solve(mask,side).i;
      } while(i!==null);
      return {firstEdge,states,winner:other(side)};
    }
    return {data,edges,full,alive,legal,cut,solve,variation};
  }
  function other(s){ return s==='B'?'R':'B'; }
  function replay(b,first,ids) {
    if(!['B','R'].includes(first)||!Array.isArray(ids)||ids.length>b.edges.length) throw Error('棋谱格式错误');
    let mask=b.full, side=first;
    const turns=[{mask,side}];
    for(const id of ids) {
      const e=b.edges.find(edge=>edge.key===id);
      if(!e) throw Error('未知枝号');
      const result=b.cut(mask,e.i,side);
      mask=result.next; side=other(side);
      turns.push({mask,side,edge:e.i,fallen:result.fallen});
    }
    return turns;
  }
  const api={board,other,replay};
  if(typeof module!=='undefined') module.exports=api;
  else root.TideGame=api;
})(globalThis);
