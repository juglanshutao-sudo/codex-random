/* Rules shared by the offline browser and the Node proof runner. */
const Stride = (() => {
  const cards = {
    F: {name:"直行", desc:"向前一格", dx:0,dy:-1,n:1},
    D: {name:"疾行", desc:"向前两格", dx:0,dy:-1,n:2},
    L: {name:"左斜", desc:"前左一格", dx:-1,dy:-1,n:1},
    R: {name:"右斜", desc:"前右一格", dx:1,dy:-1,n:1},
    H: {name:"左移", desc:"向左一格", dx:-1,dy:0,n:1},
    J: {name:"右移", desc:"向右一格", dx:1,dy:0,n:1},
    B: {name:"回步", desc:"后退一格", dx:0,dy:1,n:1}
  };
  const maps = [
    {name:"花砖巷", en:"TILE LANE", starts:[21,3], goals:[2,22], walls:[5,8,12,19], deck:"FR DL LH RJ DF HL DR FB LJ DH RF DL"},
    {name:"钟楼街", en:"CLOCK ROW", starts:[23,1], goals:[1,23], walls:[3,6,12,18,20],deck:"LF RL FD LJ HR DB RF LD JR FH DB FR"},
    {name:"码头里", en:"QUAY WALK", starts:[20,4], goals:[3,21], walls:[2,7,11,16],deck:"RD HJ LJ DB RH DL JF HR LB DF LR DH"}
  ];
  for(const m of maps) m.deck=m.deck.split(" ");
  const coord = p => "ABCDE"[p%5]+(1+Math.floor(p/5));
  function route(map,p,who,id){
    const c=cards[id];
    if(!c) throw Error("未知步票");
    const sign=who===0?1:-1, path=[p];
    let x=p%5,y=Math.floor(p/5);
    for(let i=0;i<c.n;i++){
      x+=sign*c.dx; y+=sign*c.dy;
      const dest=y*5+x;
      if(x<0||x>4||y<0||y>4||map.walls.includes(dest))
        return {from:p,to:p,path:[p],blocked:true, obstacle:[x,y]};
      path.push(dest);
    }
    return {from:p,to:path.at(-1),path,blocked:false};
  }
  // The bell counts walking distance along orthogonal streets.
  function distances(map,goal){
    const d=Array(25).fill(Infinity),queue=[goal];
    d[goal]=0;
    for(const p of queue){
      const x=p%5,y=Math.floor(p/5);
      for(const [nx,ny] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]]){
        const q=5*ny+nx;
        if(nx<0||nx>4||ny<0||ny>4||map.walls.includes(q)||d[q]!==Infinity) continue;
        d[q]=d[p]+1;queue.push(q);
      }
    }
    return d;
  }
  for(const m of maps) m.dist=m.goals.map(g=>distances(m,g));
  function initial(map){return {turn:0,pos:[...map.starts],end:null,received:null};}
  function play(map,s,k,borrow=true){
    if(s.end||!(k===0||k===1)) throw Error("无效选择或对局已结束");
    const a=s.turn%2,b=1-a,pair=map.deck[s.turn];
    const own=route(map,s.pos[a],a,pair[k]),other=pair[1-k],pos=[...s.pos];
    pos[a]=own.to;
    const turn=s.turn+1;
    let end=null,forced=null;
    if(pos[a]===map.goals[a]) end={winner:a,why:"自走进站"};
    else if(turn===map.deck.length){
      const [da,db]=pos.map((p,i)=>map.dist[i][p]);
      end={winner:da===db?-1:(da<db?0:1),why:"末班钟响"};
    } else if(borrow){
      forced=route(map,pos[b],b,other);pos[b]=forced.to;
      if(pos[b]===map.goals[b]) end={winner:b,why:"借步进站"};
    }
    const receipt={a,k,card:pair[k],other,own,forced};
    return {state:{turn,pos,end,received:forced?{...forced,card:other}:null},receipt};
  }
  function replay(map,choices){
    let state=initial(map);const history=[];
    for(const k of choices){const r=play(map,state,k);history.push(r.receipt);state=r.state;}
    return {state,history};
  }
  function score(m,s){
    if(s.end) return s.end.winner<0?0:(s.end.winner===0?1:-1)*(100-s.turn);
    return m.dist[1][s.pos[1]]-m.dist[0][s.pos[0]];
  }
  function value(m,s,depth,borrow=true){
    if(depth===0||s.end) return score(m,s);
    const vals=[0,1].map(i=>value(m,play(m,s,i,borrow).state,depth-1,borrow));
    return s.turn%2?Math.min(...vals):Math.max(...vals);
  }
  function computer(m,s){
    const vals=[0,1].map(i=>value(m,play(m,s,i).state,2));
    return (s.turn%2?vals[1]<vals[0]:vals[1]>vals[0])?1:0;
  }
  return {maps,cards,coord,route,distances,initial,play,replay,value,computer};
})();
if(typeof module!=="undefined") module.exports=Stride;
