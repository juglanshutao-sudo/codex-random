"use strict";
const Palace = (() => {
  const rooms = ["钟楼","书斋","温室","织坊","明堂","琴室","茶寮","藏星阁","画廊"];
  const all = rooms.map((_,i)=>i);
  const campaign = [
    {seed:"dew-letter",title:"晨露来信",intro:"黎明的第一封信沾湿了门牌，只剩三段口供。",end:"收信人展开信纸。信里夹着一朵压平的铃兰。"},
    {seed:"noon-17",title:"午后失蜡",intro:"被日光融化的封蜡遮住了地址。第二班信使即将出发。",end:"一片补好的蓝色封蜡，随签收簿回到了邮局。"},
    {seed:"night-18",title:"夜钟终曲",intro:"闭宫前的最后一封信。回廊传来换岗的脚步声。",end:"最后一盏灯亮起来。三封信都赶在落锁之前交到了主人手里。"}
  ];
  function rngFrom(text){
    let x=2166136261;
    for(const c of text) x=Math.imul(x^c.codePointAt(0),16777619);
    x=x>>>0 || 1;
    return ()=>{x^=x<<13; x^=x>>>17; x^=x<<5; return (x>>>0)/4294967296;};
  }
  function shuffle(values,rng){
    const a=[...values];
    for(let n=a.length-1;n>0;n--){const j=Math.floor(rng()*(n+1)); [a[n],a[j]]=[a[j],a[n]];}
    return a;
  }
  function graph(rng){
    const edges=[];
    for(const i of all){if(i%3<2)edges.push([i,i+1]); if(i<6)edges.push([i,i+3]);}
    const roots=[...all], keep=[], extra=[];
    const root=(i)=>roots[i]===i?i:root(roots[i]);
    for(const [a,b] of shuffle(edges,rng)){
      if(root(a)===root(b)) extra.push([a,b]);
      else {roots[root(a)]=root(b);keep.push([a,b]);}
    }
    keep.push(...extra.slice(0,1+Math.floor(rng()*3)));
    const distances=all.map(i=>all.map(j=>i===j?0:Infinity));
    for(const [i,j] of keep) distances[i][j]=distances[j][i]=1;
    for(const k of all) for(const i of all) for(const j of all)
      distances[i][j]=Math.min(distances[i][j],distances[i][k]+distances[k][j]);
    return {edges:keep,distances};
  }
  const observed=(game,q,room)=>q===9?game.doors[room]%2:game.distances[q][room];
  const errors=(game,room)=>game.claims.map((c,i)=>observed(game,c.q,room)!==c.value?i:-1).filter(i=>i>=0);
  const candidates=(game,asked=[])=>all.filter(i=>errors(game,i).length<=1&&asked.every(q=>observed(game,q,i)===observed(game,q,game.target)));
  function plan(game,pool,options,left){
    if(pool.length<=1) return [];
    if(!left) return null;
    for(const q of options){
      const groups=new Map();
      for(const i of pool){const v=observed(game,q,i); if(!groups.has(v))groups.set(v,[]);groups.get(v).push(i);}
      if(groups.size===1) continue;
      if([...groups.values()].every(group=>plan(game,group,options.filter(v=>v!==q),left-1)!==null)) return [q];
    }
    return null;
  }
  function create(seed,level=1){
    const rng=rngFrom(seed+"|"+level), budget=level===0?3:2;
    // Keep a verified fallback if an unusually repetitive stream misses the preferred difficulty.
    for(let attempt=0;attempt<400;attempt++){
      const game={...graph(rng),seed,level,budget,doors:shuffle(all.map(i=>i+11),rng),target:Math.floor(rng()*9)};
      const origins=shuffle(all,rng);
      const lie=Math.floor(rng()*4);
      game.claims=[origins[0],origins[1],9].map((q,index)=>{
        let value=observed(game,q,game.target);
        if(index===lie){
          const alternatives=[...new Set(all.map(i=>observed(game,q,i)))].filter(v=>v!==value);
          value=shuffle(alternatives,rng)[0];
        }
        return {q,value};
      });
      game.options=[...origins.slice(2,6),9];
      const initial=candidates(game);
      if(initial.length<3 || (attempt<80&&level===2&&initial.length<5))continue;
      if(plan(game,initial,game.options,budget)===null)continue;
      return game;
    }
    // This fixed grid family has a direct proof (the single survey from room 2 separates all three).
    const distances=all.map(i=>all.map(j=>Math.abs(i%3-j%3)+Math.abs(Math.floor(i/3)-Math.floor(j/3))));
    return {seed,level,budget,distances,edges:all.flatMap(i=>all.filter(j=>j>i&&distances[i][j]===1).map(j=>[i,j])),
      doors:all.map(i=>11+i),target:[2,4,6][Math.floor(rng()*3)],claims:[{q:0,value:2},{q:8,value:2},{q:9,value:1}],options:[1,2,5,8,9]};
  }
  function certificate(game){
    const pool=candidates(game), asked=[];
    while(candidates(game,asked).length>1){
      const choice=plan(game,candidates(game,asked),game.options.filter(q=>!asked.includes(q)),game.budget-asked.length);
      if(!choice?.length)throw new Error("uncertified game");
      asked.push(choice[0]);
    }
    return {initial:pool,asked,room:game.target};
  }
  return {rooms,all,campaign,create,observed,errors,candidates,plan,certificate};
})();
if(typeof module!=="undefined")module.exports=Palace;
