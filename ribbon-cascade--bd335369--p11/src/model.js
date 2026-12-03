// Side elevation of the ideal, zero-thickness three-ribbon ladder. y is down, z is towards the reader.
const Ladder = (() => {
  const length = 78, count = 6, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lanes = [{name:'L', x:5, exit:'N', enter:'S'}, {name:'C', x:33, exit:'S', enter:'N'}, {name:'R', x:61, exit:'N', enter:'S'}];
  function pose(mode, t, i) {
    const startA = (i % 2 === 0) === (mode === 'hands');
    const f = clamp(t - i, 0, 1), c = Math.cos(Math.PI*f), s = Math.sin(Math.PI*f);
    const fixed = [(i+1)*length,0], moving = [fixed[0]-length*c,(startA ? 1 : -1)*length*s];
    const n = startA ? moving : fixed, south = startA ? fixed : moving;
    const normal = (startA ? 1 : -1)*c;
    const face = Math.abs(normal)<1e-8 ? 'edge' : (normal>0?'A':'B');
    return {i,n,s:south,face,top: n[0]<south[0]?'N':'S',y:(n[0]+south[0])/2,z:(n[1]+south[1])/2,normal,f};
  }
  function joint(a,b) {
    const gap = k=>Math.hypot(a[k][0]-b[k][0],a[k][1]-b[k][1]);
    return gap('n') < 1e-7 && gap('s') < 1e-7 ? 'NS' : gap('n') < gap('s')?'N':'S';
  }
  function stop(k) {return k===5?6:k+1.5}
  function faceLanes(mode,t,i){
    const p=pose(mode,t,i);
    const left=p.face==='B'?i-1:i;
    if(left<0 || left>=count-1 || p.face==='edge')return [];
    const e=joint(pose(mode,t,left),pose(mode,t,left+1));
    if(e==='NS')return [];
    return lanes.filter(l=> p.face==='A' ? l.exit!==e : l.enter!==e);
  }
  function route(board,name,layer){
    const lane=lanes.find(candidate=>candidate.name===name);
    if(!lane || !Number.isInteger(board) || board<1 || board>count)throw Error('Invalid ribbon or board');
    if(layer==='free'){
      if(board===count)return null;
      return {start:lane.exit,end:lane.enter,x:lane.x,first:board+'A',last:(board+1)+'B'};
    }
    if(layer!=='inner')throw Error('Invalid layer');
    return {start:board===1?'中线':lane.enter,end:board===count?'中线':lane.exit,x:lane.x,first:board+'B',last:board+'A'};
  }
  return {length,count,lanes,pose,joint,stop,faceLanes,route};
})();
if(typeof module!=='undefined')module.exports=Ladder;
