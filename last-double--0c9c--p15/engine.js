/* Board coordinates refer to dots. Horizontal edges precede vertical edges. */
(function (root) {
  'use strict';
  const LIMIT = 14;
  const positions = {
    handout: { w: 4, h: 2, start: 1, seed: [...Array(15).keys()] },
    small: { w: 2, h: 2 }, classic: { w: 3, h: 3 }, wide: { w: 4, h: 3 }
  };
  function make(name) {
    if (!Object.hasOwn(positions, name)) throw Error('Unknown position');
    const { w, h, start = 0, seed = [] } = positions[name];
    const edges = [], boxes = [];
    for (const axis of ['H','V']) {
      for (let y = 0; y < h + (axis === 'H'); y++)
        for (let x = 0; x < w + (axis === 'V'); x++) {
          edges.push({axis,x,y,boxes:[], owner: -1});
        }
    }
    const H = (x,y) => y*w+x, V = (x,y) => (h+1)*w+y*(w+1)+x;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const sides = [H(x,y),V(x+1,y),H(x,y+1),V(x,y)];
      const id = boxes.push({x,y,sides,owner:-1})-1;
      sides.forEach(e=>edges[e].boxes.push(id));
    }
    const board = { w,h,edges,boxes, turn:start, scores:[0,0], open:edges.length };
    seed.forEach(i=>place(board,i));
    return board;
  }
  function place(b,id) {
    const e = b.edges[id];
    if (!Number.isInteger(id) || !e || e.owner !== -1) throw Error('Illegal edge');
    const who=b.turn, taken=[];
    e.owner=who;
    b.open--;
    for(const i of e.boxes) {
      const box=b.boxes[i];
      if (box.sides.every(j=>b.edges[j].owner>=0)) {
        box.owner=who;
        b.scores[who]++;
        taken.push(i);
      }
    }
    if (!taken.length) b.turn=1-who;
    return {id,who,taken};
  }
  function replay(name, ids) {
    const b=make(name);
    ids.forEach(i=>place(b,i));
    return b;
  }
  function coord(x,y) {return String.fromCharCode(65+x)+(y+1);}
  function label(e) {
    return coord(e.x,e.y)+'–'+coord(e.x+(e.axis==='H'),e.y+(e.axis==='V'));
  }
  function rank(b) {
    const ids=b.edges.flatMap((e,i)=>e.owner<0?[i]:[]);
    if(ids.length>LIMIT) {
      const options=ids.map(id=>{
        const counts=b.edges[id].boxes.map(j=>b.boxes[j].sides.filter(k=>b.edges[k].owner<0).length);
        const score=counts.filter(n=>n===1).length;
        const gifts=counts.filter(n=>n===2).length;
        return {id,value:10*score-3*gifts,score};
      });
      return {exact:false,options:options.sort((a,b)=>b.value-a.value||a.id-b.id)};
    }
    const bits=new Map(ids.map((id,i)=>[id,1<<i]));
    const masks=b.boxes.map(box=>box.sides.reduce((m,j)=>m|(bits.get(j)||0),0));
    const adjacent=ids.map(id=>b.edges[id].boxes.map(j=>masks[j]));
    const full=(1<<ids.length)-1, dp=new Int8Array(full+1);
    function candidate(rem,i) {
      const bit=1<<i;
      const score=adjacent[i].reduce((s,m)=>s+((m&rem)===bit),0);
      return {value:score ? score+dp[rem^bit] : -dp[rem^bit],score};
    }
    for(let rem=1;rem<=full;rem++) {
      let best=-100;
      for(let left=rem;left;left&=left-1) {
        const i=31-Math.clz32(left&-left);
        best=Math.max(best,candidate(rem,i).value);
      }
      dp[rem]=best;
    }
    return {exact:true,states:full+1,options:ids.map((id,i)=>({id,...candidate(full,i)}))
      .sort((a,b)=>b.value-a.value||a.id-b.id)};
  }
  const api={LIMIT,positions,make,place,replay,label,coord,rank};
  if (typeof module!=='undefined') module.exports=api;
  root.LastDouble=api;
})(globalThis);
