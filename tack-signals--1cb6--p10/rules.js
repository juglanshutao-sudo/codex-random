/* Pennant Reach. All rules use integer board positions; gates sit halfway between columns. */
const Regatta = (() => {
  const flags = ["N", "E", "S", "H"];
  const dy = {N:-1, E:0, S:1, H:0};
  const names = {N:"North tack", E:"Reach east", S:"South tack", H:"Heave to"};
  const winds = {N:"NE", E:"E", S:"SE"};
  const MAX = 40;
  function mix(n) {
    n = Math.imul(n ^ (n >>> 16), 0x45d9f3b);
    n = Math.imul(n ^ (n >>> 16), 0x45d9f3b);
    return (n ^ (n >>> 16)) >>> 0;
  }
  function course(seed) {
    const north = 1 + mix(seed + 17) % 2;
    const south = 4 + mix(seed + 37) % 2;
    return [{x:4.5,y:north}, {x:8.5,y:south}, {x:11.5,y:3}];
  }
  function wind(seed, beat) { return ["E","N","S"][mix(seed + Math.imul(beat + 1, 997)) % 3]; }
  function boat(y) { return {x:0,y,heading:"E",leg:0}; }
  function start(seed) { return {seed,beat:0,boats:[boat(3),boat(4)],result:null}; }
  function same(a,b) { return a.x === b.x && a.y === b.y; }
  function aim(boat, flag, breeze, gates) {
    let {x,y,heading,leg} = boat;
    let note = "";
    if (flag === "H") return {boat:{...boat}, note:"Holding position"};
    if (flag === breeze) return {boat:{...boat}, note:"Head to wind · stalled"};
    const change = dy[flag] * dy[heading] < 0;
    const burst = dy[flag] * dy[breeze] < 0;
    const dx = change ? 0 : burst ? 2 : 1;
    const targetY = Math.max(0, Math.min(6, y + dy[flag]));
    const targetX = Math.min(12, x + dx);
    note = change ? "Tack change · lateral only" : burst ? "Broad reach · two columns" : "Clear sailing";
    const gate = gates[leg];
    if (gate && x < gate.x && targetX > gate.x) {
      const crossY = y + (targetY-y) * (gate.x-x) / (targetX-x);
      if (Math.abs(crossY - gate.y) < 1.5) {
        leg++;
        note += leg === 3 ? " · finish crossed" : " · mark " + leg + " cleared";
      } else {
        return {boat:{x:Math.floor(gate.x),y:targetY,heading:flag,leg}, note:"Outside gate · slide along its line"};
      }
    }
    return {boat:{x:targetX,y:targetY,heading:flag,leg},note};
  }
  // At the same fraction of a beat the two positions must agree on both axes.
  function contact(a,b,p,q) {
    const dx = (p.x-a.x)-(q.x-b.x), dy = (p.y-a.y)-(q.y-b.y);
    const gx = b.x-a.x, gy = b.y-a.y;
    const num = dx ? gx : gy, den = dx || dy;
    return !!den && num*den > 0 && Math.abs(num)<=Math.abs(den)
      && gx*den === dx*num && gy*den === dy*num;
  }
  function adjudicate(before, moves, flags) {
    const [a,b] = before, [p,q] = moves.map(m=>m.boat);
    if (!contact(a,b,p,q)) return moves;
    const hold = (i,note)=>({boat:{...before[i]},note});
    if (same(p,b) && same(q,a)) return [hold(0,"Bow to bow · both yield"), hold(1,"Bow to bow · both yield")];
    const standing = [same(a,p),same(b,q)];
    let winner = -1;
    if (standing[0] !== standing[1]) winner = standing[0] ? 0 : 1;
    else {
      const holdsCourse = before.map((boat,i)=>boat.heading===flags[i]);
      if (holdsCourse[0] !== holdsCourse[1]) winner = holdsCourse[0] ? 0 : 1;
    }
    if (winner < 0 || contact(before[winner],before[1-winner],moves[winner].boat,before[1-winner]))
      return [hold(0,"Crossing conflict · both yield"),hold(1,"Crossing conflict · both yield")];
    return moves.map((m,i)=> i===winner ? {...m,note:m.note+" · right of way"} : hold(i,"Yielded to right of way"));
  }
  function standing(b,gates) {
    if (b.leg===3) return 999;
    return b.leg*100+b.x*4-Math.max(0, Math.abs(b.y-gates[b.leg].y)-1);
  }
  function step(state, orders) {
    if (state.result || orders.length !== 2 || !orders.every(f=>flags.includes(f))) throw Error("Invalid beat");
    const gates=course(state.seed), air=wind(state.seed,state.beat);
    const moves=adjudicate(state.boats,state.boats.map((b,i)=>aim(b,orders[i],air,gates)),orders);
    const boats=moves.map(m=>m.boat), beat=state.beat+1;
    const done = boats.some(b=>b.leg===3), timed = beat===MAX;
    let result=null;
    if (done || timed) {
      const scores=boats.map(b=>done ? Number(b.leg===3) : b.leg*1000+b.x*10-Math.max(0,Math.abs(b.y-gates[b.leg].y)-1));
      result={winner:Math.sign(scores[0]-scores[1]), timed:!done};
    }
    return {state:{seed:state.seed,beat,boats,result},orders:orders.slice(),air,notes:moves.map(m=>m.note)};
  }
  // Fixed-depth forecast search. Rival cannot inspect the player's queued flags.
  function pilot(state,index,depth=4) {
    const gates=course(state.seed), initial=state.boats[index];
    let best=-Infinity, bestQueue=null;
    function visit(b,queue,score) {
      if (queue.length===depth || b.leg===3) {
        const total=b.leg===3 ? 100000-queue.length*1000+score/1000 : score;
        if (total>best) {best=total; bestQueue=queue;}
        return;
      }
      const t=state.beat+queue.length;
      for (const f of flags) {
        const m=aim(b,f,wind(state.seed,t),gates).boat;
        const gate=gates[Math.min(m.leg,2)];
        const value=standing(m,gates)*2 - Math.abs(m.y-gate.y)*0.6;
        visit(m,[...queue,f],score+value*(queue.length===depth-1 ? 3 : 1));
      }
    }
    visit(initial,[],0);
    return [...bestQueue,"H","H"].slice(0,2);
  }
  function replay(seed, rounds) {
    if(!Number.isInteger(seed)||seed<0||seed>999999||!Array.isArray(rounds)||rounds.length>MAX/2) throw Error("Bad race sheet");
    let state=start(seed); const frames=[];
    for (const queue of rounds) {
      if (state.result || !Array.isArray(queue) || queue.length!==2 || !queue.every(f=>flags.includes(f))) throw Error("Invalid flag pair");
      const rival=pilot(state,1);
      for(let i=0;i<2 && !state.result;i++) {
        const frame=step(state,[queue[i],rival[i]]);
        frames.push(frame); state=frame.state;
      }
    }
    return {state,frames};
  }
  return {flags,names,winds,MAX,course,wind,start,aim,contact,adjudicate,standing,step,pilot,replay};
})();
if (typeof module!=="undefined") module.exports=Regatta;
