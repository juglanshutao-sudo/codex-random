/* The same rules drive the field chart, replay, and Node verification. */
(function (root) {
  "use strict";
  const WIDTH=7, HEIGHT=5, ALT_MAX=10, LIMIT=28;
  const directions=["西北","东北","东","东南","西南","西"];
  const codes=["q","e","d","c","z","a"];
  const coord = i => [i%WIDTH,Math.floor(i/WIDTH)];
  const index = (x,y) => x>=0 && y>=0 && x<WIDTH && y<HEIGHT ? y*WIDTH+x : -1;
  function neighbor(i,d) {
    const [x,y]=coord(i), k=y%2;
    const offsets=[[k-1,-1],[k,-1],[1,0],[k,1],[k-1,1],[-1,0]];
    return index(x+offsets[d][0],y+offsets[d][1]);
  }
  function course(seed) {
    if(!Number.isInteger(seed) || seed<1 || seed>96) throw new RangeError("航图编号应为 1–96");
    let r=Math.imul(seed,2654435761)>>>0;
    function pick(n){ r=(Math.imul(r,1664525)+1013904223)>>>0;return Math.floor(r/4294967296*n); }
    const home=index(1,3), first=index(2+pick(3),pick(2)), second=index(5+pick(2),2+pick(2));
    const centers=[index(2,2),index(4,1),index(5,3),index(3,3),index(1,1)];
    const clouds=centers.map((cell,i)=>({cell,d:(pick(6)+i)%6,phase:pick(8)}));
    return {seed,home,marks:[first,second,home],clouds};
  }
  // A bubble spends two beats forming, crosses one cell, fades, then reforms.
  function thermals(c,t) {
    const field=new Uint8Array(WIDTH*HEIGHT);
    for(const cloud of c.clouds) {
      const phase=(t+cloud.phase)%8;
      const values=[1,2,3,3,2,1,0,0];
      if(!values[phase])continue;
      const shifted=neighbor(cloud.cell,cloud.d);
      const i=phase>=3 && shifted>=0 ? shifted : cloud.cell;
      field[i]=Math.max(field[i],values[phase]);
    }
    return field;
  }
  function initial(c) {return {cell:c.home,alt:7,turn:0,mark:0,outcome:"flying"};}
  function action(c,s,a,field=thermals(c,s.turn)) {
    if(s.outcome!=="flying" || !Number.isInteger(a) || a<0 || a>6) return null;
    const cell=a===6?s.cell:neighbor(s.cell,a);
    if(cell<0)return null;
    const delta=a===6?(field[cell]||-1):-1;
    const alt=Math.max(0,Math.min(ALT_MAX,s.alt+delta));
    const mark=s.mark+Number(a!==6 && cell===c.marks[s.mark]);
    const turn=s.turn+1;
    const outcome=mark===3?"finished":alt===0?"landed":turn>=LIMIT?"sunset":"flying";
    return {cell,alt,turn,mark,outcome};
  }
  function replay(c,actions) {
    const states=[initial(c)];
    for(const a of actions) {
      const s=action(c,states.at(-1),a);
      if(!s)throw new Error("航迹含无效决策");
      states.push(s);
    }
    return states;
  }
  const api={WIDTH,HEIGHT,ALT_MAX,LIMIT,directions,codes,coord,neighbor,course,thermals,initial,action,replay};
  if(typeof module!=="undefined" && module.exports)module.exports=api;
  else root.Rally=api;
})(globalThis);
