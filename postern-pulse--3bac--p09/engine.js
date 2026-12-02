/* Pure integer rules. The browser and Node use the same command stream. */
const Postern = (() => {
  const lanes = 'ABC';
  const routes = [
    {name:'Gull Harbour', place:'Harbour post', motif:'gull', note:'Post to A on pulse 01 and C on 02. Use the third letter to intercept the B return.', pulses:7, stock:3, launch:[0,1,2], incoming:{1:1}, windows:{6:0,7:2}, need:1},
    {name:'Signal Hill', place:'Hill station', motif:'hill', note:'All post leaves from B. Lift the first letter at the relay, then drop the second. Save a third for the return.', pulses:7, stock:3, launch:[1], incoming:{3:1}, windows:{6:0,7:2}, need:1},
    {name:'Midnight Exchange', place:'Night bureau', motif:'moon', note:'Only the outer lanes dispatch. Two returns are due. The middle collection requires a relay change.', pulses:8, stock:4, launch:[0,2], incoming:{1:2,3:0}, windows:{6:1,8:2}, need:2}
  ];
  const start = () => ({tick:0, used:0, delivered:0, caught:0, pieces:[], events:[], motions:[]});
  const same = (a,b) => a.x === b.x && a.y === b.y;
  const letter = (side,x,y,t) => ({id:side+t, side, x, y});
  function advance(route, state, action){
    const {lane, gate} = action || {};
    if (state.tick >= route.pulses || ![-1,0,1].includes(gate) || !(lane === -1 || (route.launch.includes(lane) && state.used < route.stock))) throw new RangeError('Illegal pulse');
    const tick = state.tick+1, pieces = [...state.pieces], events=[];
    if(lane !== -1) pieces.push(letter('P',-1,lane,tick));
    if(route.incoming[tick] !== undefined) pieces.push(letter('R',5,route.incoming[tick],tick));
    const moves=pieces.map(from=>({from, to:{...from, x:from.x+(from.side==='P'?1:-1), y:from.x===2?Math.max(0,Math.min(2,from.y+gate)):from.y}}));
    const removed=new Set();
    // Resolve impacts along shared edges first, then at arrival cells. Deterministic
    // IDs and monotone columns guarantee at most one of each side in a column.
    for(const kind of ['edge','cell']) for(const p of moves.filter(m=>m.from.side==='P')) for(const r of moves.filter(m=>m.from.side==='R')){
      if(removed.has(p.from.id)||removed.has(r.from.id)) continue;
      const collision=kind==='edge' ? same(p.to,r.from)&&same(r.to,p.from) : same(p.to,r.to);
      if(collision){
        removed.add(p.from.id); removed.add(r.from.id);
        events.push({kind, x:(p.to.x+r.to.x)/2, y:(p.to.y+r.to.y)/2, ids:[p.from.id,r.from.id]});
      }
    }
    let delivered=state.delivered, caught=state.caught+events.length;
    const survivors=[];
    for(const {to} of moves){
      if(removed.has(to.id)) continue;
      if(to.x===5){
        const onTime=route.windows[tick]===to.y;
        if(onTime) delivered++;
        events.push({kind:onTime?'delivered':'missed',y:to.y,id:to.id});
      } else if(to.x===-1) events.push({kind:'return',y:to.y,id:to.id});
      else survivors.push(to);
    }
    return {tick, used:state.used+Number(lane!==-1), delivered, caught, pieces:survivors, events, motions:moves};
  }
  const won=(route,s)=>s.tick===route.pulses && s.delivered===Object.keys(route.windows).length && s.caught>=route.need;
  function replay(route,actions){
    if(!Array.isArray(actions)||actions.length>route.pulses) throw new RangeError('Invalid tape');
    return actions.reduce((states,a)=>[...states,advance(route,states[states.length-1],a)],[start()]);
  }
  return {lanes,routes,start,advance,replay,won};
})();
if(typeof module!=='undefined') module.exports=Postern;
