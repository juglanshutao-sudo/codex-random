'use strict';
const Colony = (() => {
  const maps = [
    {id:'vesper',name:'暮海裂谷',en:'Vesper Rift',rows:['....B..','.A...B.','..#....','..B.A..','....#..','....B..','..A....']},
    {id:'causeway',name:'双桥地峡',en:'Twin Causeway',rows:['A.....B','..#.#..','..#.#..','.......','..#.#..','..#.#..','B.....A']},
    {id:'basin',name:'末汐盆地',en:'Last Basin',rows:['AABAABB','AAA.BBB','AA#ABBB','AAB.BAB','AAB.#AB','AB.BBBB','AAABBAB']}
  ];
  const dist=(a,b)=>Math.max(Math.abs(a%7-b%7),Math.abs(Math.floor(a/7)-Math.floor(b/7)));
  const near=Array.from({length:49},(_,a)=>Array.from({length:49},(_,b)=>b).filter(b=>dist(a,b)===1));
  const reach=Array.from({length:49},(_,a)=>Array.from({length:49},(_,b)=>b).filter(b=>dist(a,b)>0&&dist(a,b)<=2));
  const other=side=>side==='A'?'B':'A';
  const score=board=>[...board].reduce((n,c)=>{if(c==='A')n[0]++;if(c==='B')n[1]++;return n;},[0,0]);
  const key=s=>s.side+s.board;
  const coord=i=>'ABCDEFG'[i%7]+(Math.floor(i/7)+1);
  function fresh(id='vesper',seed=0){
    const m=maps.find(m=>m.id===id);
    if(!m||!Number.isInteger(seed)||seed<0||seed>4294967295)throw Error('地图或种子无效');
    const flat=m.rows.join(''), board=Array(49);
    for(let i=0;i<49;i++){
      let x=i%7,y=Math.floor(i/7);
      if(seed&4)x=6-x;
      for(let k=0;k<(seed&3);k++)[x,y]=[6-y,x];
      board[7*y+x]=flat[i];
    }
    const state={board:board.join(''),side:'A',ply:0,passes:0,reason:'',seen:new Map()};
    state.seen.set(key(state),1);
    return state;
  }
  function legal(board,side,unique=false){
    const out=[],clones=new Set();
    for(let a=0;a<49;a++){
      if(board[a]!==side)continue;
      for(const b of reach[a]){
        if(board[b]!=='.')continue;
        if(unique&&dist(a,b)===1){
          if(clones.has(b))continue;
          clones.add(b);
        }
        out.push([a,b]);
      }
    }
    return out;
  }
  function place(board,side,move){
    const [a,b]=move,clone=dist(a,b)===1;
    const next=board.split(''),flips=near[b].filter(i=>board[i]===other(side));
    if(!clone)next[a]='.';
    next[b]=side;
    for(const i of flips)next[i]=side;
    return {board:next.join(''),type:clone?'clone':'jump',flips};
  }
  function advance(s,m){
    if(s.reason)throw Error('对局已结束');
    let effect;
    if(m===null){
      if(legal(s.board,s.side).length)throw Error('有棋可走，不能停着');
      effect={board:s.board,type:'pass',flips:[]};
    }else{
      if(!Array.isArray(m)||m.length!==2||!m.every(i=>Number.isInteger(i)&&i>=0&&i<49)
        ||s.board[m[0]]!==s.side||s.board[m[1]]!=='.'||!reach[m[0]].includes(m[1]))throw Error('非法起点或落点');
      effect=place(s.board,s.side,m);
    }
    const n={board:effect.board,side:other(s.side),ply:s.ply+1,passes:m===null?s.passes+1:0,reason:'',seen:new Map(s.seen)};
    const k=key(n),visits=(n.seen.get(k)||0)+1;
    n.seen.set(k,visits);
    if(!n.board.includes('A')||!n.board.includes('B'))n.reason='一方清空';
    else if(!n.board.includes('.'))n.reason='棋盘填满';
    else if(n.passes===2)n.reason='双方停着';
    else if(visits>=3)n.reason='局面三次重复';
    return {state:n,effect};
  }
  function create(map='vesper',seed=0){fresh(map,seed);return {format:'crater-colony/1',map,seed,moves:[]};}
  function replay(record){
    if(!record||record.format!=='crater-colony/1'||typeof record.map!=='string'||!Number.isInteger(record.seed)||!Array.isArray(record.moves))throw Error('棋谱格式无效');
    const states=[fresh(record.map,record.seed)],effects=[];
    for(const m of record.moves){
      const {state,effect}=advance(states.at(-1),m);
      effects.push(effect);states.push(state);
    }
    return {states,effects};
  }
  function material(s,side){
    const [a,b]=score(s.board),gap=side==='A'?a-b:b-a;
    return gap+(s.reason?1000*Math.sign(gap):0);
  }
  function search(s,seed=0){
    if(s.reason)throw Error('对局已结束');
    const moves=legal(s.board,s.side,true);
    if(!moves.length)return {move:null,nodes:1,value:null};
    // Rotate equivalent ties by seed; examine every distinct first-ply position.
    const start=(seed>>>3)%moves.length;
    let best=-Infinity,move=null,nodes=0;
    for(let j=0;j<moves.length;j++){
      const m=moves[(j+start)%moves.length],first=advance(s,m).state;
      nodes++;
      let worst=material(first,s.side);
      if(!first.reason){
        const replies=legal(first.board,first.side,true);
        worst=Infinity;
        for(const response of (replies.length?replies:[null])){
          const after=advance(first,response).state;
          nodes++;worst=Math.min(worst,material(after,s.side));
          if(worst<=best)break;
        }
      }
      if(worst>best){best=worst;move=m;}
    }
    return {move,nodes,value:best};
  }
  function trial(state,move,seed){
    if(state.side!=='A'||move===null)throw Error('推演需要青礁的合法落子');
    const first=advance(state,move);
    if(first.state.reason)return {first,reply:null,answer:null};
    const answer=search(first.state,seed).move;
    return {first,reply:advance(first.state,answer),answer};
  }
  return {maps,fresh,score,coord,dist,legal,place,advance,search,create,replay,trial};
})();
if(typeof module!=='undefined')module.exports=Colony;
