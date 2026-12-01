// A clockwise bit represents an outlet: north, east, south, west.
const Graft = (() => {
  const size = 5, root = 12, turns = 12;
  const faces = [
    null,
    {name:'甜果短枝', mask:1, fruit:3, sap:0},
    {name:'弯生枝', mask:3, fruit:1, sap:0},
    {name:'直生枝', mask:5, fruit:2, sap:0},
    {name:'三叉枝', mask:11, fruit:1, sap:1},
    {name:'轮生枝', mask:15, fruit:1, sap:1},
    {name:'重果短枝', mask:1, fruit:6, sap:2}
  ];
  const seasons = ['春','夏','秋','冬'];
  const goals = [
    {text:'园中结出 5 枚果实', key:'fruit', quota:5, points:4, unit:'果'},
    {text:'接通 1 座果圃', key:'sites', quota:1, points:5, unit:'座'},
    {text:'留有 2 枝短果枝', key:'tips', quota:2, points:6, unit:'枝'},
    {text:'一条根路长达 4 格', key:'depth', quota:4, points:7, unit:'格'}
  ];
  function random(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function rotate(mask, n) {
    return ((mask << n) | (mask >> (4 - n))) & 15;
  }
  function neighbor(pos, dir) {
    const r = Math.floor(pos/size) + [-1,0,1,0][dir];
    const c = pos%size + [0,1,0,-1][dir];
    return r<0 || r>=size || c<0 || c>=size ? -1 : r*size+c;
  }
  function start(seed) {
    if (!Number.isSafeInteger(seed) || seed<0 || seed>0xffffffff) throw Error('种子须为 32 位非负整数');
    const rand = random(seed);
    const plan = Array.from({length:turns}, () => {
      const bag = [1,2,3,4,5,6];
      return Array.from({length:3},()=>bag.splice(Math.floor(rand()*bag.length),1)[0]);
    });
    // One near and two outer groves. Orthogonal rotations keep travel costs equal.
    const quarter = Math.floor(rand()*4);
    const sites = [6,3,21].map(p=>{
      for(let i=0;i<quarter;i++) p = (p%size)*size + (size-1-Math.floor(p/size));
      return p;
    });
    const board = Array(size*size).fill(null);
    board[root] = {face:0,mask:15};
    return {seed, plan, sites, board, turn:0, sap:3, awards:[], log:[]};
  }
  function fits(board, pos, mask) {
    if (!Number.isInteger(pos) || pos<0 || pos>=size*size || board[pos]) return false;
    let joins = false;
    for(let d=0;d<4;d++) {
      const port = !!(mask & 1<<d);
      const n = neighbor(pos,d);
      if(n===-1 && port) return false;
      if(!board[n]) continue;
      const back = !!(board[n].mask & 1<<((d+2)%4));
      if(port!==back) return false;
      if(port) joins = true;
    }
    return joins;
  }
  function stats(s) {
    const distance = new Map([[root,0]]);
    const queue = [root];
    let fruit=0,tips=0,edges=0,sites=0,depth=0;
    for(let k=0;k<queue.length;k++) {
      const p=queue[k], tile=s.board[p], face=tile.face;
      if(face) fruit+=faces[face].fruit;
      if(face===1 || face===6) tips++;
      if(s.sites.includes(p)) sites++;
      depth=Math.max(depth,distance.get(p));
      for(let d=0;d<4;d++) {
        const n=neighbor(p,d);
        if(!(tile.mask & 1<<d) || !(s.board[n]?.mask & 1<<((d+2)%4))) continue;
        edges++;
        if(distance.has(n)) continue;
        distance.set(n,distance.get(p)+1);
        queue.push(n);
      }
    }
    const cycles=edges/2-queue.length+1;
    const contracts=s.awards.reduce((a,b)=>a+b,0);
    return {fruit,tips,sites,depth,cycles,contracts,connected:queue.length,
      total:fruit+4*sites+3*cycles+contracts};
  }
  function pool(s) {return s.plan[s.turn] || [];}
  function placeable(s,face,rot) {
    if(s.turn===turns || !pool(s).includes(face) || !Number.isInteger(rot) ||
        rot<0 || rot>3 || faces[face].sap>s.sap) return [];
    const mask=rotate(faces[face].mask,rot);
    return s.board.map((_,i)=>i).filter(i=>{
      const old=s.board[i];
      if(!old) return fits(s.board,i,mask);
      if(![1,6].includes(old.face) || [1,6].includes(face) || faces[face].sap+1>s.sap) return false;
      const cleared=s.board.slice();
      cleared[i]=null;
      return (mask & old.mask)===old.mask && fits(cleared,i,mask);
    });
  }
  function play(s,move) {
    if(s.turn>=turns || !move) throw Error('这一局已经结束或缺少行动');
    let sap=s.sap, board=s.board.slice(), action;
    if(move.rest===true) {
      sap=Math.min(5,sap+2);
      action={rest:true};
    } else {
      const {face,rot,pos}=move;
      if(!placeable(s,face,rot).includes(pos)) throw Error('枝端、朝向或树液不符');
      if(board[pos]) sap--;
      board[pos]={face,mask:rotate(faces[face].mask,rot)};
      sap-=faces[face].sap;
      action={face,rot,pos};
    }
    const next={...s,board,sap,turn:s.turn+1,log:[...s.log,action],awards:[...s.awards]};
    if(next.turn%3===0) {
      const goal=goals[next.turn/3-1];
      next.awards.push(stats(next)[goal.key]>=goal.quota ? goal.points : 0);
      if(next.turn<turns) next.sap=Math.min(5,next.sap+1);
    }
    return next;
  }
  function replay(seed,log) {
    if(!Array.isArray(log) || log.length>turns) throw Error('无效记录');
    return log.reduce(play,start(seed));
  }
  function coord(pos) {return 'ABCDE'[pos%size]+(1+Math.floor(pos/size));}
  return {size,root,turns,faces,seasons,goals,start,rotate,neighbor,pool,stats,fits,placeable,play,replay,coord};
})();
if (typeof module!=='undefined') module.exports=Graft;
