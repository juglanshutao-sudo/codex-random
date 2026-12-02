/* Fixed-clock two-pass trapeze. Units are stage pixels and seconds. */
(function (root) {
  'use strict';
  const HZ = 120, BEAT = 60, GRAVITY = 310, RADIUS = 14, MAX_REACH = 98, REST = 20;
  const TAU = 2 * Math.PI;

  function swing(rig, tick) {
    const phase = rig.phase + TAU * tick / rig.period;
    const angle = rig.amp * Math.sin(phase);
    const speed = rig.amp * Math.cos(phase) * TAU * HZ / rig.period;
    return {
      x: rig.x + rig.len * Math.sin(angle), y: rig.y + rig.len * Math.cos(angle),
      vx: rig.len * Math.cos(angle) * speed, vy: -rig.len * Math.sin(angle) * speed
    };
  }
  function flight(source, ticks) {
    const t = ticks / HZ;
    return {x:source.x + source.vx*t, y:source.y + source.vy*t + GRAVITY*t*t/2,
      vx:source.vx, vy:source.vy + GRAVITY*t};
  }
  function segment(a, b, c, d) {
    const x = a.x-c.x, y = a.y-c.y;
    const dx = b.x-d.x-x, dy = b.y-d.y-y;
    const q = dx*dx+dy*dy;
    const u = q ? Math.max(0,Math.min(1,-(x*dx+y*dy)/q)) : 0;
    return {u, distance:Math.hypot(x+dx*u,y+dy*u)};
  }
  // Fraction of a clock interval where a linearly changing vector stays
  // inside a disc. Intersect the two intervals to require simultaneous
  // proximity and low relative speed, including a crossing between frames.
  function insideDisc(x,y,dx,dy,r) {
    const a=dx*dx+dy*dy,b=x*dx+y*dy,c=x*x+y*y-r*r;
    if(a<1e-16) return c<=0?[0,1]:null;
    const disc=b*b-a*c;
    if(disc<0)return null;
    const low=Math.max(0,(-b-Math.sqrt(disc))/a),high=Math.min(1,(-b+Math.sqrt(disc))/a);
    return low<=high?[low,high]:null;
  }
  function makeAct(name, note, periods, delay, leg2, drop=180, catchPhase=-1.05) {
    const cross = drop+delay;
    const a = {x:0,y:0,len:154,amp:.83,period:periods[0],phase:.24-TAU*drop/periods[0]};
    const b = {x:0,y:0,len:152,amp:.86,period:periods[1],phase:catchPhase-TAU*cross/periods[1]};
    const airborne = flight(swing(a,drop),delay);
    const hand = swing(b,cross);
    b.x += airborne.x-hand.x;
    b.y += airborne.y-hand.y;
    const act = {name,note,rigs:[a,b],legs:[{from:0,to:1,release:drop,catch:cross}],speedLimit:325};
    if (leg2==='return') act.legs.push({from:1,to:0,bare:true,assist:true,release:0,catch:0});
    if (leg2==='landing') {
      const release=drop+480, travel=100;
      const target = flight(swing(b,release),travel);
      act.platform = {x:target.x,y:target.y,half:23};
      act.legs.push({from:1,to:'platform',release,catch:release+travel});
    }
    act.end = 60*Math.ceil((act.legs.at(-1).catch+110)/60);
    return act;
  }
  const acts = [
    makeAct('初次会合','同周期双架 · 单次交接',[350,350],68),
    makeAct('错拍双摆','异周期双架 · 单次交接',[360,290],85,null,240),
    makeAct('折返接力','向右交接 · 原架接回',[360,250],89,'return',180,.3),
    makeAct('第三落台','双架接力 · 登上落台',[370,322],80,'landing',120)
  ];
  // The return is a real crossing of the two existing rigs. The timing scan
  // verifies nearby release choices against the fixed rig geometry.
  acts[2].legs[1].release = 660;
  acts[2].legs[1].catch = 681;
  acts[2].end = 900;
  function isOpen(windows,tick) {return windows.some(([a,b])=>a<=tick && tick<b);}
  function wrist(p,open,side) {return open ? p : {...p,x:p.x+side*11,y:p.y-26};}
  function starter(act) {return {carrier:0,leg:0,launch:null,marks:[],nearest:null,reason:'',status:'running',tick:0,trace:[]};}
  function step(act,s,windows,drops) {
    if (s.status!=='running') return s;
    const t=s.tick, leg=act.legs[s.leg];
    if (!s.launch && drops.includes(t)) {
      s.launch = {tick:t, assist:!leg.assist || isOpen(windows,t), ...swing(act.rigs[leg.from],t)};
      s.trace = [{x:s.launch.x,y:s.launch.y}];
    }
    if (s.launch) {
      const age=t-s.launch.tick, a=flight(s.launch,age), b=flight(s.launch,age+1);
      if (age%4===0) s.trace.push({x:b.x,y:b.y});
      let hit=false,contact=null;
      if (leg.to==='platform') {
        const p=act.platform;
        if (a.y<=p.y && b.y>=p.y && b.vy>0) {
          const u=(p.y-a.y)/(b.y-a.y || 1), gap=Math.max(0,Math.abs(a.x+u*(b.x-a.x)-p.x)-p.half);
          s.nearest={distance:gap,speed:b.vy,open:true,tick:t+u,platform:true};
          hit=gap<=.00001 && b.vy<=act.speedLimit;
          if(hit)contact={...s.nearest};
        }
      } else {
        const c=swing(act.rigs[leg.to],t), d=swing(act.rigs[leg.to],t+1);
        const open=leg.bare || isOpen(windows,t), side=leg.to===1?1:-1;
        const handC=wrist(c,open,side),handD=wrist(d,open,side);
        const reach=segment(a,b,c,d);
        if(!open && reach.distance<=RADIUS) s.closedAt=t;
        const meet=segment(a,b,handC,handD), u=meet.u;
        const speed=Math.hypot(a.vx-(c.vx+(d.vx-c.vx)*u),a.vy+GRAVITY*u/HZ-(c.vy+(d.vy-c.vy)*u));
        if (!s.nearest || meet.distance<s.nearest.distance)
          s.nearest={distance:meet.distance,speed,open,tick:t+u,platform:false};
        const rx=a.x-handC.x,ry=a.y-handC.y,dx=b.x-handD.x-rx,dy=b.y-handD.y-ry;
        const rvx=a.vx-c.vx,rvy=a.vy-c.vy,dvx=b.vx-d.vx-rvx,dvy=b.vy-d.vy-rvy;
        const near=insideDisc(rx,ry,dx,dy,RADIUS),safe=insideDisc(rvx,rvy,dvx,dvy,act.speedLimit);
        if(open && near && (!safe || safe[1]<near[0] || near[1]<safe[0]))s.speedBlocked=true;
        if(s.launch.assist && open && near && safe) {
          const u0=Math.max(near[0],safe[0]);
          hit=u0<1 && u0<=Math.min(near[1],safe[1]);
          if(hit)contact={tick:t+u0,distance:Math.hypot(rx+dx*u0,ry+dy*u0),speed:Math.hypot(rvx+dvx*u0,rvy+dvy*u0),open,platform:false};
        }
      }
      if (hit) {
        s.marks.push({leg:s.leg,tick:t+1,release:s.launch.tick,contact,trace:s.trace.slice()});
        s.carrier=leg.to; s.leg++; s.launch=null; s.closedAt=null; s.speedBlocked=false; s.nearest=null;
        if(s.leg===act.legs.length) s.status='won';
      } else if(b.y>330 || age>205) s.status='miss';
    }
    s.tick++;
    if (s.tick>=act.end && s.status==='running') s.status='miss';
    if(s.status==='miss') {
      const near=s.nearest;
      if(!s.launch) s.reason='没有放手';
      else if(!s.launch.assist) s.reason='放送时搭档收臂';
      else if(!near) s.reason='未跨过落台';
      else if(s.speedBlocked) s.reason='相对速度过快';
      else if(s.closedAt!=null) s.reason='搭档收着手臂';
      else if(near.distance>(near.platform?0:RADIUS)) s.reason=near.platform?'偏离落台':'手腕未会合';
      else if(!near.open) s.reason='搭档收着手臂';
      else s.reason='相对速度过快';
    }
    return s;
  }
  function perform(act,windows,drops,until=act.end) {
    const s=starter(act);
    while(s.tick<until && s.status==='running') step(act,s,windows,drops);
    return s;
  }
  function cues(act) {
    const arms=act.legs.filter(l=>l.to!=='platform').map(l=>l.assist ? l.release : Math.floor(l.catch/BEAT)*BEAT);
    return {arms,drops:act.legs.map(l=>l.release)};
  }
  const api={HZ,BEAT,GRAVITY,RADIUS,MAX_REACH,REST,acts,swing,flight,segment,insideDisc,isOpen,wrist,starter,step,perform,cues};
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Trapeze=api;
})(globalThis);
